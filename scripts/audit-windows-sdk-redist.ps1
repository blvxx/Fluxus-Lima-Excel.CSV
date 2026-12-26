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
    SchemaVersion = 2
    GeneratedAtUtc = (Get-Date).ToUniversalTime().ToString("o")
    SdkInstallerUrl = "https://go.microsoft.com/fwlink/?linkid=2286561"
    SdkInstaller = $null
    LayoutExitCode = $null
    LayoutPath = $null
    LayoutFileCount = 0
    LayoutTotalBytes = 0
    MsiPackages = @()
    CabinetFiles = @()
    CabinetMatches = @()
    AdministrativeExtractions = @()
    RedistTxtFiles = @()
    LicenseFiles = @()
    ExpectedBundleFiles = @()
    SdkPayloadCandidates = @()
    RedistFilesFound = 0
    ExactHashMatches = 0
    HashMismatches = @()
    MissingFromSdkPayload = @()
    LicenseDocumentMentions = @()
    Errors = @()
}

New-Item -ItemType Directory -Force -Path $ReportDirectory | Out-Null
$workRoot = Join-Path $env:RUNNER_TEMP "fluxus-sdk-1742-audit"
New-Item -ItemType Directory -Force -Path $workRoot | Out-Null
$installerPath = Join-Path $workRoot "winsdksetup.exe"
$setupLog = Join-Path $workRoot "winsdksetup.log"
$layoutPath = Join-Path $workRoot "layout1742"
$extractRoot = Join-Path $workRoot "extracted-payload"

