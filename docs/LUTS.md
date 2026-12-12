# The looks

Five original looks as 3D LUTs (`.cube`, 33×33×33, sRGB in and out), tuned by eye for a classic rangefinder feel.

| Look | What it does |
|---|---|
| RF Natural | Gentle contrast, soft highlight roll-off, calmer greens and blues |
| RF Classic | Rich reds, olive greens, deep blues, warm highlights, cool-neutral shadows |
| RF Timeless | Faded blacks, creamy warm tone, muted colours, teal-green shadows |
| RF Mono | Soft black and white with a skin-friendly, red-leaning channel mix |
| RF Mono HC | Deep blacks, bright whites, darker skies (orange-filter-style mix) |

## How each look is built
Each look in [`tools/make_looks.py`](../tools/make_looks.py) is a short recipe:
1. **Tone curve**: a monotone spline through control points, like a Curves panel. Lifting the first point fades the blacks, and lowering the last point softens the whites.
2. **Hue bands**: selected colours get shifted in hue, saturation and brightness. For example, greens move toward olive in RF Classic.
3. **Global saturation**, done in a way that preserves brightness.
4. **Split toning**: a small tint in the shadows and another in the highlights.
5. **Highlight roll-off**: colour fades near white, so bright areas don't clip into harsh hues.

The script evaluates the recipe on a 33³ grid of colours and writes the result as a `.cube` file.

## Use them in Pixelmator Pro (Mac)
1. Open a photo and finish the basic adjustments (exposure, white balance).
2. In **Color Adjustments**, turn on **LUT**, open the LUT menu and import the `.cube` files from `cubes/`. Apple's steps: https://support.apple.com/guide/pixelmator-pro/pixb0deeff19/mac
3. Pick a look, and use the intensity slider to make it subtler.

Final Cut Pro, Photoshop (Color Lookup layer) and DaVinci Resolve also read these files.

## Rebuild or tweak
```
python3 -m pip install numpy pillow
python3 tools/make_looks.py cubes                       # regenerate the LUTs
python3 tools/preview.py cubes docs/preview.png a.jpg b.jpg   # check them and render a before/after sheet
```
A LUT only remaps colours, so vignette and grain live in the `rflook` tool instead.
