#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."
python -m pip install ".[desktop,desktop-build]"

python -m PyInstaller --clean --noconfirm --onedir --windowed --name FluxusLima --hidden-import bottle --collect-data fluxus_lima --collect-all objc --collect-submodules Foundation --collect-submodules AppKit --collect-submodules WebKit --exclude-module webview.__pyinstaller --exclude-module PyInstaller --exclude-module altgraph --exclude-module macholib --exclude-module pefile --exclude-module pyinstaller_hooks_contrib --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module PySide2 --exclude-module PySide6 --exclude-module cefpython3 scripts/desktop_entry.py

bundle="dist/FluxusLima.app"
executable="$bundle/Contents/MacOS/FluxusLima"
if [[ ! -x "$executable" ]]; then
  echo "Expected desktop app was not created: $bundle" >&2
  exit 1
fi

python - <<'PY'
import importlib.metadata as metadata
import sqlite3
import ssl
import sys

if sys.version_info[:3] != (3, 12, 10):
    raise SystemExit(f"Expected CPython 3.12.10, got {sys.version.split()[0]}")
if ssl.OPENSSL_VERSION != "OpenSSL 3.0.16 11 Feb 2025":
    raise SystemExit(f"Review OpenSSL notice for: {ssl.OPENSSL_VERSION}")
if sqlite3.sqlite_version != "3.49.1":
    raise SystemExit(f"Review SQLite notice for: {sqlite3.sqlite_version}")
expected = {
    "pyobjc-core": "13.1",
    "pyobjc-framework-Cocoa": "13.1",
    "pyobjc-framework-Quartz": "13.1",
    "pyobjc-framework-WebKit": "13.1",
    "pyobjc-framework-security": "13.1",
    "pyobjc-framework-UniformTypeIdentifiers": "13.1",
    "pywebview": "6.2.1",
    "pyinstaller": "6.22.3",
    "openpyxl": "3.1.5",
    "et-xmlfile": "2.0.0",
    "proxy_tools": "0.1.0",
}
for package, version in expected.items():
    actual = metadata.version(package)
    if actual != version:
        raise SystemExit(f"Review {package} notice: expected {version}, got {actual}")
PY

python - <<'PY'
from pathlib import Path

webview_lib = Path("dist/FluxusLima.app/Contents/Resources/webview/lib")
if webview_lib.exists():
    raise SystemExit(
        "macOS must not bundle the Windows WebView2 redistributable directory."
    )
PY
python - <<'PY'
from pathlib import Path

root = Path("dist/FluxusLima.app")
forbidden_names = {
    "Microsoft.Web.WebView2.Core.dll",
    "Microsoft.Web.WebView2.WinForms.dll",
    "WebView2Loader.dll",
    "WebBrowserInterop.x64.dll",
    "WebBrowserInterop.x86.dll",
    "pywebview-android.jar",
    "MICROSOFT_WEBVIEW2_LICENSE.txt",
}
found = sorted(path for path in root.rglob("*") if path.is_file() and path.name in forbidden_names)
if found:
    raise SystemExit("Windows/Android WebView payload found in macOS app: " + ", ".join(map(str, found)))
PY

license_dir="$bundle/Contents/Resources/licenses"
mkdir -p "$license_dir"
for name in THIRD_PARTY_NOTICES_MACOS.txt PYINSTALLER_COPYING.txt; do
  source="licenses/$name"
  destination="$license_dir/$name"
  if [[ ! -f "$source" ]]; then
    echo "Required license file is missing: $source" >&2
    exit 1
  fi
  cp "$source" "$destination"
  if ! cmp -s "$source" "$destination"; then
    echo "Bundled notice differs from reviewed source: $name" >&2
    exit 1
  fi
done

if grep -Eiq 'archive also contains Microsoft WebView2|MICROSOFT_WEBVIEW2_LICENSE\.txt' "$license_dir/THIRD_PARTY_NOTICES_MACOS.txt"; then
  echo "macOS notice contains a stale Microsoft WebView2 redistribution claim." >&2
  exit 1
fi

if ! grep -Fq "Bootloader Exception" "$license_dir/PYINSTALLER_COPYING.txt" || ! grep -Fq "Apache License" "$license_dir/PYINSTALLER_COPYING.txt"; then
  echo "PyInstaller bootloader/runtime-hook licensing text is incomplete." >&2
  exit 1
fi

echo "Verified macOS runtime notices, PyInstaller licensing and pinned runtime versions."
python scripts/build-desktop-verify.py "$executable" macos --runtime-root "$bundle/Contents/Resources"
echo "Desktop app bundle created: $bundle"
