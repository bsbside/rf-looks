// rflook — apply an RF look (LUT + vignette + grain) to photos at full resolution.
//
// Target: macOS 15 or later, Apple Silicon (built and tested for an M4 Mac mini).
// Build:  swiftc -O rflook.swift -o rflook          (needs Xcode Command Line Tools)
// Use:    rflook --look "RF Classic" photo1.ARW photo2.JPG ...
//
// Reads: Sony ARW (via Apple's RAW engine), JPEG, HEIC, PNG, TIFF, DNG.
// Writes: a new file next to the original, e.g. "DSC01234 RF Classic.heic".
// Originals are never modified.

import Foundation
import CoreImage
import CoreImage.CIFilterBuiltins
import ImageIO
import UniformTypeIdentifiers

// MARK: - Settings -------------------------------------------------------------

struct Options {
    var look = "RF Classic"
    var lutDir = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent("Library/Application Support/RFLooks")
    var strength: Float = 1.0      // 0 = original, 1 = full look
    var vignette: Float = 0.35     // 0 = off, ~0.3 subtle, ~0.8 heavy
    var grain: Float = 0.25        // 0 = off, ~0.25 fine film grain, ~0.6 gritty
    var format = "heic"            // heic (smaller, 10-bit capable) or jpeg
    var quality: Float = 0.92
    var outDir: URL? = nil         // nil = same folder as the original
    var files: [URL] = []
}

func usage() -> Never {
    print("""
    usage: rflook [--look NAME] [--strength 0-1] [--vignette 0-1] [--grain 0-1]
                  [--format heic|jpeg] [--quality 0-1] [--out DIR] [--luts DIR] [--list] FILES...
    LUTs are read from ~/Library/Application Support/RFLooks/*.cube
    """)
    exit(2)
}

func parseArgs() -> Options {
    var o = Options()
    var args = Array(CommandLine.arguments.dropFirst())
    func next() -> String { guard !args.isEmpty else { usage() }; return args.removeFirst() }
    var listOnly = false
    while !args.isEmpty {
        let a = args.removeFirst()
        switch a {
        case "--look": o.look = next()
        case "--strength": o.strength = Float(next()) ?? 1
        case "--vignette": o.vignette = Float(next()) ?? 0
        case "--grain": o.grain = Float(next()) ?? 0
        case "--format": o.format = next().lowercased()
        case "--quality": o.quality = Float(next()) ?? 0.92
        case "--out": o.outDir = URL(fileURLWithPath: (next() as NSString).expandingTildeInPath)
        case "--luts": o.lutDir = URL(fileURLWithPath: (next() as NSString).expandingTildeInPath)
        case "--list": listOnly = true
        case "-h", "--help": usage()
        default: o.files.append(URL(fileURLWithPath: a))
        }
    }
    if listOnly {
        let names = (try? FileManager.default.contentsOfDirectory(atPath: o.lutDir.path)) ?? []
        names.filter { $0.hasSuffix(".cube") }.sorted().forEach { print(($0 as NSString).deletingPathExtension) }
        exit(0)
    }
    if o.files.isEmpty { usage() }
    return o
}

// MARK: - .cube loader -------------------------------------------------------------

/// Reads a 3D .cube file into the RGBA Float32 layout Core Image expects.
/// .cube order (red fastest, then green, then blue) matches Core Image's order.
func loadCube(_ url: URL) throws -> (size: Int, data: Data) {
    let text = try String(contentsOf: url, encoding: .utf8)
    var size = 0
    var values: [Float] = []
    for line in text.split(whereSeparator: \.isNewline) {
        let t = line.split(separator: " ")
        guard let first = t.first, !first.hasPrefix("#") else { continue }
        if first == "LUT_3D_SIZE" { size = Int(t[1]) ?? 0; values.reserveCapacity(size * size * size * 4) }
        else if let r = Float(first), t.count == 3, let g = Float(t[1]), let b = Float(t[2]) {
            values += [r, g, b, 1]
        }
    }
    guard size > 1, values.count == size * size * size * 4 else {
        throw NSError(domain: "rflook", code: 1, userInfo: [NSLocalizedDescriptionKey: "Bad .cube file: \(url.lastPathComponent)"])
    }
    return (size, values.withUnsafeBufferPointer { Data(buffer: $0) })
}

// MARK: - Processing steps ----------------------------------------------------------

/// Opens a photo. RAW files go through Apple's RAW engine; everything else is read directly.
func loadImage(_ url: URL) -> CIImage? {
    if let raw = CIRAWFilter(imageURL: url), let img = raw.outputImage {
        return img   // already rotated to the camera's orientation
    }
    return CIImage(contentsOf: url, options: [.applyOrientationProperty: true])
}

func applyLUT(_ img: CIImage, cube: (size: Int, data: Data), strength: Float) -> CIImage {
    let f = CIFilter.colorCubeWithColorSpace()
    f.inputImage = img
    f.cubeDimension = Float(cube.size)
    f.cubeData = cube.data
    f.colorSpace = CGColorSpace(name: CGColorSpace.sRGB)   // our LUTs are sRGB in / sRGB out
    guard let looked = f.outputImage else { return img }
    if strength >= 0.999 { return looked }
    let mix = CIFilter.dissolveTransition()                // blend original -> look
    mix.inputImage = img
    mix.targetImage = looked
    mix.time = max(0, strength)
    return mix.outputImage ?? looked
}

