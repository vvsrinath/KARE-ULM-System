<#
.SYNOPSIS
  Packages staff-portal.bat into a single KARE-ULM-Staff-Portal.exe
  using Windows IExpress (built into Windows - no Python/Node needed
  on staff PCs).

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
$RepoRoot = (Resolve-Path (Join-Path $ScriptDir '..\..')).Path
if (-not $OutputDir) {
    $OutputDir = Join-Path $RepoRoot 'deployment\windows\output'
}
if (-not (Test-Path $OutputDir)) { New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null }

$WorkDir = Join-Path $OutputDir '.staff-build'
if (-not (Test-Path $WorkDir)) { New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null }

# Prepare the bat to package (bake in the default host for pre-configured builds).
$BatSource = Join-Path $ScriptDir 'staff-portal.bat'
$BatToPackage = Join-Path $WorkDir 'staff-portal.bat'
if ($ServerHost) {
    (Get-Content $BatSource) -replace 'set "DEFAULT_SERVER_HOST="', "set `"DEFAULT_SERVER_HOST=$ServerHost`"" |
        Set-Content -Path $BatToPackage -Encoding ASCII
    Write-Host "Pre-configured staff portal for faculty PC: $ServerHost"
} else {
    Copy-Item $BatSource $BatToPackage -Force
}

$ExePath = Join-Path $OutputDir 'KARE-ULM-Staff-Portal.exe'
$SedPath = Join-Path $WorkDir 'staff-portal.sed'
$sed = @"
[Version]
Class=IExpress
SEDVersion=3
[Options]
PackagePurpose=InstallApp
ShowInstallProgramWindow=0
HideExtractAnimation=1
UseLongFileName=1
InsideCompressed=0
CAB_Folders=1
PackageFileName=$ExePath
[Strings]
InstallProgram="cmd /c staff-portal.bat"
AppTitle="KARE ULM Staff Portal"
[SourcePaths]
Source1=$WorkDir\
[SourceFiles]
File0=Source1
[File0]
Source=staff-portal.bat
Target=staff-portal.bat
[Attributes]
"@
Set-Content -Path $SedPath -Value $sed -Encoding ASCII

$iexpress = Join-Path $env:SystemRoot 'System32\iexpress.exe'
if (-not (Test-Path $iexpress)) {
    throw "iexpress.exe not found at $iexpress. This build script must run on Windows."
}

# IExpress takes the output exe path as its argument together with /N /Q and the .sed file.
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $iexpress /Q /N $SedPath $ExePath
$IExpressExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP

if (-not (Test-Path $ExePath)) {
    throw "IExpress did not produce $ExePath (exit code $IExpressExit). See the output above."
}
Write-Host "Built standalone staff portal: $ExePath ($((Get-Item $ExePath).Length) bytes)"
