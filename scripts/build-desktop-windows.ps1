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
if (-not (Test-Path -LiteralPath $bundle -PathType Leaf)) {
    throw "The expected desktop executable was not created: $bundle"
}

# Keep the bundled notices tied to the exact dependency versions reviewed in
# the Windows desktop SBOM. Fail closed when an upstream update needs a review.
$expectedDesktopDependencies = @(
    @{ Name = "pythonnet"; Version = "3.2.1" },
    @{ Name = "clr_loader"; Version = "0.3.1" }
)
foreach ($dependency in $expectedDesktopDependencies) {
    $versionOutput = & python -c "import importlib.metadata, sys; print(importlib.metadata.version(sys.argv[1]))" $dependency.Name
    if ($LASTEXITCODE -ne 0) {
        throw "Could not read the installed version of $($dependency.Name)."
    }
    $actualVersion = ([string]$versionOutput).Trim()
    if ($actualVersion -ne $dependency.Version) {
        throw "Unexpected $($dependency.Name) version $actualVersion; review its license before updating the bundled notice."
    }
}

$noticesSource = Join-Path (Get-Location) "licenses/THIRD_PARTY_NOTICES.txt"
if (-not (Test-Path -LiteralPath $noticesSource -PathType Leaf)) {
    throw "The reviewed third-party license notice file is missing: $noticesSource"
}

$noticesDestination = Join-Path (Get-Location) "dist/FluxusLima/licenses/THIRD_PARTY_NOTICES.txt"
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $noticesDestination) | Out-Null
Copy-Item -LiteralPath $noticesSource -Destination $noticesDestination

$sourceHash = (Get-FileHash -LiteralPath $noticesSource -Algorithm SHA256).Hash
$bundleHash = (Get-FileHash -LiteralPath $noticesDestination -Algorithm SHA256).Hash
if ($sourceHash -ne $bundleHash) {
    throw "The third-party license notices in the desktop bundle do not match the reviewed source file."
}

Write-Host "Verified third-party notices for pythonnet 3.2.1 and clr_loader 0.3.1."
Write-Host "Desktop bundle created: $bundle"
