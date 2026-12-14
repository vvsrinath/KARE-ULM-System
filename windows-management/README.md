# KARE ULM Windows Management (PowerShell)

Predefined scripts only. No arbitrary command execution from dashboard/API.

## Safety
- Run only on university-approved test/lab machines.
- Review with IT before production use.
- Use least-privilege service/task accounts.
- Do not disable Windows security protections.
- Keep private keys/certs in Windows protected storage.

## Scripts
- `install/Install-UniLab.ps1` - install/register local agent components
- `startup/Register-UniLabStartup.ps1` - register startup/scheduled task
- `kiosk/Configure-Chrome.ps1` - configure Chrome launch for local KARE ULM URL
- `kiosk/Configure-AssignedAccess.ps1` - apply approved Windows kiosk/Assigned Access (edition-dependent)
- `policies/Enable-ForceMode.ps1` - apply approved force-mode profile
- `policies/Disable-ForceMode.ps1` - restore approved normal profile
- `monitoring/Test-LabServer.ps1` - test local server connectivity
- `monitoring/Test-ChromeStatus.ps1` - check Chrome process/state
- `monitoring/Get-ComputerHealth.ps1` - collect basic health and send heartbeat
- `recovery/Restore-ApprovedConfiguration.ps1` - restore approved baseline
