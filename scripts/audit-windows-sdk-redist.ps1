[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$BundleRoot,
    [Parameter(Mandatory = $true)]
    [string]$ReportDirectory
)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"

$report = [ordered]@{
    SchemaVersion = 1
    GeneratedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
    SdkInstallerUrl = "https://go.microsoft.com/fwlink/?linkid=2286561"
    SdkInstaller = $null
    SetupExitCode = $null
    SdkRoot = $null
    SdkRedistPath = $null
    LicenseDirectory = $null
    RedistTxtFiles = @()
    LicenseFiles = @()
    ExpectedBundleFiles = @()
    RedistFilesFound = 0
    ExactHashMatches = 0
    HashMismatches = @()
    MissingFromSdkRedist = @()
    LicenseDocumentMentions = @()
    Errors = @()
}

New-Item -ItemType Directory -Force -Path $ReportDirectory | Out-Null
$workRoot = Join-Path $env:RUNNER_TEMP "fluxus-sdk-1742-audit"
New-Item -ItemType Directory -Force -Path $workRoot | Out-Null
$installerPath = Join-Path $workRoot "winsdksetup.exe"
$setupLog = Join-Path $workRoot "winsdksetup.log"
$isolatedSdkRoot = Join-Path $workRoot "isolated-sdk\Windows Kits\10"

