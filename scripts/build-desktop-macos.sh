#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python -m pip install ".[desktop,desktop-build]"

python -m PyInstaller --clean --noconfirm --onedir --windowed --name FluxusLima --collect-all webview --collect-all bottle --collect-data fluxus_lima --collect-all objc --collect-submodules Foundation --collect-submodules AppKit --collect-submodules WebKit --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module PySide2 --exclude-module PySide6 --exclude-module cefpython3 scripts/desktop_entry.py

bundle="dist/FluxusLima.app"
executable="$bundle/Contents/MacOS/FluxusLima"
if [[ ! -x "$executable" ]]; then
  echo "Expected desktop app was not created: $bundle" >&2
  exit 1
fi

echo "Desktop app bundle created: $bundle"
