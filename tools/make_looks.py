#!/usr/bin/env python3
"""
Rangefinder Looks — original 3D LUT generator.

Builds .cube files (Adobe/Resolve 3D LUT format, 33x33x33) that work in
Pixelmator Pro, Final Cut Pro, Lightroom, Photoshop, DaVinci Resolve.

Input/output assumed: display-referred sRGB (what you see after RAW development).
Each look = tone curve + colour shaping + saturation + split toning.
Vignette and grain are NOT in the LUT (a LUT can only remap colours); the
Mac app adds those in milestone 2.

Usage: python3 make_looks.py <out_dir>
"""
import sys, os
import numpy as np

SIZE = 33  # 33^3 is the common size; fine detail, small file (~1 MB)

# ---------- helpers ----------------------------------------------------------

def mono_spline(xs, ys):
    """Monotone cubic (Fritsch-Carlson) curve through control points -> f(x)."""
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    d = np.diff(ys) / np.diff(xs)
    m = np.concatenate([[d[0]], (d[:-1] + d[1:]) / 2, [d[-1]]])
    for i in range(len(d)):
        if d[i] == 0:
            m[i] = m[i + 1] = 0
        else:
            a, b = m[i] / d[i], m[i + 1] / d[i]
            s = a * a + b * b
            if s > 9:
                t = 3 / np.sqrt(s)
                m[i], m[i + 1] = t * a * d[i], t * b * d[i]
    def f(x):
        x = np.clip(x, xs[0], xs[-1])
        i = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h
        h00, h10 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t
        h01, h11 = -2*t**3 + 3*t**2, t**3 - t**2
        return h00*ys[i] + h10*h*m[i] + h01*ys[i+1] + h11*h*m[i+1]
    return f

def luma(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722])

def rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    c = mx - mn
    h = np.zeros_like(mx)
    nz = c > 1e-9
    rm = nz & (mx == r); gm = nz & (mx == g) & ~rm; bm = nz & ~rm & ~gm
    h[rm] = ((g - b)[rm] / c[rm]) % 6
    h[gm] = (b - r)[gm] / c[gm] + 2
    h[bm] = (r - g)[bm] / c[bm] + 4
    s = np.where(mx > 1e-9, c / np.maximum(mx, 1e-9), 0)
    return np.stack([h * 60, s, mx], -1)

def hsv_to_rgb(hsv):
    h, s, v = hsv[..., 0] % 360 / 60, hsv[..., 1], hsv[..., 2]
    c = v * s
    x = c * (1 - np.abs(h % 2 - 1))
    z = np.zeros_like(h)
    i = np.floor(h).astype(int) % 6
    table = [(c, x, z), (x, c, z), (z, c, x), (z, x, c), (x, z, c), (c, z, x)]
    out = np.zeros(h.shape + (3,))
    for k, (a, b2, c2) in enumerate(table):
        sel = i == k
        out[sel] = np.stack([a[sel], b2[sel], c2[sel]], -1)
    return out + (v - c)[..., None]

def hue_weight(h, center, width):
    """Smooth 0..1 weight for hues near `center` degrees (cosine window)."""
    d = np.abs((h - center + 180) % 360 - 180)
    return np.where(d < width, 0.5 * (1 + np.cos(np.pi * d / width)), 0)

def hsl_shift(rgb, bands):
    """bands: list of (center_deg, width_deg, hue_shift_deg, sat_mult, val_mult)."""
    hsv = rgb_to_hsv(rgb)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    dh, ds, dv = np.zeros_like(h), np.ones_like(h), np.ones_like(h)
    for c, w, sh, sm, vm in bands:
        wt = hue_weight(h, c, w) * np.clip(s * 4, 0, 1)  # ignore near-greys
        dh += wt * sh
        ds *= 1 + wt * (sm - 1)
        dv *= 1 + wt * (vm - 1)
    return hsv_to_rgb(np.stack([h + dh, np.clip(s * ds, 0, 1), np.clip(v * dv, 0, 1)], -1))

def saturate(rgb, amt):
    y = luma(rgb)[..., None]
    return y + (rgb - y) * amt

def split_tone(rgb, shadow_rgb, highlight_rgb):
    """Add a small tint to shadows and highlights (values are offsets, ~0.0-0.04)."""
    y = luma(rgb)[..., None]
    ws = np.clip(1 - y * 2, 0, 1) ** 1.5
    wh = np.clip(y * 2 - 1, 0, 1) ** 1.5
    return rgb + ws * np.array(shadow_rgb) + wh * np.array(highlight_rgb)

