$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

python -m pip install ".[desktop,desktop-build]"
if ($LASTEXITCODE -ne 0) {
    throw "Could not install the optional desktop dependencies."
}

python -m PyInstaller --clean --noconfirm --onedir --windowed --name FluxusLima --collect-all webview --collect-all bottle --collect-data fluxus_lima --collect-submodules pythonnet --collect-submodules clr_loader --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module PySide2 --exclude-module PySide6 --exclude-module cefpython3 scripts/desktop_entry.py
if ($LASTEXITCODE -ne 0) {
    throw "The Windows desktop bundle could not be built."
}

$bundle = Join-Path (Get-Location) "dist/FluxusLima/FluxusLima.exe"
if (-not (Test-Path $bundle)) {
    throw "The expected desktop executable was not created: $bundle"
}
Write-Host "Desktop bundle created: $bundle"
