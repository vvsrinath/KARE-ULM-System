# KARE ULM Student Client

**Official software name:** Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM).

Short name: **KARE ULM**.

The student client is a PySide6 desktop application installed on each student PC. It talks only to the local faculty computer's FastAPI backend over the lab LAN. It never opens the SQLite database directly.

> **Status:** Phase 4 foundation implemented — first-run server setup, KARE branding, real backend health/config check, stable device ID, enrollment, heartbeat, config persistence, CLI checks, tests, and Windows packaging scripts. Sessions, PC allocation, attendance, and examination mode are still planned and are clearly marked as unavailable in the UI.

---

## 1. End-user installation (Windows)

You do **not** need Python installed if you use the installer.

1. Get `KARE-ULM-Student-Client-Setup.exe` from your lab faculty/IT administrator.
2. Double-click it.
3. Choose **Install** for the current user (no administrator rights required).
4. Click **Finish**. The app may launch automatically.
5. On first launch, the **KARE ULM - Server setup** window opens:
   - Enter the **faculty computer name or LAN IP** (for example `lab-pc` or `192.168.1.10`). There is no hardcoded lab IP in the software.
   - Keep port `8000` unless your faculty server uses another port.
   - Click **Test connection**. It must show `Connected (status: ok, lab: ...)`.
   - Click **Save and continue**.
6. If your lab uses an enrollment code, type it and click **Enroll / refresh**. If not, just click **Enroll / refresh** once to register this PC.
7. The main window should show:
   - Connection: `Connected (ok)`
   - Enrollment: `Approved`

You can close and reopen the app any time; the server and device ID are remembered.

### What the installed client does now

- Shows the KARE logo and official KARE/KLU/ULM name.
- Checks the real backend `/api/health` and `/api/client/config` endpoints.
- Stores a stable local device ID.
- Enrolls the PC through the backend API (never direct database access).
- Sends a heartbeat after enrollment.
- Reports connection/enrollment status honestly.
- Marks sessions, allocation, attendance, and exam mode as planned, not finished.

---

## 2. Build the installer (administrator/developer, Windows)

Prerequisites on the build computer:

- Windows 10/11
- Python 3.12+
- [Inno Setup 6](https://jrsoftware.org/isinfo.php) (optional, only to create the normal Next/Next installer)

From the repository root in **PowerShell**:

```powershell
.\deployment\windows\build-student-client.ps1
```

The script will:

1. Create `student-client\.venv` if needed.
2. Install `PySide6`, `httpx`, `pytest`, PyInstaller and Pillow.
3. Generate a square `.ico` from the supplied KARE logo.
4. Build `student-client\dist\KARE ULM Student Client.exe`.
5. If `iscc.exe` is found, build `deployment\windows\output\KARE-ULM-Student-Client-Setup.exe`.

Give the setup `.exe` to the lab PCs. End users do not need Python.

If Inno Setup is not installed, the standalone `.exe` still works: copy it to a folder on the student PC and create a desktop shortcut manually.

---

## 3. Run from source (development/testing)

```powershell
cd student-client
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt

# Save the lab server and verify it without opening the GUI
python -m student_client --server http://lab-pc:8000 --check

# Launch the GUI
python -m student_client
```

On Linux/macOS for testing:

```bash
cd student-client
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
QT_QPA_PLATFORM=offscreen python3 -m student_client --check
```

### CLI options

| Option | Purpose |
| --- | --- |
| `--server URL` | Save the lab server URL and exit |
| `--check` | Check health/config and print JSON, then exit |
| `--config PATH` | Use a specific config file |
| `--reset-config` | Delete local config (server, device ID) |
| `--version` | Show client version |

Example:

```bash
python -m student_client --config ./test-config.json --server http://127.0.0.1:8000 --check
```

---

## 4. Configuration

Default config locations:

| OS | Path |
| --- | --- |
| Windows | `%APPDATA%\KARE ULM\student-client.json` |
| macOS | `~/Library/Application Support/KARE ULM/student-client.json` |
| Linux | `~/.config/KARE ULM/student-client.json` |

The JSON contains only:

- `server_url`
- `device_id`
- `device_name`
- `lab_id`
- `poll_interval_seconds`
- `app_version`

It does **not** store the enrollment code or passwords.

Environment overrides:

- `KARE_ULM_SERVER_URL` — prefill server on first launch
- `KARE_ULM_STUDENT_CONFIG` — use a different config file path

---

## 5. Troubleshooting

| Problem | Fix |
| --- | --- |
| `Connection failed: Cannot reach ...` | Check the student PC is on the same LAN, the faculty computer is running the backend, and the host/port are correct. Use **Change server**. |
| `Connection failed: HTTP 401` with enrollment | The enrollment code is wrong. Ask the lab faculty for the current code. |
| `Enrollment: Revoked` | Contact lab faculty; the device was revoked on the server. |
| App window opens but says `Not configured` | Click **Change server**, test, and save. |
| Windows SmartScreen warning | The app is locally built and unsigned. Install the trusted installer supplied by your lab, or ask IT to sign it. |
| Antivirus quarantines the `.exe` | PyInstaller one-file apps are sometimes flagged. Whitelist the lab-supplied file after verifying its source. |
| Config appears lost | Click **Open config folder** in the app to inspect the JSON file. |

---

## 6. Tests

```bash
cd student-client
python -m pytest -q
```

On headless Linux:

```bash
QT_QPA_PLATFORM=offscreen PYTHONPATH=src:.deps .deps/bin/pytest -q
```

Current result: **12 passed** (config, device identity, API client, UI smoke).

---

## 7. Data and privacy

- No student personal data is stored by the client.
- Device ID is a random stable identifier created on first run.
- All meaningful data stays on the lab's local backend.
- No cloud service, internet account, or external API is used.
