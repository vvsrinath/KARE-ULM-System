# KARE ULM Staff Portal launcher (staff/admin PCs)

A tiny single-file launcher for staff and administrator PCs. It does
**not** install a database or a heavy desktop app: it remembers the
Main Faculty PC address, checks the faculty server is reachable, and
opens the web portal in Edge/Chrome **app mode** (`--app=`) so it
feels like a clean desktop app while running 100% in the browser
against the Main PC's backend/SQLite over the LAN.

## Files

- `staff_portal_launcher.py` — the tiny launcher source (Tkinter
  dialog prompt, built to `KARE-ULM-Staff-Portal.exe` by
  `build-staff-portal.ps1` with PyInstaller; no Python needed on
  staff PCs). It also honours the legacy `server.txt` name.
- `staff-portal.bat` — the same launcher as a plain batch file
  (works standalone; can also be packed with IExpress manually).

## Build the exe (on any Windows PC, or via GitHub Actions)

```powershell
# Prompted version: staff type the faculty PC on first launch
.\deployment\windows\staff\build-staff-portal.ps1

# Pre-configured version: fixed faculty PC name, zero typing
.\deployment\windows\staff\build-staff-portal.ps1 -ServerHost CSE-LAB1-PC
```

Output: `deployment\windows\output\KARE-ULM-Staff-Portal.exe`.
CI builds and smoke-tests it on every push (see
`.github/workflows/windows-build.yml`) and uploads it with the other
executables artifact.

Manual IExpress alternative: run `iexpress`, choose *Create new Self
Extraction Directive file → Extract files and run an installation
command*, add `staff-portal.bat`, set the install program to
`cmd /c staff-portal.bat`, and finish. The PyInstaller build above
is the supported automated path.

## First launch behaviour

1. If `%LOCALAPPDATA%\KARE_ULM_Staff\server.txt` does not exist, the
   launcher asks for the Main Faculty PC name/IP (bare host, host:port,
   or a full `http(s)://…` URL are all accepted) and saves
   `http://HOST:8000`. With a pre-configured build it saves the baked
   host instead of asking.
2. It health-checks `GET <server>/api/v1/health` with retries
   (the faculty PC may still be booting).
3. If unreachable, it offers: **Enter** = retry, **C** = change server
   (deletes the saved address), **X** = exit.
4. If reachable, it opens the portal: Edge `--app=` preferred, then
   Chrome `--app=` at its standard install paths, otherwise the
   default browser.

To point a staff PC at a different lab later, delete
`%LOCALAPPDATA%\KARE_ULM_Staff\server.txt` and double-click again.

Environment overrides (for testing/scripts):
`KARE_ULM_STAFF_HEALTH_RETRIES` (default 6),
`KARE_ULM_STAFF_NO_PAUSE=1` (never wait for keyboard input).

## How the lab connects together

- **Main Faculty PC** (`CSE-LAB1-PC`): runs
  `KARE-ULM-Faculty-Server-Setup.exe` permanently in the background
  (binds `0.0.0.0:8000`), hosting SQLite + FastAPI + the React PWA,
  with semester archive/reset and optional HTTPS.
- **Staff/admin PCs**: double-click `KARE-ULM-Staff-Portal.exe` →
  Edge/Chrome app window connected live to the Main PC (REST +
  WebSocket `/ws/lab-status`).
- **Student PCs**: `KARE ULM Student Client.exe` → same Main PC for
  enrolment, heartbeat, sign-in and attendance.

If HTTPS was enabled on the faculty server (Admin page), save the
address as `https://HOST:8000` and select the downloaded
`kare-ulm-server.crt` certificate in the student client / accept the
certificate once in the browser on staff PCs.
