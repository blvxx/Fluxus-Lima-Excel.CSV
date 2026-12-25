$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

python -m pip install ".[desktop,desktop-build]"
if ($LASTEXITCODE -ne 0) {
    throw "Could not install the optional desktop dependencies."
}

$pyinstallerLog = Join-Path $env:RUNNER_TEMP "pyinstaller-windows-debug.log"
python -m PyInstaller --log-level DEBUG --clean --noconfirm --onedir --windowed --name FluxusLima --hidden-import bottle --collect-data fluxus_lima --collect-submodules pythonnet --collect-submodules clr_loader --exclude-module webview.__pyinstaller --exclude-module PyInstaller --exclude-module altgraph --exclude-module macholib --exclude-module pefile --exclude-module pyinstaller_hooks_contrib --exclude-module PyQt5 --exclude-module PyQt6 --exclude-module PySide2 --exclude-module PySide6 --exclude-module cefpython3 scripts/desktop_entry.py 2>&1 | Tee-Object -FilePath $pyinstallerLog
if ($LASTEXITCODE -ne 0) {
    throw "The Windows desktop bundle could not be built."
}

$bundle = Join-Path (Get-Location) "dist/FluxusLima/FluxusLima.exe"
if (-not (Test-Path -LiteralPath $bundle -PathType Leaf)) {
    throw "The expected desktop executable was not created: $bundle"
}

# Pin the runtime/dependency versions whose selected notices are bundled.
@'
import importlib.metadata as metadata
import sqlite3
import ssl
import sys

if sys.version_info[:3] != (3, 14, 11):
    raise SystemExit(f"Expected CPython 3.14.11, got {sys.version.split()[0]}")
if ssl.OPENSSL_VERSION != "OpenSSL 3.5.10 1 Dec 2026":
    raise SystemExit(f"Review OpenSSL notice for: {ssl.OPENSSL_VERSION}")
if sqlite3.sqlite_version != "3.50.4":
    raise SystemExit(f"Review SQLite notice for: {sqlite3.sqlite_version}")
expected = {
    "pythonnet": "3.2.1",
    "clr_loader": "0.3.1",
    "cffi": "2.1.1",
    "pywebview": "6.2.1",
    "pyinstaller": "6.22.3",
    "setuptools": "84.2.1",
    "openpyxl": "3.1.5",
    "et-xmlfile": "2.0.0",
    "proxy_tools": "0.1.0",
    "pycparser": "3.12",
    "pywin32-ctypes": "0.2.3",
}
for package, version in expected.items():
    actual = metadata.version(package)
    if actual != version:
        raise SystemExit(f"Review {package} notice: expected {version}, got {actual}")
'@ | python -
if ($LASTEXITCODE -ne 0) {
    throw "A pinned Windows runtime/dependency version changed; review its notice before packaging."
}

$bundleRoot = Join-Path (Get-Location) "dist/FluxusLima"
$webviewDlls = @(
    Get-ChildItem -LiteralPath $bundleRoot -Recurse -File -Filter "Microsoft.Web.WebView2.Core.dll"
    Get-ChildItem -LiteralPath $bundleRoot -Recurse -File -Filter "Microsoft.Web.WebView2.WinForms.dll"
)
if ($webviewDlls.Count -ne 2) {
    throw "Expected both Microsoft WebView2 SDK assemblies in the bundle."
}
foreach ($dll in $webviewDlls) {
    $binaryText = [System.Text.Encoding]::ASCII.GetString([System.IO.File]::ReadAllBytes($dll.FullName))
    if (-not $binaryText.Contains("1.0.3856.49")) {
        throw "Unexpected WebView2 SDK version in $($dll.Name); review MICROSOFT_WEBVIEW2_LICENSE.txt."
    }
}

