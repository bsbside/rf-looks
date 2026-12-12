# RF Looks

Original rangefinder-inspired looks for Sony a7CR photos, plus a one-tap Mac tool.
These are original looks tuned by eye. They contain no Leica files or branding.

![Before and after](docs/preview-before-after.png)

| Folder | What's in it |
|---|---|
| `cubes/` | Five 3D LUTs (`.cube`, 33³, sRGB): RF Natural, RF Classic, RF Timeless, RF Mono, RF Mono HC. Works in Pixelmator Pro, Final Cut Pro, Photoshop, Resolve. See [docs/LUTS.md](docs/LUTS.md). |
| `mac/` | `rflook`: Swift command-line tool that applies a look + vignette + grain to ARW/JPEG/HEIC at full resolution, plus a Finder Quick Action. See [mac/SETUP.md](mac/SETUP.md). |
| `tools/` | Python scripts that generate the LUTs and render previews. |

## Quick start (Mac)
```
git clone https://github.com/bsbside/rf-looks ~/Developer/rf-looks
cd ~/Developer/rf-looks/mac && zsh install.sh
~/.local/bin/rflook --look "RF Classic" ~/Desktop/test/*.ARW
```

## Roadmap
- [x] Milestone 1: LUT pack
- [ ] Milestone 2: `rflook` Mac tool + Finder Quick Action (written, awaiting first build on macOS)
- [ ] SwiftUI Mac app with live preview
- [ ] iPhone app that keeps full resolution (no 12MP cap)
