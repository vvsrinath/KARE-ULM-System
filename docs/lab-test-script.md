# KARE ULM — One-page lab test script

For the lab administrator (Srinath V V). Time needed: ~20 minutes with one
faculty PC + one student PC. Tick ☐ → ☑ and note anything that fails.
Software: download `kare-ulm-windows-exes` from the latest green
GitHub Actions run (repo → **Actions** → latest run → Artifacts), or use
your locally built installers.

## Faculty PC (server)

- ☐ Install `KARE-ULM-Faculty-Server-Setup.exe` (or copy the exe to a folder and run it).
- ☐ Start Menu → **Setup administrator (Srinath V V)** → set your password (keep it safe; never share it).
- ☐ Dashboard opens at `http://127.0.0.1:8000` — sign in as **Administrator** (default choice).
  - ☐ Semester banner shows ~181 days remaining, all times end with **IST**.
- ☐ Run `Install-KARE-ULM-Autostart.ps1` from the install folder.
- ☐ **Restart the PC** → server starts by itself in the background, dashboard opens itself at sign-in.
- ☐ In the browser, choose **Install app** (address bar icon) so KARE ULM lives like a desktop app.
- ☐ Sign out → login page appears (never a blank screen). Sign in again.
- ☐ Stop the server app → reload the PWA → cached app / “Starting KARE ULM…” page, **no browser error page**. Restart the app → it reconnects itself.

## People (Admin page)

- ☐ **Download full sheet** → send it to one faculty member + fill one student row yourself → **Upload sheet** (one click). Both appear.
- ☐ New faculty member signs in with the temporary password shown once after upload.
- ☐ As faculty: Admin / Settings links are **not** in the menu; opening them directly shows “Administrator only”.

## Student PC

- ☐ Install `KARE-ULM-Student-Client-Setup.exe`, open it, set the server to the faculty PC name/IP (port 8000).
- ☐ **Enroll / refresh** → on the faculty PC: Computer Management → **Approve** this PC.
- ☐ Student sign-in: registration number + password. First time = registration number as password → set a new password when asked.
- ☐ Eye/Show button reveals the password while typing; Hide hides it again.

## A practical session

- ☐ Faculty: create a computer (or use auto-added), create + start a session, enroll the student, **Auto allocate**.
- ☐ Student PC: session + allocated PC shown → **Mark attendance** → faculty Attendance page shows Present.
- ☐ Reports page: attendance CSV downloads and contains the registration number with IST time.

## Examination

- ☐ Faculty: Examination Mode → create exam, add roster (seat label), start exam, allocate PC.
- ☐ Student PC: exam title + seat shown → **Mark exam attendance** works once.

## Resilience

- ☐ Turn the faculty PC **off and on** → server + dashboard return automatically; student client reconnects.
- ☐ Settings & Backups → **Create Backup Now** → file downloads; keep a copy outside the lab folder.
- ☐ Admin page → **Restart faculty server** → page reconnects by itself in a few seconds.

## If something fails, note

| Symptom | Quick check |
|---|---|
| Student PC cannot reach server | Same lab network? Windows Firewall allows TCP 8000 on faculty PC? Correct server name/IP in student client (“Change server”). |
| Dashboard shows “reconnecting” | Faculty server app not running — start `KARE ULM Faculty Server` (or restart the PC; auto-start should handle it). |
| Login says wrong account type | Top of login page: choose **Administrator** for the admin account, **Faculty** for faculty accounts. |
| Windows SmartScreen warning | “More info → Run anyway” (installers are unsigned locally; see docs/windows-testing.md). |
| Kiosk does not lock the PC | Expected on Pro/Home (app-only supervised mode). Shell Launcher needs Education/Enterprise — see `deployment/windows/kiosk/README.md`. |

Result: ☐ Pass (all above) ☐ Pass with notes ☐ Fail — list item numbers: __________
Tester / date: ______________________  Lab: __________
