# Windows Management Design (Phase 1 foundation)

## Security boundary

The UniLab React PWA is **not** a Windows security boundary. Browser JavaScript cannot reliably prevent DevTools, window close, task switching, screenshots, or OS-level exit. Real enforcement must use university-approved Windows and Chrome management controls.

## Required controls (Windows/Chrome policy layer)

- Use a managed Windows student account (non-admin) and separate IT admin account.
- Launch Chrome in kiosk/full-screen using a supported method (Assigned Access or approved scheduled task/policy) pointing to the local UniLab URL.
- Disable DevTools via managed Chrome policy (for example `DeveloperToolsAvailability=2`) where university IT approves.
- Disable/limit browser shortcuts and OS escape paths only through supported Windows/Assigned Access policies. Do not claim web code can block them.
- Configure auto-relaunch of the approved Chrome/UniLab session only through an approved Task Scheduler/task + policy configuration.
- Session end is authoritative from the backend schedule/session state. When a practical session ends, the backend marks the session ended and the managed device agent applies the approved Windows action (lock/sign out/return to approved state). Do not force-kill user apps without approved policy.
- Force Mode ON/OFF is controlled only by `SUPER_ADMIN` and `FACULTY` (per backend RBAC), stored as desired/applied config, and applied by the local device agent.

## Kiosk/session requirements requested

- Full-screen/kiosk mode is desired for managed student sessions.
- Inspect/DevTools must be disabled by Chrome/Windows policy (not by React).
- Closing the managed UniLab kiosk is prevented only by Windows/Assigned Access/policy; the web app cannot guarantee it.
- Session auto-end/auto-cut at session end must be driven by backend session expiry + approved Windows session control.
- Only Faculty/Admin can control Force Mode and policy changes.

## PowerShell scripts (planned)

Scripts live under `windows-management/` and are predefined/signed-or-verified. The dashboard never sends arbitrary PowerShell commands.

- `install/Install-UniLab.ps1`
- `startup/Register-UniLabStartup.ps1`
- `kiosk/Configure-Chrome.ps1`
- `kiosk/Configure-AssignedAccess.ps1`
- `policies/Enable-ForceMode.ps1`
- `policies/Disable-ForceMode.ps1`
- `monitoring/Test-LabServer.ps1`
- `monitoring/Test-ChromeStatus.ps1`
- `monitoring/Get-ComputerHealth.ps1`
- `recovery/Restore-ApprovedConfiguration.ps1`
