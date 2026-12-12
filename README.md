# RF Looks

**One-tap film-style looks for full-resolution camera photos on the Mac.**

RF Looks is a set of five original colour and black-and-white looks inspired by classic rangefinder photography. It comes with `rflook`, a small Swift tool that applies a look, a vignette and fine grain to a 61MP Sony a7CR raw in one step, **without shrinking the image**. Many phone "look" apps cap their output at 12MP. This doesn't.

![Before and after: original vs. each look](docs/preview-before-after.png)

## The looks
| Look | Character |
|---|---|
| **RF Natural** | Gentle contrast, soft highlights, calm greens and blues |
| **RF Classic** | Rich reds, olive greens, deep blues, warm highlights |
| **RF Timeless** | Faded blacks, creamy warmth, muted nostalgic colour |
| **RF Mono** | Soft black and white that flatters skin |
| **RF Mono HC** | Punchy black and white with deep blacks and dark skies |

They ship as standard `.cube` 3D LUTs, so they also work in Pixelmator Pro, Final Cut Pro, Photoshop and DaVinci Resolve. Details are in [docs/LUTS.md](docs/LUTS.md).

## How it works
```
 ARW / JPEG / HEIC
        │
        ▼
 Apple RAW engine (CIRAWFilter)   ← full sensor resolution, camera orientation
        │
        ▼
 3D LUT (CIColorCubeWithColorSpace, sRGB)   ← the look, with a strength slider
        │
        ▼
 Vignette  →  Film grain (scaled to image size)
        │
        ▼
 Full-res HEIC / JPEG + original EXIF   (original file untouched)
```
Everything runs on Apple's built-in Core Image on the GPU, with no third-party dependencies.

## Quick start (macOS 15+, Apple Silicon)
```
xcode-select --install                     # once, if needed
git clone https://github.com/bsbside/rf-looks ~/Developer/rf-looks
cd ~/Developer/rf-looks/mac && zsh install.sh
~/.local/bin/rflook --look "RF Classic" ~/Pictures/test/*.ARW
```
To make it a right-click **Quick Action** in Finder, see [mac/SETUP.md](mac/SETUP.md).

## Repo layout
| Path | Contents |
|---|---|
| `cubes/` | The five LUTs |
| `mac/` | `rflook.swift`, installer, Quick Action setup |
| `tools/` | Python LUT generator (`make_looks.py`) and preview/validator (`preview.py`) |
| `docs/` | Look notes and preview images |

## Roadmap
- [x] LUT pack: five original looks, validated (in-range values, smooth grey ramp)
- [ ] `rflook` command-line tool and Finder Quick Action *(written, first macOS build in progress)*
- [ ] SwiftUI Mac app with live before/after preview and batch drag-and-drop
- [ ] iPhone app that applies looks at full resolution

## Credits
The preview uses sample images bundled with [scikit-image](https://scikit-image.org/docs/stable/api/skimage.data.html), which are public domain or CC0. The looks are original work and aren't affiliated with any camera maker.
