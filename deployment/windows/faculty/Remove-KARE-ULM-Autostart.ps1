<# Removes the KARE ULM auto-start scheduled task and shortcuts. #>
param()
$ErrorActionPreference = "Continue"
$TaskName = "KARE ULM Faculty Server"
foreach ($name in @($TaskName, "$TaskName (Startup)", "$TaskName (Logon)")) {
    if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) {
        Unregister-ScheduledTask -TaskName $name -Confirm:$false
        Write-Host "Removed scheduled task '$name'."
    }
}
$Shell = New-Object -ComObject WScript.Shell
foreach ($folder in @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("Programs"), [Environment]::GetFolderPath("Startup"))) {
    foreach ($name in @("KARE ULM Dashboard.lnk", "KARE ULM Faculty Server.lnk")) {
        $path = Join-Path $folder $name
        if (Test-Path $path) { Remove-Item $path -Force; Write-Host "Removed $path" }
    }
}
$url = Join-Path ([Environment]::GetFolderPath("Desktop")) "KARE ULM Dashboard.url"
if (Test-Path $url) { Remove-Item $url -Force }
Write-Host "KARE ULM auto-start removed. The installed software itself was not deleted."
