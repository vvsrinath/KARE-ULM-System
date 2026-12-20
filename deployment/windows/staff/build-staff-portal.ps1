<#
.SYNOPSIS
  Builds KARE-ULM-Staff-Portal.exe from staff_portal_launcher.py with
  PyInstaller (the same proven flow as the faculty/student exes).
  The launcher remembers the Main Faculty Server address, checks it
  is reachable, and opens the portal in Edge/Chrome --app= mode.
  staff-portal.bat remains as a manual alternative.

.EXAMPLE
  # Prompted first-run version (staff type the faculty PC on first launch)
  .\build-staff-portal.ps1

.EXAMPLE
  # Pre-configured version for a lab whose faculty PC name is fixed
  .\build-staff-portal.ps1 -ServerHost CSE-LAB1-PC
#>
param(
    [string]$ServerHost = "",
    [string]$OutputDir = ""
)
$ErrorActionPreference = 'Stop'

$ScriptDir = $PSScriptRoot
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir '..\..\..')).Path
if (-not $OutputDir) {
    $OutputDir = Join-Path $RepoRoot 'deployment\windows\output'
}
if (-not (Test-Path $OutputDir)) { New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null }

if ($ServerHost -and $ServerHost -notmatch '^[A-Za-z0-9.-]+$') {
    throw "-ServerHost must be a bare host name or IP (letters, digits, dot, hyphen)."
}

$VenvDir = Join-Path $ScriptDir '.venv'
$Python = Join-Path $VenvDir 'Scripts\python.exe'
if (-not (Test-Path $Python)) {
    Write-Host 'Creating virtual environment...'
    python -m venv $VenvDir
}

$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "pip upgrade failed with exit code $LASTEXITCODE" }
& $Python -m pip install pyinstaller Pillow
if ($LASTEXITCODE -ne 0) { throw "pip install pyinstaller/Pillow failed with exit code $LASTEXITCODE" }
$ErrorActionPreference = $PrevEAP

$WorkDir = Join-Path $OutputDir '.staff-build'
if (-not (Test-Path $WorkDir)) { New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null }

# Prepare the launcher source (bake in the default host for pre-configured builds).
$SourcePath = Join-Path $WorkDir 'staff_portal_launcher.py'
$source = Get-Content (Join-Path $ScriptDir 'staff_portal_launcher.py') -Raw
$source = $source.Replace('__DEFAULT_SERVER_HOST__', $ServerHost)
Set-Content -Path $SourcePath -Value $source -Encoding UTF8

# Generate a Windows .ico from the KARE logo (PyInstaller needs .ico).
$LogoPath = Join-Path $RepoRoot 'faculty-dashboard\public\kare-logo.png'
$IconPath = Join-Path $WorkDir 'kare-logo.ico'
$IconScriptPath = Join-Path $WorkDir 'make_icon.py'
@'
import sys
from PIL import Image
im = Image.open(sys.argv[1]).convert("RGBA")
size = max(im.size)
canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
canvas.paste(im, ((size - im.width) // 2, (size - im.height) // 2))
canvas.save(sys.argv[2], format="ICO", sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
'@ | Set-Content -Path $IconScriptPath -Encoding UTF8
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $Python $IconScriptPath $LogoPath $IconPath 2> "$WorkDir\icon-error.txt"
$IconExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP
if ($IconExit -ne 0) {
    $errText = ""
    if (Test-Path "$WorkDir\icon-error.txt") { $errText = (Get-Content "$WorkDir\icon-error.txt" -Raw) }
    throw "Staff icon generation failed (logo=$LogoPath, icon=$IconPath): $errText"
}

$ExePath = Join-Path $OutputDir 'KARE-ULM-Staff-Portal.exe'
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $Python -m PyInstaller `
    --noconfirm `
    --clean `
    --onefile `
    --noconsole `
    --name 'KARE-ULM-Staff-Portal' `
    --icon "$IconPath" `
    --distpath "$OutputDir" `
    --workpath "$WorkDir\pyinstaller-work" `
    --specpath "$WorkDir" `
    "$SourcePath"
$PyInstallerExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP
if ($PyInstallerExit -ne 0) { throw "PyInstaller failed with exit code $PyInstallerExit" }
if (-not (Test-Path $ExePath)) { throw "Launcher exe was not produced at $ExePath" }

if ($ServerHost) {
    Write-Host "Pre-configured staff portal for faculty PC: $ServerHost"
}
Write-Host "Built standalone staff portal: $ExePath ($((Get-Item $ExePath).Length) bytes)"
