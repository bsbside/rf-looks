# RF Looks v1 (milestone 1)

Five original rangefinder-inspired looks as 3D LUTs (`.cube`, 33×33×33, sRGB in and out).
These are our own looks tuned by eye. They are not Leica's files and carry no Leica branding.

| File | Inspired by the feel of | What it does |
|---|---|---|
| RF Natural | Natural | Gentle contrast, soft highlight roll-off, calmer greens and blues |
| RF Classic | Classic | Rich reds, olive greens, deep blues, warm highlights, cool-neutral shadows |
| RF Timeless | Eternal | Faded blacks, creamy warm tone, muted colours, teal-green shadows |
| RF Mono | Monochrome | Soft B&W with a skin-friendly red-leaning mix |
| RF Mono HC | Monochrome High Contrast | Deep blacks, bright whites, darker skies (orange-filter mix) |

## Try them in Pixelmator Pro (Mac)
1. Unzip `RF-Looks-v1.zip`.
2. Open an a7CR ARW or JPEG in Pixelmator Pro and finish the basic RAW adjustments (exposure, white balance).
3. In **Color Adjustments**, turn on **LUT**, open the LUT pop-up menu and import the `.cube` files. They stay in your LUT library after that. Apple's steps: https://support.apple.com/guide/pixelmator-pro/pixb0deeff19/mac
4. Pick a look. Use the LUT's intensity slider if you want it subtler.

Final Cut Pro, Photoshop (Color Lookup layer) and DaVinci Resolve also read these files.

## Not in the LUT yet
A LUT can only change colours, so the vignette (dark corners) and grain are not included. The Mac app in milestone 2 adds them.

## Rebuild or tweak
`tools/make_looks.py` builds the files. Each look is a tone curve plus colour shifts you can edit.
`tools/preview.py` checks the files and renders `preview-before-after.png`.
```
python3 -m pip install numpy pillow
python3 tools/make_looks.py cubes
```
