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
$Action = New-ScheduledTaskAction -Execute $ExePath -Argument "--no-browser"
$Trigger = New-ScheduledTaskTrigger -AtLogOn
$Trigger2 = New-ScheduledTaskTrigger -AtStartup
$Settings = New-ScheduledTaskSettingsSet -RestartCount 5 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
try {
    Register-ScheduledTask -TaskName $TaskName -Action $Action -Trigger @($Trigger, $Trigger2) -Settings $Settings -Description "KARE ULM local faculty server (auto-start, LAN only)" -Force | Out-Null
    Write-Host "Scheduled task '$TaskName' registered (at logon + at startup, auto-restart)."
} catch {
    Write-Warning "Scheduled task registration failed ($($_.Exception.Message)). Falling back to the Startup folder shortcut."
    $Startup = [Environment]::GetFolderPath("Startup")
    $Shell = New-Object -ComObject WScript.Shell
    $Shortcut = $Shell.CreateShortcut((Join-Path $Startup "KARE ULM Faculty Server.lnk"))
    $Shortcut.TargetPath = $ExePath
    $Shortcut.Arguments = "--no-browser"
    $Shortcut.WorkingDirectory = Split-Path $ExePath
    $Shortcut.Save()
    Write-Host "Startup shortcut created in $Startup"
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
