#!/usr/bin/env python3
"""Validate .cube files and render a before/after contact sheet.
Usage: python3 preview.py <cube_dir> <out_png> <img1> [img2 ...]"""
import sys, glob, os
import numpy as np
from PIL import Image, ImageDraw

def load_cube(path):
    size, rows = None, []
    for line in open(path):
        t = line.split()
        if not t or t[0].startswith("#"): continue
        if t[0] == "LUT_3D_SIZE": size = int(t[1])
        elif t[0][0].isdigit() or t[0][0] in "-.": rows.append([float(v) for v in t])
    a = np.array(rows)
    assert size and a.shape == (size**3, 3), f"{path}: bad size {a.shape}"
    assert a.min() >= 0 and a.max() <= 1, f"{path}: values out of range"
    return a.reshape(size, size, size, 3)  # [b][g][r]

def apply(lut, img):
    n = lut.shape[0]
    x = img.astype(float) / 255 * (n - 1)
    i0 = np.clip(np.floor(x).astype(int), 0, n - 2); f = x - i0
    r0, g0, b0 = i0[..., 0], i0[..., 1], i0[..., 2]
    fr, fg, fb = f[..., :1], f[..., 1:2], f[..., 2:]
    out = 0
    for db in (0, 1):
        for dg in (0, 1):
            for dr in (0, 1):
                w = (fr if dr else 1 - fr) * (fg if dg else 1 - fg) * (fb if db else 1 - fb)
                out = out + w * lut[b0 + db, g0 + dg, r0 + dr]
    return (np.clip(out, 0, 1) * 255 + .5).astype(np.uint8)

def main(cdir, out, imgs):
    order = ["Natural", "Classic", "Timeless", "Mono", "Mono HC"]
    cubes = sorted(glob.glob(os.path.join(cdir, "*.cube")), key=lambda p: next((i for i, o in enumerate(order) if p.endswith(f"RF {o}.cube")), 99))
    luts = {}
    for c in cubes:
        lut = load_cube(c); name = os.path.basename(c)[:-5]; luts[name] = lut
        grey = np.array([lut[i, i, i] for i in range(lut.shape[0])])
        mono = np.all(np.diff(grey.mean(1)) > 0)
        print(f"OK {name}: {lut.shape[0]}^3, black->{grey[0].round(3)}, white->{grey[-1].round(3)}, grey ramp increasing={mono}")
    H = 220
    srcs = []
    for p in imgs:
        im = Image.open(p).convert("RGB"); w = int(im.width * H / im.height)
        srcs.append(np.asarray(im.resize((w, H), Image.LANCZOS)))
    cols = ["Original"] + list(luts)
    W = max(s.shape[1] for s in srcs)
    sheet = Image.new("RGB", (W * len(cols), (H + 24) * len(srcs) + 6), (24, 24, 24))
    d = ImageDraw.Draw(sheet)
    for ci, name in enumerate(cols):
        for ri, s in enumerate(srcs):
            img = s if name == "Original" else apply(luts[name], s)
            sheet.paste(Image.fromarray(img), (ci * W, 24 + ri * (H + 24)))
        d.text((ci * W + 6, 6), name, fill=(240, 240, 240))
    sheet.save(out); print("saved", out, sheet.size)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
