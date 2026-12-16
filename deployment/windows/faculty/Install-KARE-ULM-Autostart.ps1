<#
.SYNOPSIS
  Makes KARE ULM Faculty Server start automatically whenever this faculty
  PC is switched on / the user logs in, with automatic restart on failure.
  No npm/pip commands are needed afterwards: the installed .exe is enough.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\Install-KARE-ULM-Autostart.ps1
  powershell -ExecutionPolicy Bypass -File .\Install-KARE-ULM-Autostart.ps1 -ExePath "C:\KARE ULM\Faculty Server\KARE ULM Faculty Server.exe"
#>
param(
    [string]$ExePath = "",
    [int]$Port = 8000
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

$TaskName = "KARE ULM Faculty Server"
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Trigger2 = New-ScheduledTaskTrigger -AtStartup
$Settings = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
try {
    # At startup (before logon): run the server headless in the background.
    $StartupAction = New-ScheduledTaskAction -Execute $ExePath -Argument "--no-browser"
    Register-ScheduledTask -TaskName "$TaskName (Startup)" -Action $StartupAction -Trigger $Trigger2 -Settings $Settings -Description "KARE ULM local faculty server - background service at PC startup (LAN only)" -Force | Out-Null
    # At logon: start the server (or just open the dashboard if it is already
    # running) so the faculty screen appears automatically when they sign in.
    $LogonAction = New-ScheduledTaskAction -Execute $ExePath
    Register-ScheduledTask -TaskName "$TaskName (Logon)" -Action $LogonAction -Trigger $Trigger -Settings $Settings -Description "KARE ULM faculty dashboard - opens automatically at sign-in" -Force | Out-Null
    # Remove the legacy single task if an older install created it.
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
    }
    Write-Host "Scheduled tasks registered: '$TaskName (Startup)' (background server) and '$TaskName (Logon)' (opens dashboard), both auto-restart."
} catch {
    Write-Warning "Scheduled task registration failed ($($_.Exception.Message)). Falling back to the Startup folder shortcut."
    $Startup = [Environment]::GetFolderPath("Startup")
    $Shell = New-Object -ComObject WScript.Shell
    $Shortcut = $Shell.CreateShortcut((Join-Path $Startup "KARE ULM Faculty Server.lnk"))
    $Shortcut.TargetPath = $ExePath
    $Shortcut.WorkingDirectory = Split-Path $ExePath
    $Shortcut.Save()
    Write-Host "Startup shortcut created in $Startup (starts server and opens the dashboard at sign-in)"
}

# Desktop + Start Menu shortcuts to the local PWA dashboard.
$DashboardUrl = "http://127.0.0.1:$Port/"
$Shell = New-Object -ComObject WScript.Shell
foreach ($folder in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"))) {
    $Shortcut = $Shell.CreateShortcut((Join-Path $folder "KARE ULM Dashboard.lnk"))
    $Shortcut.TargetPath = $ExePath
    $Shortcut.WorkingDirectory = Split-Path $ExePath
    $Shortcut.Description = "KARE ULM Faculty Dashboard (local PWA, $DashboardUrl)"
    $Shortcut.Save()
}

$UrlFile = Join-Path ([Environment]::GetFolderPath("Desktop")) "KARE ULM Dashboard.url"
@"
[InternetShortcut]
URL=$DashboardUrl
"@ | Set-Content -Path $UrlFile -Encoding ASCII

Write-Host "Done. KARE ULM will start automatically when this PC turns on."
Write-Host "Open the dashboard (install it as a PWA app from the browser prompt): $DashboardUrl"
Write-Host "Student PCs connect automatically to this faculty PC on the LAN."