# Pin the exact CPython binary-dependency artifacts verified against python/cpython-bin-deps.
# These SHA-256 values correspond to amd64/libffi-8.dll (libffi-3.4.4),
# amd64/libcrypto-3.dll and amd64/libssl-3.dll (openssl-bin-3.5.10).
$expectedNativeDlls = [ordered]@{
    "libffi-8.dll" = "EFF52743773EB550FCC6CE3EFC37C85724502233B6B002A35496D828BD7B280A"
    "libcrypto-3.dll" = "2E9C9FC7863E9EEB8BC5A75B6E149425FE89E55BD6215928DAEEDBA495BAA01A"
    "libssl-3.dll" = "BB341D208EFC9BD568EE39200C7FE590057A4FFC08F1553978E11CD740E0CAA9"
}
foreach ($name in $expectedNativeDlls.Keys) {
    $matches = @(Get-ChildItem -LiteralPath $bundleRoot -Recurse -File -Filter $name)
    if ($matches.Count -ne 1) {
        throw "Expected exactly one $name in the Windows bundle; found $($matches.Count)."
    }
    $actualHash = (Get-FileHash -LiteralPath $matches[0].FullName -Algorithm SHA256).Hash.ToUpperInvariant()
    if ($actualHash -ne $expectedNativeDlls[$name]) {
        throw "Unexpected SHA-256 for $name; review the CPython native dependency provenance and notices."
    }
}

# CPython 3.14.11 carries the supported v14.51 runtime in its official Windows x64 distribution.
$expectedVCRuntime = [ordered]@{
    "vcruntime140.dll" = "D1F4225DF2CD877DBF130D5668A021DCE3F94118455FF5EC952061C30AFC9CE7"
    "vcruntime140_1.dll" = "A7146C08F89FE5B04541AB507CDB59FF7B44534D4BA3C668A426C6450A03434E"
}
foreach ($name in $expectedVCRuntime.Keys) {
    $matches = @(Get-ChildItem -LiteralPath $bundleRoot -Recurse -File -Filter $name)
    if ($matches.Count -ne 1) { throw "Expected exactly one $name in the Windows bundle; found $($matches.Count)." }
    $version = $matches[0].VersionInfo.ProductVersion
    if ($version -ne "14.51.36247.0") { throw "Expected VCRUNTIME 14.51.36247.0 in $name, got $version." }
    $actualHash = (Get-FileHash -LiteralPath $matches[0].FullName -Algorithm SHA256).Hash.ToUpperInvariant()
    if ($actualHash -ne $expectedVCRuntime[$name]) { throw "Unexpected SHA-256 for $name; review official CPython 3.14.11 runtime." }
}

$licenseDirectory = Join-Path $bundleRoot "licenses"
New-Item -ItemType Directory -Force -Path $licenseDirectory | Out-Null
foreach ($name in @("THIRD_PARTY_NOTICES.txt", "MICROSOFT_WEBVIEW2_LICENSE.txt", "PYINSTALLER_COPYING.txt")) {
    $source = Join-Path (Get-Location) "licenses/$name"
    $destination = Join-Path $licenseDirectory $name
    if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
        throw "Required license file is missing: $source"
    }
    Copy-Item -LiteralPath $source -Destination $destination
    $sourceHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
    $bundleHash = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash
    if ($sourceHash -ne $bundleHash) {
        throw "The bundled license file does not match its reviewed source: $name"
    }
}

$noticePath = Join-Path $licenseDirectory "THIRD_PARTY_NOTICES.txt"
if (-not (Select-String -LiteralPath $noticePath -Pattern "official CPython 3.14.11 Windows x64 distribution" -Quiet) -or
    -not (Select-String -LiteralPath $noticePath -Pattern "14.51.36247.0" -Quiet)) {
    throw "Windows notice does not document the pinned CPython VCRUNTIME source and version."
}

Write-Host "Verified selected Windows notices, PyInstaller licensing and pinned runtime versions."
python scripts/build-desktop-verify.py $bundle windows --runtime-root (Join-Path $bundleRoot "_internal")
if ($LASTEXITCODE -ne 0) {
    throw "The Windows frozen archive contains unexpected build-time modules or is missing required runtime modules."
}

