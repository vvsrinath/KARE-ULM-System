# KARE ULM Student Kiosk - Windows enforcement (IT-approved)
# MUST be reviewed/tested by IT on target Windows edition (Pro/Enterprise/Education).
# This script configures policy-level restrictions; it does NOT claim browser-only security.

param(
  [string]$KioskUser = "KAREStudent",
  [string]$KioskAppPath = "C:\Program Files\KARE ULM System\KARE ULM Student Kiosk.exe"
)

Write-Host "== KARE ULM Kiosk Policy (review before running) =="

# 1) Disable Ctrl+Alt+Del options via policy (example registry keys; apply via Group Policy in production)
# New-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name "DisableTaskMgr" -Value 1 -PropertyType DWord -Force
# New-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name "DisableLockWorkstation" -Value 1 -PropertyType DWord -Force
# New-ItemProperty -Path "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System" -Name "DisableChangePassword" -Value 1 -PropertyType DWord -Force

# 2) Assigned Access / Shell Launcher (Windows Enterprise/Education) - configure manually or via MDM/provisioning package.
# Use the Tauri Student Kiosk exe as the kiosk app.

# 3) Auto-start kiosk agent (Task Scheduler)
$taskName = "KARE-ULM-StudentKiosk"
$action = New-ScheduledTaskAction -Execute $KioskAppPath
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $KioskUser
$principal = New-ScheduledTaskPrincipal -UserId $KioskUser -LogonType Interactive -RunLevel Highest
# Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Force

Write-Host "Template prepared. Uncomment only after IT review and testing on pilot PC."
Write-Host "Also configure Edge/Chrome policies to block DevTools/extensions if browser mode is used."