try {
    # download-artifact expands the outer Actions artifact container, leaving the
    # actual product ZIP in BundleRoot. Support both that layout and a raw outer ZIP.
    $innerZip = Get-ChildItem -LiteralPath $BundleRoot -Filter "FluxusLima-windows-x64.zip" -File -Recurse | Select-Object -First 1
    if (-not $innerZip) {
        $outerZip = Get-ChildItem -LiteralPath $BundleRoot -Filter "*.zip" -File | Select-Object -First 1
        if (-not $outerZip) { throw "Downloaded Windows workflow artifact did not contain a ZIP file." }
        $outerExtract = Join-Path $workRoot "outer"
        Expand-Archive -LiteralPath $outerZip.FullName -DestinationPath $outerExtract -Force
        $innerZip = Get-ChildItem -LiteralPath $outerExtract -Filter "FluxusLima-windows-x64.zip" -File -Recurse | Select-Object -First 1
    }
    if (-not $innerZip) { throw "FluxusLima-windows-x64.zip was not found in the downloaded artifact." }

    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $zipCheck = [System.IO.Compression.ZipFile]::OpenRead($innerZip.FullName)
    try {
        $hasInventory = $zipCheck.Entries.FullName -contains "FluxusLima/metadata/windows-runtime-inventory.json"
    }
    finally {
        $zipCheck.Dispose()
    }
    if (-not $hasInventory) { throw "The product ZIP does not contain the expected runtime inventory path." }

    $innerExtract = Join-Path $workRoot "bundle"
    Expand-Archive -LiteralPath $innerZip.FullName -DestinationPath $innerExtract -Force
    $runtimeInventory = Get-ChildItem -LiteralPath $innerExtract -Filter "windows-runtime-inventory.json" -File -Recurse | Select-Object -First 1
    if (-not $runtimeInventory) { throw "windows-runtime-inventory.json is missing from the audited bundle." }

    $inventory = Get-Content -LiteralPath $runtimeInventory.FullName -Raw | ConvertFrom-Json
    if ($inventory.SchemaVersion -ne 1) { throw "Unsupported Windows runtime inventory schema." }
    $runtime = $inventory.SystemRuntime | Where-Object { $_.Name -eq "ucrtbase.dll" } | Select-Object -First 1
    if (-not $runtime -or @($runtime.BundledCopies).Count -ne 1 -or @($runtime.ApiSetMatchingFiles).Count -ne 42) {
        throw "The baseline inventory does not contain one UCRT and 42 API-set files."
    }

    $expected = @()
    foreach ($item in $runtime.BundledCopies) {
        $expected += [pscustomobject]@{
            Name = "ucrtbase.dll"
            BundlePath = $item.Path
            ProductVersion = $item.ProductVersion
            SHA256 = $item.SHA256
        }
    }
    foreach ($item in $runtime.ApiSetMatchingFiles) {
        $name = ($item.BundlePath -split "[\\/]")[-1]
        $expected += [pscustomobject]@{
            Name = $name
            BundlePath = $item.BundlePath
            ProductVersion = $item.ProductVersion
            SHA256 = $item.BundleSHA256
        }
    }
    $report.ExpectedBundleFiles = @($expected | Sort-Object Name)

    # Download the exact SDK installer referenced by Adoptium's reproducible DevKit guide.
    Invoke-WebRequest -Uri $report.SdkInstallerUrl -OutFile $installerPath -MaximumRedirection 10
    $signature = Get-AuthenticodeSignature -FilePath $installerPath
    $installerInfo = (Get-Item -LiteralPath $installerPath).VersionInfo
    $report.SdkInstaller = [ordered]@{
        FileName = "winsdksetup.exe"
        SizeBytes = (Get-Item -LiteralPath $installerPath).Length
        SHA256 = (Get-FileHash -LiteralPath $installerPath -Algorithm SHA256).Hash
        FileVersion = $installerInfo.FileVersion
        ProductVersion = $installerInfo.ProductVersion
        SignatureStatus = [string]$signature.Status
        SignerSubject = if ($signature.SignerCertificate) { $signature.SignerCertificate.Subject } else { $null }
        DownloadUrl = $report.SdkInstallerUrl
    }
    if ($signature.Status -ne "Valid" -or -not $report.SdkInstaller.SignerSubject -or
        $report.SdkInstaller.SignerSubject -notmatch "Microsoft Corporation") {
        throw "The downloaded Windows SDK installer does not have a valid Microsoft Corporation Authenticode signature."
    }

    # Install into a fresh runner-temporary SDK root so a newer SDK preinstalled
    # in the hosted runner cannot silently supply serviced UCRT binaries instead.
    $sdkParent = Split-Path -Parent $isolatedSdkRoot
    New-Item -ItemType Directory -Force -Path $sdkParent | Out-Null
    if (Test-Path -LiteralPath $isolatedSdkRoot) {
        Remove-Item -LiteralPath $isolatedSdkRoot -Recurse -Force
    }
    $arguments = @("/installpath", ('"' + $isolatedSdkRoot + '"'), "/features", "+", "/quiet", "/norestart", "/ceip", "off", "/log", ('"' + $setupLog + '"'))
    $process = Start-Process -FilePath $installerPath -ArgumentList $arguments -PassThru -Wait
    $report.SetupExitCode = $process.ExitCode
    if (Test-Path -LiteralPath $setupLog -PathType Leaf) {
        Copy-Item -LiteralPath $setupLog -Destination (Join-Path $ReportDirectory "winsdksetup.log") -Force
        $report | Out-Null
    }
    if ($process.ExitCode -notin @(0, 3010)) {
        throw "Windows SDK installer returned exit code $($process.ExitCode). See $setupLog."
    }

    $kitsRoot = $isolatedSdkRoot
    $redistPath = Join-Path $kitsRoot "Redist\10.0.26100.0\ucrt\DLLs\x64"
    $licenseRoot = Join-Path $kitsRoot "Licenses\10.0.26100.0"

    $deadline = (Get-Date).AddMinutes(15)
    while (-not (Test-Path -LiteralPath $redistPath -PathType Container) -and (Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 10
    }
    if (-not (Test-Path -LiteralPath $redistPath -PathType Container)) {
        throw "Expected SDK UCRT Redist directory was not installed: $redistPath"
    }
    $report.SdkRoot = $kitsRoot
    $report.SdkRedistPath = $redistPath
    $report.LicenseDirectory = $licenseRoot

    $redistTxt = @(Get-ChildItem -LiteralPath $kitsRoot -Filter "Redist.txt" -File -Recurse -ErrorAction SilentlyContinue)
    $redistArchiveRoot = Join-Path $ReportDirectory "SDK-RedistMetadata"
    New-Item -ItemType Directory -Force -Path $redistArchiveRoot | Out-Null
    $report.RedistTxtFiles = @($redistTxt | ForEach-Object {
        $destination = Join-Path $redistArchiveRoot $_.Name
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
        [pscustomobject]@{
            Path = $_.FullName
            ReportCopy = $destination
            SizeBytes = $_.Length
            SHA256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    })

    $licenseFiles = @()
    if (Test-Path -LiteralPath $licenseRoot -PathType Container) {
        $licenseFiles = @(Get-ChildItem -LiteralPath $licenseRoot -File -Recurse -ErrorAction SilentlyContinue)
    }
    $licenseArchiveRoot = Join-Path $ReportDirectory "SDK-LicenseFiles"
    New-Item -ItemType Directory -Force -Path $licenseArchiveRoot | Out-Null
    $report.LicenseFiles = @($licenseFiles | ForEach-Object {
        $relative = $_.FullName.Substring($licenseRoot.Length).TrimStart("\")
        $destination = Join-Path $licenseArchiveRoot $relative
        $destinationParent = Split-Path -Parent $destination
        New-Item -ItemType Directory -Force -Path $destinationParent | Out-Null
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
        [pscustomobject]@{
            Name = $_.Name
            RelativePath = $relative
            ReportCopy = $destination
            SizeBytes = $_.Length
            SHA256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    })

    $licenseDocuments = @($redistTxt)
    $licenseDocuments += @($licenseFiles | Where-Object { $_.Extension -in @(".txt", ".rtf", ".html", ".htm", ".md") })

    $sdkDlls = @(Get-ChildItem -LiteralPath $redistPath -Filter "*.dll" -File)
    $report.RedistFilesFound = $sdkDlls.Count

    foreach ($item in $expected) {
        $source = Join-Path $redistPath $item.Name
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            $report.MissingFromSdkRedist += $item.Name
            continue
        }

        $actualHash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
        $fileInfo = (Get-Item -LiteralPath $source).VersionInfo
        $actualVersion = $fileInfo.ProductVersion
        $match = $actualHash -eq $item.SHA256
        if ($match) { $report.ExactHashMatches++ }
        else {
            $report.HashMismatches += [pscustomobject]@{
                Name = $item.Name
                ExpectedSHA256 = $item.SHA256
                ActualSHA256 = $actualHash
                ExpectedProductVersion = $item.ProductVersion
                ActualProductVersion = $actualVersion
            }
        }

        $mentions = @()
        foreach ($document in $licenseDocuments) {
            $text = Get-Content -LiteralPath $document.FullName -Raw -ErrorAction SilentlyContinue
            if ($text -and $text -match [regex]::Escape($item.Name)) { $mentions += $document.FullName }
        }
        $report.LicenseDocumentMentions += [pscustomobject]@{
            Name = $item.Name
            MentionedInInstalledLicenseDocuments = ($mentions.Count -gt 0)
            Documents = $mentions
        }
    }

    $summary = @"
# Windows SDK 10.0.26100.1742 UCRT audit

- Installer file version: $($report.SdkInstaller.FileVersion)
- Installer product version: $($report.SdkInstaller.ProductVersion)
- Authenticode: $($report.SdkInstaller.SignatureStatus) — $($report.SdkInstaller.SignerSubject)
- SDK installer exit code: $($report.SetupExitCode)
- UCRT x64 Redist files found: $($report.RedistFilesFound)
- Expected bundled files: $(@($expected).Count)
- Exact SHA-256 matches: $($report.ExactHashMatches)
- Missing files: $(@($report.MissingFromSdkRedist).Count)
- Hash mismatches: $(@($report.HashMismatches).Count)
- Installed REDIST.TXT files: $(@($report.RedistTxtFiles).Count)
- SDK license files: $(@($report.LicenseFiles).Count)

The full JSON report contains each filename, SHA-256 comparison, SDK file version, license/REDIST document hashes, and per-file text-mention results.
"@
    Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit.md") -Value $summary -Encoding utf8
}
catch {
    $report.Errors += $_.Exception.Message
    Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit-error.txt") -Value $_.Exception.ToString() -Encoding utf8
    throw
}
finally {
    $report | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit.json") -Encoding utf8
}
