<#
.SYNOPSIS
  Installer wrapper: configures the student kiosk safely and logs everything.

  Called by kare-ulm-student.iss when the administrator ticks the
  "Configure student kiosk" task. Default behaviour is the SAFE path:
  dedicated standard account (if the password SecureString is supplied
  via -StudentPassword; otherwise the account step is skipped with a
  warning), supervised Startup shortcut, and AppLocker policy
  GENERATION only. Shell replacement needs the explicit
  -ConfigureShellLauncher + -ConfirmGlobalShell switches and must be
  tested on a Windows VM first (see README.md in this folder).
#>
param(
    [Parameter(Mandatory = $true)][string]$ExePath,
    [string]$StudentUser = 'KAREStudent',
    [System.Security.SecureString]$StudentPassword,
    [string[]]$Allowlist = @(),
    [switch]$ConfigureShellLauncher,
    [switch]$ConfirmGlobalShell,
    [switch]$ApplyAppLocker
)
$ErrorActionPreference = 'Stop'

$logDir = Join-Path $env:LOCALAPPDATA 'KARE ULM'
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir -Force | Out-Null }
$logPath = Join-Path $logDir 'kiosk-install.log'
Start-Transcript -Path $logPath -Append | Out-Null
try {
    Import-Module (Join-Path $PSScriptRoot 'KARE-ULM-Kiosk.psm1') -Force
    $plan = Get-KAREULMKioskPlan -ExePath $ExePath -StudentUser $StudentUser -Allowlist $Allowlist
    $plan | Format-List | Out-String | Write-Host
    $installParams = @{
        ExePath = $ExePath
        StudentUser = $StudentUser
        Allowlist = $Allowlist
        ConfigureShellLauncher = $ConfigureShellLauncher
        ConfirmGlobalShell = $ConfirmGlobalShell
        ApplyAppLocker = $ApplyAppLocker
    }
    if ($StudentPassword) { $installParams['StudentPassword'] = $StudentPassword }
    Install-KAREULMKiosk @installParams | Format-List | Out-String | Write-Host
    Write-Host 'KARE ULM kiosk configuration completed. See README.md in the kiosk folder.'
} finally {
    Stop-Transcript | Out-Null
}
