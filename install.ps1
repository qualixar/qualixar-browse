# Qualixar Browse (qbrowse) installer for Windows (PowerShell 5.1+ / 7+).
# No administrator rights required. Installs inside your user profile.
#
#   irm https://raw.githubusercontent.com/qualixar/qualixar-browse/main/install.ps1 | iex
#
$ErrorActionPreference = "Stop"

$QbrowseRef = if ($env:QBROWSE_REF) { $env:QBROWSE_REF } else { "v0.1.0" }
$QbrowseRepo = if ($env:QBROWSE_REPO) { $env:QBROWSE_REPO } else { "https://github.com/qualixar/qualixar-browse.git" }
$UvVersion = if ($env:UV_VERSION) { $env:UV_VERSION } else { "0.13.12" }
$ConnectTarget = if ($env:QBROWSE_CONNECT_TARGET) { $env:QBROWSE_CONNECT_TARGET } else { "detected" }

if ($QbrowseRef -notmatch '^[0-9A-Za-z._/-]+$' -or $UvVersion -notmatch '^[0-9A-Za-z._-]+$') {
    throw "QBROWSE_REF or UV_VERSION contains invalid characters."
}

$LocalBin = Join-Path $env:USERPROFILE ".local\bin"
$CargoBin = Join-Path $env:USERPROFILE ".cargo\bin"
$env:PATH = "$LocalBin;$CargoBin;$env:PATH"

Write-Host "Qualixar Browse installer ($QbrowseRef)"
Write-Host "Installs inside your user folder at `$0. No administrator password required."
Write-Host ""

Write-Host "Step 1 of 4: checking uv..."
$UvCmd = Get-Command uv -ErrorAction SilentlyContinue
if (-not $UvCmd) {
    Write-Host "  Installing uv $UvVersion from astral.sh..."
    Invoke-RestMethod "https://astral.sh/uv/$UvVersion/install.ps1" | Invoke-Expression
    $env:PATH = "$LocalBin;$CargoBin;$env:PATH"
    $UvCmd = Get-Command uv -ErrorAction Stop
} else {
    Write-Host "  uv is already installed."
}

Write-Host ""
Write-Host "Step 2 of 4: installing qualixar-browse ($QbrowseRef)..."
$InstallSpec = "git+$QbrowseRepo@$QbrowseRef"
& $UvCmd.Source tool install --python 3.12 --force $InstallSpec

$QbrowseCmd = Get-Command qbrowse -ErrorAction SilentlyContinue
if (-not $QbrowseCmd) {
    $Candidate = Join-Path $LocalBin "qbrowse.exe"
    if (Test-Path $Candidate) {
        $QbrowseBin = $Candidate
    } else {
        throw "qbrowse was installed but not found on PATH. Open a new PowerShell window and run 'qbrowse doctor'."
    }
} else {
    $QbrowseBin = $QbrowseCmd.Source
}

Write-Host ""
Write-Host "Step 3 of 4: setting up verified runtimes..."
& $QbrowseBin setup

Write-Host ""
Write-Host "Step 4 of 4: connecting AI agents ($ConnectTarget)..."
& $QbrowseBin connect $ConnectTarget

Write-Host ""
Write-Host "Qualixar Browse is installed!"
Write-Host "  Run health check:  qbrowse doctor"
Write-Host "  Fast public fetch: qbrowse fetch https://example.com --raw"
Write-Host "  One-time login:    qbrowse profile setup qualixar-work"
Write-Host "  Connect all tools: qbrowse connect all"
