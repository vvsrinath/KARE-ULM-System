# KARE ULM Student Kiosk (Tauri) — planned

Managed student PC desktop app (Windows) for KARE ULM System.

## Purpose
- Full-screen student kiosk for assigned lab computer.
- Shows session/assignment/remaining time.
- Auto-end/lock on session end (via backend state + approved local PowerShell action).
- No DevTools in release build.
- Receives only predefined commands (LOCK/RESTART/SHUTDOWN/SYNC_CONFIG/END_SESSION) after backend authorization.

## Security boundary
Tauri UI is not enough by itself. Real lockdown requires Windows/IT policy:
- non-admin student account
- Assigned Access / kiosk startup task
- Chrome/WebView2/Windows policy to disable DevTools/shortcuts as approved
- auto-relaunch task

## Next implementation steps
1. Initialize Tauri app (`npm create tauri-app@latest`) in this folder.
2. Add device enrollment + local config.
3. Poll `/api/labs/:labId/computers/:computerId/commands/pending`.
4. Execute only predefined PowerShell scripts from `windows-management/`.
5. Report command status back to API.