# Emit a reproducible inventory of every PE executable and DLL shipped in the bundle.
$metadataDirectory = Join-Path $bundleRoot "metadata"
New-Item -ItemType Directory -Force -Path $metadataDirectory | Out-Null
$peInventory = @()
foreach ($file in (Get-ChildItem -LiteralPath $bundleRoot -Recurse -File | Where-Object { $_.Extension -in @(".dll", ".exe") } | Sort-Object FullName)) {
    $bytes = [System.IO.File]::ReadAllBytes($file.FullName)
    $machine = "Unknown"
    if ($bytes.Length -ge 64) {
        $peOffset = [BitConverter]::ToInt32($bytes, 0x3C)
        if ($peOffset -ge 0 -and $peOffset + 6 -le $bytes.Length -and
            $bytes[$peOffset] -eq 0x50 -and $bytes[$peOffset + 1] -eq 0x45 -and
            $bytes[$peOffset + 2] -eq 0 -and $bytes[$peOffset + 3] -eq 0) {
            $machineCode = [BitConverter]::ToUInt16($bytes, $peOffset + 4)
            $machine = switch ($machineCode) {
                0x8664 { "x64" }
                0x014c { "x86" }
                0xAA64 { "ARM64" }
                default { "Unknown (0x{0:X4})" -f $machineCode }
            }
        }
    }
    $signature = Get-AuthenticodeSignature -LiteralPath $file.FullName
    $version = $file.VersionInfo
    $peInventory += [pscustomobject]@{
        Path = $file.FullName.Substring($bundleRoot.Length).TrimStart("\\")
        FileName = $file.Name
        Machine = $machine
        FileVersion = $version.FileVersion
        ProductVersion = $version.ProductVersion
        CompanyName = $version.CompanyName
        ProductName = $version.ProductName
        SignatureStatus = [string]$signature.Status
        SignerSubject = if ($signature.SignerCertificate) { $signature.SignerCertificate.Subject } else { $null }
        SHA256 = (Get-FileHash -LiteralPath $file.FullName -Algorithm SHA256).Hash.ToUpperInvariant()
        SizeBytes = $file.Length
    }
}
$bundledUcrt = @($peInventory | Where-Object { $_.FileName -ieq "ucrtbase.dll" } | ForEach-Object {
    [ordered]@{ Path = $_.Path; Machine = $_.Machine; ProductVersion = $_.ProductVersion; SHA256 = $_.SHA256 }
})

