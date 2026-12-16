# KARE ULM Faculty Server (Windows installer)

This is the faculty-side Windows package for Phase 12. It installs the FastAPI backend and the built React faculty dashboard as one normal Windows application.

> Honest status: this is an **installed, manually started server application**, not a Windows service. A Start Menu shortcut can optionally start it at login. The console window must remain open while the server is running.

## For faculty / lab administrators

### Install

1. Copy `KARE-ULM-Faculty-Server-Setup.exe` to the faculty computer.
2. Right-click and choose **Run as administrator** (the installer adds a firewall rule).
3. Click **Next → Next → Install → Finish**.

### First run

1. Open **Start → KARE ULM → Setup admin account**.
2. Enter a username and password when prompted. Nothing is prefilled or hardcoded.
3. Open **Start → KARE ULM → KARE ULM Faculty Server**.
4. A console window opens and the dashboard opens in the browser at `http://127.0.0.1:8000`.
5. Log in with the admin account you created.

The server listens on port `8000` on all LAN interfaces so student PCs can connect. The installer adds a Windows Firewall rule for inbound TCP `8000`.

### Where data is stored

All lab data lives in:

```text
%APPDATA%\KARE ULM\Faculty Server\
```

That folder contains:

- `.env` — local configuration, including a randomly generated `SECRET_KEY`
- `kare_ulm.db` — SQLite database
- `backups\` — database backups
- `server.log` — console output if redirected by the operator

**Never delete this folder.** It contains academic, attendance, allocation, exam, device, and audit history.

### Change lab settings

Edit `%APPDATA%\KARE ULM\Faculty Server\.env` with Notepad, then restart the server.

Common settings:

- `LAB_ID` / `LAB_NAME` — how this lab appears to student clients
- `STUDENT_ENROLLMENT_CODE` — leave empty unless enrollment must be restricted
- `API_PORT` — change only if port `8000` is already used (student clients must use the same port)
- `SECRET_KEY` — already generated randomly; do not share it

### Student PCs

In the KARE ULM student client, enter the faculty computer name or LAN IP and port `8000`, then click **Test connection** and **Save and continue**.

### Restore a backup

1. In the dashboard **Settings & Backups** page (admin account), click **Stage Restore** for the backup you want.
2. The server validates the backup and writes `kare_ulm.db.restore-pending` beside the live database. It does **not** overwrite the live database.
3. Stop the KARE ULM Faculty Server completely (close the console window).
4. Copy the current `kare_ulm.db`, `kare_ulm.db-wal`, and `kare_ulm.db-shm` files somewhere safe as a rollback copy.
5. Replace `kare_ulm.db` with the `.restore-pending` file (rename it to `kare_ulm.db`), and delete any stale `-wal`/`-shm` files.
6. Restart the faculty server and log in.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| Browser does not open | Open `http://127.0.0.1:8000` manually. Check the console for `Uvicorn running on ...`. |
| Port already in use | Change `API_PORT` in `.env`, restart, and update student PCs. |
| Student PC cannot connect | Confirm both PCs are on the same LAN, firewall rule exists, and the faculty server console is running. |
| Login fails | Run **Setup admin account** again to reset the local admin password. |
| Forgot admin password | Run **Setup admin account** and create/reset an admin account locally. |
| Dashboard shows a stale error | Restart the server after editing `.env`. |
| SmartScreen warning | The app is locally built and unsigned; install only the copy supplied by your lab IT. |

## Build the installer

Prerequisites on a Windows build machine:

- Windows 10/11
- Python 3.12+
- Node.js 20+
- Inno Setup 6 (optional, for the Next/Next installer)

From the repository root in PowerShell:

```powershell
# Normal build:
.\deployment\windows\build-faculty-server.ps1

# One stamped build per semester (recommended):
.\deployment\windows\build-faculty-server.ps1 -BuildId "2027-S1" -SemesterStart "2027-01-05"
```

Outputs:

- `deployment\windows\output\KARE ULM Faculty Server.exe`
- `deployment\windows\output\KARE-ULM-Faculty-Server-Setup.exe` when Inno Setup is installed

The script builds the dashboard with `npm run build`, then bundles the API, migrations, admin bootstrap CLI, and dashboard (PWA) into one executable. No Python, Node.js, npm or pip is required on the faculty computer after installation.

## Always-on after installation (no commands to run)

- The installer registers automatic start when the PC turns on (scheduled task at logon + startup, restart-on-failure). Re-run any time:
  `powershell -ExecutionPolicy Bypass -File .\Install-KARE-ULM-Autostart.ps1`
- Double-click `Start-KARE-ULM.bat` to start manually and open the dashboard.
- The launcher is single-instance and supervises/restarts the server automatically; student PCs reconnect on their own.
- The dashboard at `http://127.0.0.1:8000/` is an installable local **PWA** (browser *Install app* prompt; desktop shortcuts are created by the installer/auto-start script).
- Each semester build stops after 6 months, auto-archives the finished semester to `semester_archives\` beside the faculty data (verified backup + exports + manifest), and the new semester build (or the dashboard’s *Archive & start new semester* button) resets to a fresh semester.
- Useful build flags: `--semester-status` (print countdown/lock JSON), `--archive-and-reset` (archive + start new semester), `--build-id <id>`, `--semester-start <ISO date>`, `--no-restart`, `--no-browser`.

## First-time administrator setup (only ONE administrator)

After installing, run **Setup administrator (Srinath V V)** from the Start Menu (or `Setup-Admin.ps1`) once. It securely prompts for the administrator password (never saved in any shared file) and creates the single administrator account (username `admin`, name Srinath V V by default). Packaged installs run with `SINGLE_ADMIN_MODE=true`, so no second administrator can be created; only this administrator can add faculty/students and change settings. All times in the dashboard, student client and reports are shown strictly in IST.
**Security:** never type a password that was shared in chat/email into any file or commit it to source control. If one was ever shared, choose a NEW password during setup. To reset it later, stop the server and run `Setup-Admin.ps1` again on the faculty PC.

## Standalone source run (not packaged)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python bootstrap_admin.py

cd ..\faculty-dashboard
npm ci
npm run dev
```

Use this only for development. The packaged installer serves the API and dashboard from the same origin.
