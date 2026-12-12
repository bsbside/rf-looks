#!/bin/zsh
# Builds rflook and installs it plus the RF looks. Run from this "mac" folder:
#   zsh install.sh
set -euo pipefail
HERE="${0:A:h}"
BIN="$HOME/.local/bin"
LUTS="$HOME/Library/Application Support/RFLooks"

xcode-select -p >/dev/null 2>&1 || { echo "Install Xcode Command Line Tools first: xcode-select --install"; exit 1; }

echo "Building rflook..."
swiftc -O "$HERE/rflook.swift" -o "$HERE/rflook"

mkdir -p "$BIN" "$LUTS"
cp "$HERE/rflook" "$BIN/rflook"
cp "$HERE/../cubes/"*.cube "$LUTS/"

echo "Installed: $BIN/rflook"
echo "Looks:"; "$BIN/rflook" --list
