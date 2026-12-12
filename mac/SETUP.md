# Milestone 2: one-tap looks on the Mac

`rflook` is a small command-line program. It opens a photo (including a7CR `.ARW` raws), applies an RF look, adds a vignette and fine grain, and saves a **full-resolution** copy next to the original. Your originals are never changed.

Apple's RAW engine officially supports the "Sony Alpha 7CR" ([Apple's RAW list](https://support.apple.com/127493)), so no extra raw software is needed.

## Step 1: Build and install (about 2 minutes, one time)
1. Open **Terminal** and run:
   ```
   xcode-select --install          # only if you've never installed developer tools
   git clone https://github.com/bsbside/rf-looks ~/Developer/rf-looks
   cd ~/Developer/rf-looks/mac
   zsh install.sh
   ```
2. The last lines should list your five looks.

## Step 2: Test milestone (please send me the output)
Copy one ARW and one JPEG into a test folder, then run:
```
~/.local/bin/rflook --look "RF Classic" ~/Desktop/test/*.ARW ~/Desktop/test/*.JPG
```
Expected output looks like:
`[1/2] DSC01234.ARW -> DSC01234 RF Classic.heic  (9504 x 6336, 2.1s)`

9504 × 6336 is the a7CR's full 61MP size. If you see an error instead, paste it here exactly.

Handy options:
| Option | Default | What it does |
|---|---|---|
| `--look "RF Mono HC"` | RF Classic | Which look |
| `--strength 0.7` | 1.0 | Blend toward the original |
| `--vignette 0` | 0.35 | Corner darkening (0 = off) |
| `--grain 0` | 0.25 | Film grain (0 = off) |
| `--format jpeg` | heic | Output type |
| `--out ~/Pictures/RF` | same folder | Where to save |

## Step 3: Right-click "one tap" in Finder (after Step 2 works)
1. Open **Shortcuts** → Settings → Advanced → turn on **Allow Running Scripts**.
2. New shortcut, name it **RF Classic**.
3. In the shortcut's details (ⓘ), turn on **Use as Quick Action** and **Finder**.
4. Set it to receive **Images and Files** from Quick Actions.
5. Add the action **Run Shell Script**: Shell `zsh`, Pass Input `as arguments`, script:
   ```
   ~/.local/bin/rflook --look "RF Classic" "$@"
   ```
6. Duplicate the shortcut for each favourite look and change the name in both places.

Now select photos in Finder → right-click → **Quick Actions** → **RF Classic**.
