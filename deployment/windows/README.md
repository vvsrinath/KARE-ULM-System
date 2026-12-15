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

The faculty computer still runs the FastAPI backend and React dashboard from source in this phase:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In another terminal:

```powershell
cd faculty-dashboard
npm install
npm run dev
```

Windows firewall must allow inbound TCP port 8000 on the faculty computer for student PCs.

> Packaging the faculty backend/dashboard as a normal Windows service/installer is still planned (Phase 12). The student client is the first packaged application.
