<#
.SYNOPSIS
  One-time setup of the ONLY administrator account for this lab
  (default name: Srinath V V). Run once after installing the faculty
  server, then sign in with that account. Only this administrator can
  add faculty/students and change settings.

  The password is prompted securely and is never saved in any file
  you can share. Choose a NEW password here - never reuse a password
  that was shared in chat/email/documents.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\Setup-Admin.ps1
#>
param(
    [string]$ExePath = "",
    [string]$Username = "srinath",
    [string]$FullName = "Srinath V V"
)
$ErrorActionPreference = "Stop"

if (-not $ExePath) {
    $candidates = @(
        (Join-Path $PSScriptRoot "..\..\output\KARE ULM Faculty Server.exe"),
        (Join-Path $env:LOCALAPPDATA "Programs\KARE ULM Faculty Server\KARE ULM Faculty Server.exe"),
        "C:\Program Files\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe",
        "C:\Program Files (x86)\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe"
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) { $ExePath = (Resolve-Path $candidate).Path; break }
    }
}
if (-not $ExePath -or -not (Test-Path $ExePath)) {
    throw "KARE ULM Faculty Server.exe not found. Install the faculty server first, or pass -ExePath."
}

$secure = Read-Host "Enter the administrator password (min 8 characters)" -AsSecureString
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($secure))
try {
    if ($plain.Length -lt 8) { throw "Password must be at least 8 characters." }
    $env:KARE_ULM_ADMIN_USERNAME = $Username
    $env:KARE_ULM_ADMIN_FULL_NAME = $FullName
    $env:KARE_ULM_ADMIN_PASSWORD = $plain
    & $ExePath --bootstrap-admin
    if ($LASTEXITCODE -ne 0) { throw "Administrator setup failed (exit code $LASTEXITCODE)." }
} finally {
    Remove-Item Env:KARE_ULM_ADMIN_PASSWORD -ErrorAction SilentlyContinue
}

Write-Host ""
Write-Host "Administrator ready: $FullName (username: $Username)"
Write-Host "Sign in to the dashboard with this account. Only this administrator can add faculty and students."
Write-Host "Stop the auto-start server first if setup says it is already running with old data, then start it again."
