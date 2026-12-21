#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$VirtualEnvironmentPath = ".venv-demo",
    [string]$OutputPath = "demo-output"
)

$ErrorActionPreference = "Stop"
Set-StrictMode -Version Latest

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $repositoryRoot

$venvPath = Join-Path $repositoryRoot $VirtualEnvironmentPath
$venvPython = Join-Path $venvPath "Scripts/python.exe"
$fluxusExecutable = Join-Path $venvPath "Scripts/fluxus-lima.exe"

function New-DemoEnvironment {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        Write-Host "Trying Python 3.11 through the Windows py launcher..."
        & py -3.11 -m venv $venvPath
        if ($LASTEXITCODE -eq 0) {
            return
        }
        Write-Warning "Python 3.11 was not available through py; checking the default Python."
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $pythonCommand) {
        throw "Python 3.11 or newer is required. Install Python and enable the Windows py launcher or add python.exe to PATH."
    }

    & python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
    if ($LASTEXITCODE -ne 0) {
        throw "Python 3.11 or newer is required."
    }

    & python -m venv $venvPath
    if ($LASTEXITCODE -ne 0) {
        throw "Could not create the local virtual environment."
    }
}

function Invoke-FluxusDemo {
    param(
        [Parameter(Mandatory = $true)]
        [string[]]$CliArguments
    )

    & $fluxusExecutable @CliArguments
    $exitCode = $LASTEXITCODE

    # Exit code 1 is expected for the deliberately broken demo catalog/template.
    # Exit code 2 means invalid input or an execution error and stops the demo.
    if (@(0, 1) -notcontains $exitCode) {
        throw "Fluxus Lima command failed with exit code $exitCode : $($CliArguments -join ' ')"
    }

    if ($exitCode -eq 1) {
        # A finding is the expected result for negative demo inputs; do not leak
        # the CLI's non-zero status into the PowerShell script's final exit code.
        $global:LASTEXITCODE = 0
        Write-Host "Expected validation findings were reported (exit code 1)." -ForegroundColor Yellow
    }
}

if (-not (Test-Path $venvPython)) {
    New-DemoEnvironment
}

if (-not (Test-Path $venvPython)) {
    throw "The local Python executable was not created: $venvPython"
}

Write-Host "Installing Fluxus Lima into the isolated local environment..."
& $venvPython -m pip install -e .
if ($LASTEXITCODE -ne 0) {
    throw "Fluxus Lima installation failed. Check Python and network access to the package index."
}

if (-not (Test-Path $fluxusExecutable)) {
    throw "The fluxus-lima command was not installed at: $fluxusExecutable"
}

& $fluxusExecutable --version
if ($LASTEXITCODE -ne 0) {
    throw "Fluxus Lima version check failed."
}

$reportsDirectory = Join-Path $repositoryRoot $OutputPath
$generatedDirectory = Join-Path $reportsDirectory "generated"
New-Item -ItemType Directory -Force -Path $reportsDirectory | Out-Null
New-Item -ItemType Directory -Force -Path $generatedDirectory | Out-Null

Write-Host ""
Write-Host "[1/4] Auditing a catalog with known data-quality issues..."
Invoke-FluxusDemo -CliArguments @(
    "examples/sample_catalog.csv",
    "--format", "html",
    "--output", (Join-Path $reportsDirectory "01-catalog-audit.html"),
    "--brand-name", "Fluxus Lima Demo"
)

Write-Host ""
Write-Host "[2/4] Comparing two catalog snapshots..."
Invoke-FluxusDemo -CliArguments @(
    "examples/catalog_before.csv",
    "--compare", "examples/catalog_after.csv",
    "--format", "html",
    "--output", (Join-Path $reportsDirectory "02-catalog-comparison.html"),
    "--brand-name", "Fluxus Lima Demo"
)

Write-Host ""
Write-Host "[3/4] Generating synthetic Excel template workbooks..."
$generator = Join-Path $repositoryRoot "examples/create_template_preflight_demo.py"
& $venvPython $generator --output-dir $generatedDirectory
if ($LASTEXITCODE -ne 0) {
    throw "Could not generate the synthetic XLSX demo workbooks."
}

Write-Host ""
Write-Host "[4/4] Checking a matching and a deliberately modified XLSX template..."
$originalTemplate = Join-Path $generatedDirectory "template_original.xlsx"
$filledTemplate = Join-Path $generatedDirectory "template_filled.xlsx"
$brokenTemplate = Join-Path $generatedDirectory "template_broken.xlsx"

foreach ($requiredFile in @($originalTemplate, $filledTemplate, $brokenTemplate)) {
    if (-not (Test-Path $requiredFile)) {
        throw "Expected demo workbook was not generated: $requiredFile"
    }
}

Invoke-FluxusDemo -CliArguments @(
    $filledTemplate,
    "--template", $originalTemplate,
    "--format", "html",
    "--output", (Join-Path $reportsDirectory "03-template-match.html"),
    "--brand-name", "Fluxus Lima Demo"
)

Invoke-FluxusDemo -CliArguments @(
    $brokenTemplate,
    "--template", $originalTemplate,
    "--format", "html",
    "--output", (Join-Path $reportsDirectory "04-template-mismatch.html"),
    "--brand-name", "Fluxus Lima Demo"
)

$expectedReports = @(
    "01-catalog-audit.html",
    "02-catalog-comparison.html",
    "03-template-match.html",
    "04-template-mismatch.html"
)

foreach ($reportName in $expectedReports) {
    $reportPath = Join-Path $reportsDirectory $reportName
    if (-not (Test-Path $reportPath)) {
        throw "Expected HTML report was not created: $reportPath"
    }
    if ((Get-Item $reportPath).Length -le 0) {
        throw "HTML report is empty: $reportPath"
    }
}

Write-Host ""
Write-Host "Demo complete. Open these reports in a browser:" -ForegroundColor Green
foreach ($reportName in $expectedReports) {
    Write-Host (" - " + (Join-Path $reportsDirectory $reportName))
}
Write-Host ""
Write-Host "All input data is synthetic. Source examples are not modified."
