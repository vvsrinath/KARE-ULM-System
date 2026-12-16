# Windows deployment

## Student client

### Build

1. Install Python 3.12+ and Inno Setup 6.
2. From the repository root, open PowerShell:

```powershell
.\deployment\windows\build-student-client.ps1
```

3. Outputs:
   - Standalone app: `student-client\dist\KARE ULM Student Client.exe`
   - Installer: `deployment\windows\output\KARE-ULM-Student-Client-Setup.exe`

### Distribute

Give only the installer (or standalone `.exe`) to student PCs. End users do not need Python.

First-run setup on each student PC:

- Enter the faculty computer name or LAN IP.
- Keep port `8000` unless changed on the server.
- Click **Test connection**, then **Save and continue**.
- Enroll the PC if the lab requires an enrollment code.

See `student-client/README.md` for end-user instructions and troubleshooting.

## Faculty backend/dashboard

### Build

On a Windows build machine with Python 3.12+, Node.js 20+, and Inno Setup 6:

```powershell
.\deployment\windows\build-faculty-server.ps1
```

The script:

1. Builds `faculty-dashboard/dist` with `npm run build`.
2. Bundles the FastAPI app, Alembic migrations, admin bootstrap CLI, and built dashboard into one executable.
3. Creates `deployment\windows\output\KARE ULM Faculty Server.exe`.
4. Creates `deployment\windows\output\KARE-ULM-Faculty-Server-Setup.exe` if Inno Setup is installed.

The Windows `.exe` cannot be cross-built from Linux; the scripts and installer source are committed and must be run on Windows.

### Install and use

1. Copy `KARE-ULM-Faculty-Server-Setup.exe` to the faculty computer.
2. Run it as administrator (it adds a firewall rule for inbound TCP `8000`).
3. Open **Start → KARE ULM → Setup admin account** and create the local admin.
4. Open **Start → KARE ULM → KARE ULM Faculty Server**.
5. Browse to `http://127.0.0.1:8000` and log in.

Data is stored in `%APPDATA%\KARE ULM\Faculty Server\`. See `deployment/windows/faculty/README.md` for full end-user instructions, configuration, and troubleshooting.

This is an installed, manually started server application, not a Windows service. A Start Menu shortcut can optionally start it at login from the installer.
