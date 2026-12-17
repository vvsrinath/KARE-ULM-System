# How to test KARE ULM on Windows (without owning a Windows PC)

KARE ULM runs on Windows lab PCs, but Windows `.exe` files, the installer,
auto-start tasks and the desktop student client can only be truly tested on
Windows. You have three options — the first needs no Windows PC at all.

## Option A (recommended): GitHub Actions — automatic Windows testing

> **Verified:** workflow run #6 (commit `cd0a118`) completed **successfully** —
> PowerShell parsing, backend + student tests on Windows, dashboard build,
> faculty exe build + live smoke test, student exe build and Inno Setup
> installer compile all passed, with both exes uploaded as artifacts.

The repository contains `.github/workflows/windows-build.yml`. Every push to
`main` (and every manual run) makes GitHub run a real **Windows** machine:

1. Parses every PowerShell script (syntax check).
2. Runs backend tests and student-client tests on Windows.
3. Builds the faculty dashboard.
4. Builds `KARE ULM Faculty Server.exe` with PyInstaller (+ Inno Setup if available).
5. **Smoke-tests the exe**: `--check`, `--semester-status`, creates the
   administrator (`Setup-Admin` flow), starts the server, logs in through the
   real API, and verifies the dashboard + PWA manifest are served.
6. Builds `KARE ULM Student Client.exe` and uploads both executables as
   downloadable artifacts.

### How to see the results

1. Open your GitHub repository in the browser.
2. Click the **Actions** tab.
3. Open the latest **"KARE ULM Windows Build and Smoke Test"** run.
   - Green ✔ = all Windows checks passed on that commit.
   - Red ✘ = open the failed step to see the exact error message.
4. At the bottom of a successful run, under **Artifacts**, click
   `kare-ulm-windows-exes` to download the tested `.exe` files for your lab PC.
5. To re-run manually: **Actions → workflow → Run workflow**.

> Note: these CI artifacts are smoke-test builds (`-BuildId "CI-SMOKE"`).
> For a real semester release, build on the build machine with
> `.\deployment\windows\build-faculty-server.ps1 -BuildId "2027-S1" -SemesterStart "2027-01-05"`
> (or use a CI run triggered from that commit with the semester build stamp
> added to the workflow command).

## Option B: Any Windows PC (lab faculty PC is perfect)

On a Windows 10/11 PC with Python 3.12+ and Node.js 20+:

```powershell
git clone https://github.com/vvsrinath/KARE-ULM-System.git
cd KARE-ULM-System
.\deployment\windows\build-faculty-server.ps1 -BuildId "2027-S1"
.\deployment\windows\build-student-client.ps1
```

Then test manually:

1. Run `deployment\windows\output\KARE ULM Faculty Server.exe`.
2. Start-menu shortcut **Setup administrator (Srinath V V)** → create the sole admin.
3. Browser opens `http://127.0.0.1:8000/` → sign in as Administrator → dashboard loads.
4. Run `Install-KARE-ULM-Autostart.ps1`, restart the PC → server starts in the
   background at boot and the dashboard opens automatically at sign-in.
5. Sign out → back to login page (never a blank screen). Stop the server →
   reload the PWA → cached app/"Starting KARE ULM…" page, no browser error.
6. Admin page → download sheet, fill one faculty + one student row, upload →
   both appear, one click.
7. Start `KARE ULM Student Client.exe` on another PC (or same PC) → connect to
   this faculty PC → enrol → approve in Computer Management.

## Option C: Windows virtual machine on your own (Linux) computer

Install VirtualBox (free) on your Linux PC, create a Windows 10/11 VM
(90-day evaluation ISO is available from Microsoft), then follow Option B
inside the VM. This is slower than Option A but gives a full interactive
desktop for installer/kiosk checks.

## Signing installers (optional, for production releases)

The CI-built `.exe` files and locally built installers are **unsigned**.
Windows SmartScreen will warn on first run ("Windows protected your PC" →
*More info → Run anyway*). For a production release, sign the executables
and setup programs with a code-signing certificate (OV/EV from a CA, or an
Azure Trusted Signing identity) using `signtool`:

```powershell
signtool sign /fd SHA256 /a "deployment\windows\output\KARE ULM Faculty Server.exe"
signtool sign /fd SHA256 /a "deployment\windows\output\KARE-ULM-Faculty-Server-Setup.exe"
signtool verify /pa /v "deployment\windows\output\KARE ULM Faculty Server.exe"
```

Add a timestamp (`/tr http://timestamp.digicert.com /td SHA256`) so
signatures stay valid after the certificate expires. Never commit
certificates or private keys to the repository; keep them in the
vendor's secure storage (CI can use a protected secret + `signtool`
step when a certificate is available).

## What does NOT work for real Windows testing

- **Wine on Linux** cannot reliably test PyInstaller exes, Inno Setup,
  scheduled tasks, firewall rules or kiosk behaviour. It may run a simple
  exe, but a pass under Wine proves almost nothing about a real lab PC.
- Cross-building from Linux is not supported by PyInstaller/Inno Setup.

## What is already tested on Linux (every commit)

Backend tests (auth/RBAC, single-admin, sheets, semester lock/archive/reset,
IST, reports, backups), student-client tests, launcher tests, dashboard
production build, and live browser end-to-end checks (login/admin/faculty,
22 pages, offline PWA reload, sign-out). The Windows workflow above repeats
the test suites on Windows and adds the real exe build + smoke test.