def highlight_rolloff_desat(rgb, start=0.8):
    """Fade colour out near white so bright areas don't clip into harsh hues."""
    y = luma(rgb)[..., None]
    w = np.clip((y - start) / (1 - start), 0, 1) ** 2
    return rgb * (1 - 0.6 * w) + y * 0.6 * w

def to_mono(rgb, weights):
    y = rgb @ np.array(weights) / sum(weights)
    return np.repeat(y[..., None], 3, -1)

# ---------- the looks --------------------------------------------------------
# Tone-curve control points are (input, output) pairs, like a Curves panel.

def look_natural(x):
    curve = mono_spline([0, .1, .25, .5, .75, .9, 1], [.008, .09, .24, .5, .765, .9, .985])
    x = curve(x)
    x = hsl_shift(x, [(100, 50, -3, 0.92, 1.0),     # greens: slightly warmer, calmer
                      (215, 45,  0, 0.95, 0.98)])   # blues: a touch calmer
    x = saturate(x, 0.96)
    x = split_tone(x, [0, 0, .004], [.008, .004, -.004])
    return highlight_rolloff_desat(x, .85)

def look_classic(x):
    curve = mono_spline([0, .08, .25, .5, .75, .92, 1], [.02, .065, .215, .5, .79, .925, .975])
    x = curve(x)
    x = hsl_shift(x, [(0,   30,  2, 1.10, 0.97),    # reds: rich, a bit deeper
                      (30,  25,  0, 1.00, 1.02),    # skin/orange: protected, slight lift
                      (60,  30, -6, 0.85, 1.0),     # yellows toward ochre
                      (110, 55, -10, 0.72, 0.95),   # greens toward olive, muted
                      (200, 40, 6, 0.90, 0.92),     # cyan/sky: deeper
                      (230, 35, -4, 0.95, 0.90)])   # blues: deep, slightly teal
    x = saturate(x, 0.92)
    x = split_tone(x, [-.004, .002, .010], [.014, .006, -.008])
    return highlight_rolloff_desat(x, .8)

def look_timeless(x):
    # Faded, warm, nostalgic: lifted blacks, soft whites, restrained colour.
    curve = mono_spline([0, .1, .3, .5, .7, .9, 1], [.06, .12, .29, .49, .70, .87, .94])
    x = curve(x)
    x = hsl_shift(x, [(0,   30, 8, 0.90, 1.0),      # reds toward orange-brick
                      (60,  35, -4, 0.85, 1.02),    # yellows creamy
                      (110, 55, -14, 0.60, 0.96),   # greens: muted olive
                      (215, 50, -8, 0.70, 0.95)])   # blues: dusty teal
    x = saturate(x, 0.78)
    x = split_tone(x, [-.006, .012, .010], [.022, .012, -.012])
    return highlight_rolloff_desat(x, .78)

def look_mono(x):
    # Soft B&W. Red-leaning mix keeps skin luminous, like a light yellow filter.
    x = to_mono(x, [0.36, 0.54, 0.10])
    curve = mono_spline([0, .1, .3, .5, .7, .9, 1], [.018, .085, .27, .5, .735, .905, .975])
    return curve(x)

def look_mono_hc(x):
    # Punchy B&W: deep blacks, bright whites, orange-filter mix (darker skies).
    x = to_mono(x, [0.45, 0.50, 0.05])
    curve = mono_spline([0, .1, .25, .5, .75, .9, 1], [0, .03, .15, .5, .86, .97, 1])
    return curve(x)

LOOKS = {
    "RF Natural": look_natural,
    "RF Classic": look_classic,
    "RF Timeless": look_timeless,
    "RF Mono": look_mono,
    "RF Mono HC": look_mono_hc,
}

# ---------- .cube writer -----------------------------------------------------

def lattice(n=SIZE):
    """All grid colours in .cube order: red changes fastest, then green, then blue."""
    v = np.linspace(0, 1, n)
    b, g, r = np.meshgrid(v, v, v, indexing="ij")
    return np.stack([r, g, b], -1).reshape(-1, 3)

def write_cube(path, title, table):
    with open(path, "w") as f:
        f.write(f'TITLE "{title}"\n# RF Looks (github.com/bsbside/rf-looks). Original look. sRGB in / sRGB out.\n')
        f.write(f"LUT_3D_SIZE {SIZE}\nDOMAIN_MIN 0.0 0.0 0.0\nDOMAIN_MAX 1.0 1.0 1.0\n")
        for r, g, b in table:
            f.write(f"{r:.6f} {g:.6f} {b:.6f}\n")

def main(out):
    os.makedirs(out, exist_ok=True)
    grid = lattice()
    for name, fn in LOOKS.items():
        table = np.clip(fn(grid.copy()), 0, 1)
        write_cube(os.path.join(out, f"{name}.cube"), name, table)
        print("wrote", name)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cubes")
