<#
.SYNOPSIS
  Builds KARE-ULM-Staff-Portal.exe from StaffPortalLauncher.cs using
  the Windows in-box C# compiler (csc.exe, part of .NET Framework -
  present on every Windows 10/11 PC). No Python/Node needed on staff
  PCs. staff-portal.bat is the same launcher as a plain batch file
  for manual/IExpress use.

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

if ($ServerHost -and $ServerHost -notmatch '^[A-Za-z0-9.-]+$') {
    throw "-ServerHost must be a bare host name or IP (letters, digits, dot, hyphen)."
}

$cscCandidates = @(
    (Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'),
    (Join-Path $env:SystemRoot 'Microsoft.NET\Framework\v4.0.30319\csc.exe')
)
$csc = $cscCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $csc) {
    throw "csc.exe not found (expected the in-box .NET Framework compiler). Alternatively use staff-portal.bat directly, or package it with IExpress (see README.md)."
}

$WorkDir = Join-Path $OutputDir '.staff-build'
if (-not (Test-Path $WorkDir)) { New-Item -ItemType Directory -Path $WorkDir -Force | Out-Null }

$SourcePath = Join-Path $WorkDir 'StaffPortalLauncher.cs'
$source = Get-Content (Join-Path $ScriptDir 'StaffPortalLauncher.cs') -Raw
$source = $source.Replace('__DEFAULT_SERVER_HOST__', $ServerHost)
Set-Content -Path $SourcePath -Value $source -Encoding UTF8

$ExePath = Join-Path $OutputDir 'KARE-ULM-Staff-Portal.exe'
$PrevEAP = $ErrorActionPreference
$ErrorActionPreference = 'Continue'
& $csc /nologo /out:$ExePath $SourcePath
$CscExit = $LASTEXITCODE
$ErrorActionPreference = $PrevEAP
if ($CscExit -ne 0) { throw "csc.exe failed with exit code $CscExit" }
if (-not (Test-Path $ExePath)) { throw "Launcher exe was not produced at $ExePath" }

if ($ServerHost) {
    Write-Host "Pre-configured staff portal for faculty PC: $ServerHost"
}
Write-Host "Built standalone staff portal: $ExePath ($((Get-Item $ExePath).Length) bytes)"