try {
    # actions/download-artifact expands the outer Actions container. The product ZIP
    # remains inside BundleRoot. Accept a raw outer ZIP as a fallback.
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
    $expected = @($expected | Sort-Object Name)
    $report.ExpectedBundleFiles = $expected

    # Download the version-specific Microsoft bootstrapper identified by the
    # official SDK archive and Adoptium's reproducible DevKit instructions.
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
    if ($report.SdkInstaller.ProductVersion -ne "10.1.26100.1742") {
        throw "The downloaded bootstrapper product version is not 10.1.26100.1742."
    }

    # Download an offline layout instead of installing. The hosted runner includes
    # Visual Studio and a newer SDK, which would otherwise mask the exact payload.
    if (Test-Path -LiteralPath $layoutPath) {
        Remove-Item -LiteralPath $layoutPath -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $layoutPath | Out-Null
    $arguments = @("/layout", $layoutPath, "/features", "+", "/quiet", "/norestart", "/ceip", "off", "/log", $setupLog)
    $process = Start-Process -FilePath $installerPath -ArgumentList $arguments -PassThru -Wait
    $report.LayoutExitCode = $process.ExitCode
    if (Test-Path -LiteralPath $setupLog -PathType Leaf) {
        Copy-Item -LiteralPath $setupLog -Destination (Join-Path $ReportDirectory "winsdksetup.log") -Force
    }
    if ($process.ExitCode -notin @(0, 3010)) {
        throw "Windows SDK layout download returned exit code $($process.ExitCode). See winsdksetup.log in the report artifact."
    }
    if (-not (Test-Path -LiteralPath $layoutPath -PathType Container)) {
        throw "Windows SDK layout directory was not created."
    }

    $layoutFiles = @(Get-ChildItem -LiteralPath $layoutPath -File -Recurse)
    $report.LayoutFileCount = $layoutFiles.Count
    $report.LayoutTotalBytes = [long](($layoutFiles | Measure-Object -Property Length -Sum).Sum)
    $report.LayoutPath = $layoutPath

    $report.MsiPackages = @($layoutFiles | Where-Object { $_.Extension -ieq ".msi" } | ForEach-Object {
        [pscustomobject]@{
            Name = $_.Name
            RelativePath = $_.FullName.Substring($layoutPath.Length).TrimStart("\")
            SizeBytes = $_.Length
            SHA256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    })
    $cabFiles = @($layoutFiles | Where-Object { $_.Extension -ieq ".cab" })
    $report.CabinetFiles = @($cabFiles | ForEach-Object {
        [pscustomobject]@{
            Name = $_.Name
            RelativePath = $_.FullName.Substring($layoutPath.Length).TrimStart("\")
            SizeBytes = $_.Length
        }
    })

    New-Item -ItemType Directory -Force -Path $extractRoot | Out-Null
    $expandExe = Join-Path $env:SystemRoot "System32\expand.exe"
    $expectedNames = @($expected | ForEach-Object { $_.Name })
    foreach ($cab in $cabFiles) {
        $listing = & $expandExe -D $cab.FullName 2>$null
        if ($LASTEXITCODE -ne 0) { continue }

        $listingText = $listing -join [Environment]::NewLine
        $cabMatches = @()
        foreach ($item in $expected) {
            if ($listingText -match [regex]::Escape($item.Name)) {
                $cabMatches += $item.Name
            }
        }
        if ($cabMatches.Count -eq 0) { continue }

        $destination = Join-Path $extractRoot ([IO.Path]::GetFileNameWithoutExtension($cab.Name))
        New-Item -ItemType Directory -Force -Path $destination | Out-Null
        foreach ($name in ($cabMatches | Sort-Object -Unique)) {
            & $expandExe $cab.FullName "-F:$name" $destination 2>&1 | Out-Null
        }
        $report.CabinetMatches += [pscustomobject]@{
            Name = $cab.Name
            RelativePath = $cab.FullName.Substring($layoutPath.Length).TrimStart("\")
            MatchingExpectedFiles = @($cabMatches | Sort-Object -Unique)
        }
    }

    # Some SDK payloads are MSI packages with embedded or externally referenced
    # cabinet streams. Extract only the CRT-related MSI packages administratively:
    # this creates a file tree and does not install features or alter the runner SDK.
    $crtMsiNames = @(
        "Universal CRT Redistributable-x86_en-us.msi",
        "Universal CRT Headers Libraries and Sources-x86_en-us.msi",
        "Windows SDK Redistributables-x86_en-us.msi"
    )
    $adminExtractRoot = Join-Path $extractRoot "MSI-Administrative"
    New-Item -ItemType Directory -Force -Path $adminExtractRoot | Out-Null
    foreach ($msiName in $crtMsiNames) {
        $msi = Get-ChildItem -LiteralPath $layoutPath -Filter $msiName -File -Recurse | Select-Object -First 1
        if (-not $msi) {
            $report.AdministrativeExtractions += [pscustomobject]@{
                MsiName = $msiName
                Status = "not-found"
                ExitCode = $null
                OutputDirectory = $null
                LogFile = $null
            }
            continue
        }

        $msiOutput = Join-Path $adminExtractRoot ([IO.Path]::GetFileNameWithoutExtension($msiName))
        $msiLog = Join-Path $workRoot (([IO.Path]::GetFileNameWithoutExtension($msiName)) + ".log")
        New-Item -ItemType Directory -Force -Path $msiOutput | Out-Null
        $msiArgs = @("/a", ('"' + $msi.FullName + '"'), "/qn", ('TARGETDIR="' + $msiOutput + '"'), "/l*v", ('"' + $msiLog + '"'))
        $msiProcess = Start-Process -FilePath "msiexec.exe" -ArgumentList $msiArgs -PassThru -Wait
        if (Test-Path -LiteralPath $msiLog -PathType Leaf) {
            Copy-Item -LiteralPath $msiLog -Destination (Join-Path $ReportDirectory (([IO.Path]::GetFileNameWithoutExtension($msiName)) + ".log")) -Force
        }
        $extractedFiles = @(Get-ChildItem -LiteralPath $msiOutput -File -Recurse -ErrorAction SilentlyContinue)
        $report.AdministrativeExtractions += [pscustomobject]@{
            MsiName = $msiName
            MsiSHA256 = (Get-FileHash -LiteralPath $msi.FullName -Algorithm SHA256).Hash
            Status = if ($msiProcess.ExitCode -in @(0, 3010)) { "success" } else { "failed" }
            ExitCode = $msiProcess.ExitCode
            OutputDirectory = $msiOutput
            ExtractedFileCount = $extractedFiles.Count
            TotalBytes = [long](($extractedFiles | Measure-Object -Property Length -Sum).Sum)
            LogFile = Join-Path $ReportDirectory (([IO.Path]::GetFileNameWithoutExtension($msiName)) + ".log")
        }
    }

    $redistTxt = @(
        Get-ChildItem -LiteralPath $layoutPath -Filter "Redist.txt" -File -Recurse -ErrorAction SilentlyContinue
        Get-ChildItem -LiteralPath $extractRoot -Filter "Redist.txt" -File -Recurse -ErrorAction SilentlyContinue
    ) | Sort-Object FullName -Unique
    $redistArchiveRoot = Join-Path $ReportDirectory "SDK-RedistMetadata"
    New-Item -ItemType Directory -Force -Path $redistArchiveRoot | Out-Null
    $report.RedistTxtFiles = @($redistTxt | ForEach-Object {
        $destination = Join-Path $redistArchiveRoot $_.Name
        Copy-Item -LiteralPath $_.FullName -Destination $destination -Force
        [pscustomobject]@{
            RelativePath = $_.FullName.Substring($layoutPath.Length).TrimStart("\")
            ReportCopy = $destination
            SizeBytes = $_.Length
            SHA256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    })

    $licenseFiles = @(
        Get-ChildItem -LiteralPath $layoutPath -File -Recurse
        Get-ChildItem -LiteralPath $extractRoot -File -Recurse
    ) | Where-Object {
        $_.Extension -in @(".rtf", ".txt", ".html", ".htm", ".md") -and
        ($_.Name -match "license|licence|notice|redist")
    } | Sort-Object FullName -Unique
    $licenseArchiveRoot = Join-Path $ReportDirectory "SDK-LicenseFiles"
    New-Item -ItemType Directory -Force -Path $licenseArchiveRoot | Out-Null
    $report.LicenseFiles = @($licenseFiles | ForEach-Object {
        $relative = $_.FullName.Substring($layoutPath.Length).TrimStart("\")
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

    $payloadRoots = @($layoutPath, $extractRoot)
    $comparisonRoot = Join-Path $ReportDirectory "SDK-PayloadCandidates"
    New-Item -ItemType Directory -Force -Path $comparisonRoot | Out-Null
    $licenseDocuments = @($redistTxt) + @($licenseFiles)

    foreach ($item in $expected) {
        $candidates = @()
        foreach ($root in $payloadRoots) {
            $candidates += @(Get-ChildItem -LiteralPath $root -Filter $item.Name -File -Recurse -ErrorAction SilentlyContinue)
        }
        $candidateResults = @()
        foreach ($candidate in $candidates) {
            $actualHash = (Get-FileHash -LiteralPath $candidate.FullName -Algorithm SHA256).Hash
            $fileInfo = (Get-Item -LiteralPath $candidate.FullName).VersionInfo
            $actualVersion = $fileInfo.ProductVersion
            $exact = $actualHash -eq $item.SHA256
            if ($exact) {
                $candidateDestination = Join-Path $comparisonRoot $item.Name
                Copy-Item -LiteralPath $candidate.FullName -Destination $candidateDestination -Force
            }
            $candidateResults += [pscustomobject]@{
                Path = $candidate.FullName
                RelativePath = if ($candidate.FullName.StartsWith($layoutPath, [StringComparison]::OrdinalIgnoreCase)) {
                    $candidate.FullName.Substring($layoutPath.Length).TrimStart("\")
                } elseif ($candidate.FullName.StartsWith($extractRoot, [StringComparison]::OrdinalIgnoreCase)) {
                    "EXTRACTED\" + $candidate.FullName.Substring($extractRoot.Length).TrimStart("\")
                } else { $candidate.FullName }
                ProductVersion = $actualVersion
                SHA256 = $actualHash
                MatchesBundledCopy = $exact
            }
        }

        $hasExact = [bool](@($candidateResults | Where-Object { $_.MatchesBundledCopy }).Count -gt 0)
        if ($hasExact) {
            $report.ExactHashMatches++
        } elseif ($candidateResults.Count -gt 0) {
            $report.HashMismatches += [pscustomobject]@{
                Name = $item.Name
                ExpectedSHA256 = $item.SHA256
                Candidates = $candidateResults
            }
        } else {
            $report.MissingFromSdkPayload += $item.Name
        }

        $mentions = @()
        foreach ($document in $licenseDocuments) {
            $docText = Get-Content -LiteralPath $document.FullName -Raw -ErrorAction SilentlyContinue
            if ($docText -and $docText -match [regex]::Escape($item.Name)) {
                $mentions += $document.FullName
            }
        }
        $report.LicenseDocumentMentions += [pscustomobject]@{
            Name = $item.Name
            MentionedInInstalledLicenseDocuments = ($mentions.Count -gt 0)
            Documents = $mentions
        }

        if ($candidateResults.Count -gt 0) {
            $report.SdkPayloadCandidates += [pscustomobject]@{
                Name = $item.Name
                CandidateFiles = $candidateResults
            }
        }
    }

    $report.RedistFilesFound = @($report.SdkPayloadCandidates | Where-Object { $_.Name -match "\.dll$" }).Count
    $summary = @"
# Windows SDK 10.0.26100.1742 offline-layout audit

- Installer file version: $($report.SdkInstaller.FileVersion)
- Installer product version: $($report.SdkInstaller.ProductVersion)
- Authenticode: $($report.SdkInstaller.SignatureStatus) — $($report.SdkInstaller.SignerSubject)
- Layout exit code: $($report.LayoutExitCode)
- Layout files: $($report.LayoutFileCount)
- Layout size (bytes): $($report.LayoutTotalBytes)
- MSI packages: $(@($report.MsiPackages).Count)
- CAB files: $(@($report.CabinetFiles).Count)
- CABs containing expected DLLs: $(@($report.CabinetMatches).Count)
- Expected bundled files: $(@($expected).Count)
- Exact SHA-256 matches: $($report.ExactHashMatches)
- Files with candidates but no exact match: $(@($report.HashMismatches).Count)
- Files missing from the SDK layout payload: $(@($report.MissingFromSdkPayload).Count)
- REDIST.TXT files: $(@($report.RedistTxtFiles).Count)
- License/notice files: $(@($report.LicenseFiles).Count)

The full JSON report contains per-file hashes, versions, candidate paths and document-mention checks. Extracted exact-match payload candidates and SDK license/REDIST documents are retained beside the report.
"@
    Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit.md") -Value $summary -Encoding utf8
}
catch {
    $report.Errors += $_.Exception.Message
    if (Test-Path -LiteralPath $setupLog -PathType Leaf) {
        Copy-Item -LiteralPath $setupLog -Destination (Join-Path $ReportDirectory "winsdksetup.log") -Force
    }
    Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit-error.txt") -Value $_.Exception.ToString() -Encoding utf8
    throw
}
finally {
    $report | ConvertTo-Json -Depth 14 | Set-Content -LiteralPath (Join-Path $ReportDirectory "windows-sdk-ucrt-audit.json") -Encoding utf8
}