# Compare the bundled UCRT against likely runner sources. This is diagnostic only.
$ucrtSourceFiles = @()
$pyinstallerUcrtPath = $null
if (Test-Path -LiteralPath $pyinstallerLog -PathType Leaf) {
    $resolution = Select-String -LiteralPath $pyinstallerLog -Pattern "resolved path: '([^']*ucrtbase\.dll)'" | Select-Object -First 1
    if ($resolution -and $resolution.Matches[0].Groups[1].Value) {
        $pyinstallerUcrtPath = $resolution.Matches[0].Groups[1].Value
        if (Test-Path -LiteralPath $pyinstallerUcrtPath -PathType Leaf) {
            $ucrtSourceFiles += Get-Item -LiteralPath $pyinstallerUcrtPath
        }
    }
}
$pythonRoot = Split-Path (Get-Command python).Source -Parent
$optionalSourceRoots = @()
if (-not [string]::IsNullOrWhiteSpace(${env:ProgramFiles(x86)})) {
    $optionalSourceRoots += Join-Path ${env:ProgramFiles(x86)} "Windows Kits/10/Redist"
}
foreach ($sdkRoot in @($env:WindowsSdkDir, $env:UniversalCRTSdkDir)) {
    if (-not [string]::IsNullOrWhiteSpace($sdkRoot)) {
        $optionalSourceRoots += Join-Path $sdkRoot "Redist"
    }
}
if (-not [string]::IsNullOrWhiteSpace($env:VSINSTALLDIR)) {
    $optionalSourceRoots += Join-Path $env:VSINSTALLDIR "VC/Redist"
}
if (-not [string]::IsNullOrWhiteSpace($env:VCToolsRedistDir)) {
    $optionalSourceRoots += $env:VCToolsRedistDir
}
$sourceRoots = @(
    (Join-Path $env:WINDIR "System32"),
    (Join-Path $env:WINDIR "SysWOW64"),
    $pythonRoot
) + $optionalSourceRoots | Where-Object { -not [string]::IsNullOrWhiteSpace($_) } | Sort-Object -Unique
foreach ($root in $sourceRoots) {
    if (Test-Path -LiteralPath $root -PathType Container) {
        $ucrtSourceFiles += Get-ChildItem -LiteralPath $root -Filter "ucrtbase.dll" -File -Recurse -ErrorAction SilentlyContinue
    }
}
$winSxsRoot = Join-Path $env:WINDIR "WinSxS"
if (Test-Path -LiteralPath $winSxsRoot -PathType Container) {
    $ucrtComponents = Get-ChildItem -LiteralPath $winSxsRoot -Directory -Filter "*microsoft-windows-ucrt*" -ErrorAction SilentlyContinue
    foreach ($component in $ucrtComponents) {
        $candidate = Join-Path $component.FullName "ucrtbase.dll"
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            $ucrtSourceFiles += Get-Item -LiteralPath $candidate
        }
    }
}
$ucrtSourceCandidates = @($ucrtSourceFiles | Sort-Object FullName -Unique | ForEach-Object {
    $candidateHash = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToUpperInvariant()
    [ordered]@{
        Path = $_.FullName
        ProductVersion = $_.VersionInfo.ProductVersion
        SHA256 = $candidateHash
        MatchesBundledCopy = [bool]($bundledUcrt | Where-Object { $_.SHA256 -eq $candidateHash })
    }
})
$matchingUcrtSources = @($ucrtSourceCandidates | Where-Object MatchesBundledCopy)
Write-Host "Bundled ucrtbase.dll copies: $($bundledUcrt.Count)"
Write-Host "Matching UCRT source candidates: $($matchingUcrtSources.Count)"
foreach ($match in $matchingUcrtSources) { Write-Host "UCRT_SOURCE_MATCH: $($match.Path) [$($match.ProductVersion)]" }

# Compare every bundled API-set forwarder with files next to the exact PyInstaller-resolved UCRT.
# This is a read-only provenance check; it does not change the bundle.
$bundledApiSetFiles = @($peInventory | Where-Object { $_.FileName -match '^(api|ext)-ms-win-.*\.dll    SchemaVersion = 1
    GeneratedAtUtc = [DateTime]::UtcNow.ToString("o")
    Python = "CPython 3.14.11 x64"
    BundleRoot = "FluxusLima/"
    SystemRuntime = @(
        [ordered]@{
            Name = "ucrtbase.dll"
            Resolution = "CPython loaded the Windows system UCRT in CI; a separate private copy is also present in the desktop bundle."
            VerifiedLoadedPath = "C:\Windows\System32\ucrtbase.dll"
            VerifiedBy = "Windows CPython 3.14.11 and 3.12 CI process-module inspection"
            BundledCopies = $bundledUcrt
            SourceCandidates = $ucrtSourceCandidates
            MatchingSourceCandidates = $matchingUcrtSources
            BuildEnvironment = [ordered]@{
                WindowsSdkDir = $env:WindowsSdkDir
                UniversalCRTSdkDir = $env:UniversalCRTSdkDir
                VCToolsInstallDir = $env:VCToolsInstallDir
                VCToolsRedistDir = $env:VCToolsRedistDir
                VSINSTALLDIR = $env:VSINSTALLDIR
            }
            PyInstallerResolvedSourcePath = $pyinstallerUcrtPath
            ApiSetBundledFileCount = $bundledApiSetFiles.Count
            ApiSetSourceCandidates = $apiSetSourceCandidates
            ApiSetMatchingFiles = $apiSetMatchingFiles
            Note = "PyInstaller DEBUG resolved source path and UCRT hash are recorded; every bundled API-set DLL is compared by SHA-256 with a same-name file beside that resolved source. No payload files are modified."
        }
    )
    Files = $peInventory
}
$inventoryPath = Join-Path $metadataDirectory "windows-runtime-inventory.json"
$runtimeInventory | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $inventoryPath -Encoding utf8
Write-Host "Windows PE runtime inventory: $($peInventory.Count) files"
Write-Host "Windows PE inventory SHA-256: $((Get-FileHash -LiteralPath $inventoryPath -Algorithm SHA256).Hash)"

Write-Host "Desktop bundle created: $bundle"
 })