func applyVignette(_ img: CIImage, amount: Float) -> CIImage {
    guard amount > 0 else { return img }
    let e = img.extent
    let f = CIFilter.vignetteEffect()
    f.inputImage = img
    f.center = CGPoint(x: e.midX, y: e.midY)
    f.radius = Float(hypot(e.width, e.height) / 2 * 0.85)   // scales with image size
    f.intensity = amount
    f.falloff = 0.6
    return f.outputImage?.cropped(to: e) ?? img
}

/// Film-style grain: monochrome noise, enlarged to suit the image size, soft-light blended.
func applyGrain(_ img: CIImage, amount: Float) -> CIImage {
    guard amount > 0, let noise = CIFilter.randomGenerator().outputImage else { return img }
    let e = img.extent
    let s = CGFloat(amount) * 0.35                            // grain contrast
    let mono = CIFilter.colorMatrix()                         // take one noise channel -> grey, centred at 0.5
    mono.inputImage = noise
    mono.rVector = CIVector(x: 0, y: s, z: 0, w: 0)
    mono.gVector = CIVector(x: 0, y: s, z: 0, w: 0)
    mono.bVector = CIVector(x: 0, y: s, z: 0, w: 0)
    mono.aVector = CIVector(x: 0, y: 0, z: 0, w: 1)
    mono.biasVector = CIVector(x: 0.5 - s / 2, y: 0.5 - s / 2, z: 0.5 - s / 2, w: 0)
    let grainSize = max(1, max(e.width, e.height) / 3000)    // ~3 px grain on a 61MP a7CR file
    guard var g = mono.outputImage?.transformed(by: CGAffineTransform(scaleX: grainSize, y: grainSize)) else { return img }
    g = g.applyingGaussianBlur(sigma: Double(grainSize) * 0.4).cropped(to: e)
    let blend = CIFilter.softLightBlendMode()
    blend.inputImage = g
    blend.backgroundImage = img
    return blend.outputImage?.cropped(to: e) ?? img
}

/// Copies camera EXIF (date, lens, settings) from the original, with orientation reset
/// because the pixels are already rotated.
func metadata(from url: URL) -> [String: Any] {
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          var p = CGImageSourceCopyPropertiesAtIndex(src, 0, nil) as? [String: Any] else { return [:] }
    p[kCGImagePropertyOrientation as String] = 1
    if var tiff = p[kCGImagePropertyTIFFDictionary as String] as? [String: Any] {
        tiff[kCGImagePropertyTIFFOrientation as String] = 1
        p[kCGImagePropertyTIFFDictionary as String] = tiff
    }
    for k in [kCGImagePropertyPixelWidth, kCGImagePropertyPixelHeight, kCGImagePropertyDNGDictionary] {
        p.removeValue(forKey: k as String)
    }
    return p
}

// MARK: - Main --------------------------------------------------------------------

let opt = parseArgs()
let cubeURL = opt.lutDir.appendingPathComponent(opt.look + ".cube")
let cube: (size: Int, data: Data)
do { cube = try loadCube(cubeURL) } catch {
    FileHandle.standardError.write("Can't load look '\(opt.look)' from \(cubeURL.path): \(error.localizedDescription)\n".data(using: .utf8)!)
    exit(1)
}

// One reusable GPU context. Working space: linear, extended-range sRGB (Core Image default).
let ctx = CIContext(options: [.cacheIntermediates: false])
let sRGB = CGColorSpace(name: CGColorSpace.sRGB)!
var failures = 0

for (i, url) in opt.files.enumerated() {
    autoreleasepool {
        let start = Date()
        guard let src = loadImage(url) else {
            print("[\(i + 1)/\(opt.files.count)] SKIP \(url.lastPathComponent): can't read this file"); failures += 1; return
        }
        var img = applyLUT(src, cube: cube, strength: opt.strength)
        img = applyVignette(img, amount: opt.vignette)
        img = applyGrain(img, amount: opt.grain)
        img = img.settingProperties(metadata(from: url))

        let ext = opt.format == "jpeg" ? "jpg" : "heic"
        let base = url.deletingPathExtension().lastPathComponent + " " + opt.look
        let out = (opt.outDir ?? url.deletingLastPathComponent()).appendingPathComponent(base).appendingPathExtension(ext)
        let q: [CIImageRepresentationOption: Any] = [CIImageRepresentationOption(rawValue: kCGImageDestinationLossyCompressionQuality as String): opt.quality]
        do {
            if ext == "jpg" {
                try ctx.writeJPEGRepresentation(of: img, to: out, colorSpace: sRGB, options: q)
            } else {
                try ctx.writeHEIFRepresentation(of: img, to: out, format: .RGBA8, colorSpace: sRGB, options: q)
            }
            let e = img.extent
            print(String(format: "[%d/%d] %@ -> %@  (%d x %d, %.1fs)", i + 1, opt.files.count,
                         url.lastPathComponent, out.lastPathComponent, Int(e.width), Int(e.height), Date().timeIntervalSince(start)))
        } catch {
            print("[\(i + 1)/\(opt.files.count)] FAIL \(url.lastPathComponent): \(error.localizedDescription)"); failures += 1
        }
    }
}
exit(failures == 0 ? 0 : 1)