$apiSetSourceCandidates = @()
$apiSetMatchingFiles = @()
if ($pyinstallerUcrtPath -and (Test-Path -LiteralPath $pyinstallerUcrtPath -PathType Leaf)) {
    $pyinstallerSourceDirectory = Split-Path $pyinstallerUcrtPath -Parent
    foreach ($bundledApiSet in $bundledApiSetFiles) {
        $source = Join-Path $pyinstallerSourceDirectory $bundledApiSet.FileName
        if (Test-Path -LiteralPath $source -PathType Leaf) {
            $sourceHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash.ToUpperInvariant()
            $matchesBundle = $sourceHash -eq $bundledApiSet.SHA256
            $candidate = [ordered]@{
                BundlePath = $bundledApiSet.Path
                SourcePath = $source
                ProductVersion = (Get-Item -LiteralPath $source).VersionInfo.ProductVersion
                SourceSHA256 = $sourceHash
                BundleSHA256 = $bundledApiSet.SHA256
                MatchesBundledCopy = [bool]$matchesBundle
            }
            $apiSetSourceCandidates += $candidate
            if ($matchesBundle) { $apiSetMatchingFiles += $candidate }
        }
    }
}
Write-Host "Bundled API-set DLLs: $($bundledApiSetFiles.Count)"
Write-Host "API-set source files found beside PyInstaller UCRT: $($apiSetSourceCandidates.Count)"
Write-Host "API-set exact SHA-256 matches: $($apiSetMatchingFiles.Count)"

$runtimeInventory = [ordered]@{
    SchemaVersion = 1
    GeneratedAtUtc = [DateTime]::UtcNow.ToString("o")
    Python = "CPython 3.14.11 x64"
    BundleRoot = "FluxusLima/"
    SystemRuntime = @(
        [ordered]@{
            Name = "ucrtbase.dll"
            Resolution = "CPython loaded the Windows system UCRT in CI; a separate private copy is also present in the desktop bundle."
            VerifiedLoadedPath = "C:\Windows\System32\ucrtbase.dll"
            VerifiedBy = "Windows CPython 3.14.11 and 3.12 CI process-module inspection"
            BundledCopies = $bundledUcrt
            SourceCandidates = $ucrtSourceCandidates
            MatchingSourceCandidates = $matchingUcrtSources
            BuildEnvironment = [ordered]@{
                WindowsSdkDir = $env:WindowsSdkDir
                UniversalCRTSdkDir = $env:UniversalCRTSdkDir
                VCToolsInstallDir = $env:VCToolsInstallDir
                VCToolsRedistDir = $env:VCToolsRedistDir
                VSINSTALLDIR = $env:VSINSTALLDIR
            }
            PyInstallerResolvedSourcePath = $pyinstallerUcrtPath
            Note = "PyInstaller DEBUG resolved source path is captured and its file hash is compared with the bundled copy; candidate scan also includes runner SDK and Visual Studio redist roots."
        }
    )
    Files = $peInventory
}
$inventoryPath = Join-Path $metadataDirectory "windows-runtime-inventory.json"
$runtimeInventory | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $inventoryPath -Encoding utf8
Write-Host "Windows PE runtime inventory: $($peInventory.Count) files"
Write-Host "Windows PE inventory SHA-256: $((Get-FileHash -LiteralPath $inventoryPath -Algorithm SHA256).Hash)"

Write-Host "Desktop bundle created: $bundle"
