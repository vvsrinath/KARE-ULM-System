# KARE ULM

**Official software name:** Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM).

Developed and created by **Srinath Vatchavari Venkateshan** (© 2026, all rights reserved) · [vvsrinath0@gmail.com](mailto:vvsrinath0@gmail.com) · [LinkedIn](https://www.linkedin.com/in/srinath-v-a26b372b7/) · [Portfolio](https://srinathvatchavarivenkateshan.netlify.app/)

Short name used in the interface: **KARE ULM**. The KARE logo is used in the faculty dashboard (sidebar, header, login page, dashboard, footer, browser title/favicon), the backend branding responses, the installable PySide6 student client, and the Windows installer/build assets.

KARE ULM is an **offline, LAN-only** university computer laboratory management system.

Each laboratory is independent: the faculty computer in that lab runs the FastAPI backend, hosts the local SQLite database, serves the React faculty dashboard, and communicates with student desktop clients over the same LAN. There is no cloud, internet dependency, paid service, Docker requirement, or university-wide central server. Student PCs never access the SQLite database directly — only the backend reads/writes it.

---

## 1. Current status

The repository contains the earlier working KARE ULM laboratory modules plus **Phase 1 — Foundation** of the approved product specification in `docs/kare-ulm-design.md`.

### Approved Phase 1 — Foundation (implemented and verified)
- **Branding and private About pop-up:** fixed KARE ULM name and official KARE logo everywhere; copyright and ownership belong exclusively to **Srinath Vatchavari Venkateshan** and are shown only in the **About** pop-up opened by clicking **About** (not on the login, dashboard, footer or other pages).
- **Help page:** covers **Update & Maintenance**, **Renew Software**, and **Support Contact** (**Srinath Vatchavari Venkateshan**; no invented email/phone).
- **API foundation:** `/api/v1` FastAPI skeleton with health, auth (login/me/logout/users), installation/settings and semester endpoints; existing `/api/*` routes remain for the earlier modules.
- **Database foundation:** additive Alembic migrations `0005_foundation_phase1` (`auth_sessions`, `login_attempts`, `installation_records`, `application_settings`) and `0006_semester_lifecycle` (`semester_cycles`), plus persistent installation identity/default settings; existing tables/data are untouched.
- **Authentication and RBAC:** Argon2id password hashing (legacy PBKDF2 hashes are verified and rehashed on successful login), opaque random revocable bearer sessions stored server-side as SHA-256 hashes, login rate limiting, and server-side admin/faculty/student RBAC.
- **Verification:** backend tests **42 passed, 1 skipped** (last-admin test needs a fresh DB; also verified standalone), student client **14 passed**, faculty launcher **5 passed**, fresh Alembic migration check through `0006_semester_lifecycle`, dashboard production build passed, live browser smoke tests (login, private About visibility, Help page, logout revoking the server session, v1 health/installation, semester expiry lock/auto-archive/reset), and a 22-page browser sweep for admin + faculty with zero console errors.

### Semester lifecycle + always-on local PWA (implemented and verified)
- **One build = one 6-month semester.** The active cycle starts on first run (or at the build-stamped `SEMESTER_START_AT`) and expires 6 calendar months later; the dashboard shows the full countdown/progress bar and `GET /api/v1/health` reports `semester_days_remaining`.
- **At expiry the old build stops:** all mutating lab APIs return HTTP `423 SEMESTER_LOCKED` (student PCs show “semester ended”); reads, exports, backups, login and recovery remain available.
- **Old information is stored properly in a local folder:** the expired semester auto-archives to `ARCHIVE_DIR` (default `./semester_archives` beside the faculty data) as a timestamped folder with a verified SQLite backup, CSV/XLSX exports and `manifest.json` (SHA-256 checksums + row counts). Nothing is reset before that verified archive exists.
- **Dashboard auto-reset for the new semester:** an administrator clicks **Archive & start new semester** (locked screen or Settings & Backups), or installs the new semester build (`PRODUCT_BUILD_ID` stamped by `build-faculty-server.ps1 -BuildId …`), which archives and resets automatically to a fresh semester with a new 6-month countdown. The acting admin account is preserved; everything else of the old semester lives in the archive folder.
- **No npm/pip commands on lab PCs:** the packaged faculty server `.exe` serves the built dashboard PWA from the same origin (`http://127.0.0.1:8000`). Double-click `Start-KARE-ULM.bat` or the desktop shortcut; the installer registers automatic start at logon/startup (`Install-KARE-ULM-Autostart.ps1`, scheduled task with restart-on-failure, single-instance lock and supervisor restart loop), so when the faculty PC turns on everything reconnects by itself. The dashboard is an installable local PWA (`manifest.webmanifest` + service worker); its connection banner auto-recovers after a restart. Linux equivalents: `scripts/start-kare-ulm-linux.sh` and `deployment/linux/install-autostart.sh`.

### One administrator, IST-only times, admin sheets, simple faculty UI (implemented and verified)
- **Same PWA for admin and faculty; only the administrator has full rights.** Packaged installs run with `SINGLE_ADMIN_MODE=true`: exactly one administrator account (created once at setup by `Setup-Admin.ps1`, default name **Srinath V V** — password is prompted securely, never stored in source). Only that administrator can add/change faculty and students, use the Admin page, Settings & Backups, Faculty & Users and Audit Logs (faculty direct-URL access is also blocked). The last/only administrator cannot be demoted or deactivated, and sheets can never change any administrator account. *Never hardcode or share the administrator password; if a password was ever shared in chat/documents, choose a new one in Setup-Admin.*
- **All dates and times are strictly IST (Asia/Kolkata)** in the dashboard, student client, reports (CSV/PDF/XLSX), semester archives/manifests and session/exam forms (entered times are interpreted as IST). Server/system timezone is never used for display; instants are stored in UTC internally.
- **Admin sheet workflow:** Admin page → download the Excel sheet (combined Faculty + Students, or separate sheets) → send it to faculty/students to fill their row → upload the filled `.xlsx` in one click. The **latest uploaded sheet is followed**: new people are added (new faculty get a generated temporary password shown once to the admin), changed details are updated, and (by default) faculty/students missing from the latest sheet are deactivated — never deleted.
- **Student sign-in by registration number:** imported students get a login account (username = registration number, first password = registration number, forced change at first sign-in, rate-limited). Students sign in on an approved PC in the student client; one active session per student (new sign-in kicks the old). Attendance/session lookup then uses the signed-in student — never guessed from the device (device-only fallback remains for compatibility). Endpoints: `POST /api/v1/student-auth/login`, `POST /api/v1/student-auth/change-password`, `GET /api/v1/student-auth/me`.
- **Simple faculty dashboard:** no technical/raw details (no JSON payloads, endpoint names or IDs) — only simple cards, lists and counts in plain language. This was verified in a browser sweep of all 22 pages (admin and faculty) with zero console errors.
- **Human-designed UI + reliable sign-out:** grouped sidebar menu (Home / Teaching / People & Courses / Lab / System) with a scrollable sticky menu, IST greeting + date on the dashboard, calm single-logo layouts (login, sidebar, footer, About) and proper square PWA icons cropped from the KARE crest. Signing out always returns to the login page (the faculty default view) — never a blank screen; a friendly error card replaces any unexpected UI failure instead of a blank page.
- **PWA always opens on localhost, never a browser error page:** the service worker (network-first, HTTP 5xx treated as offline) serves the cached app when the faculty server is off/restarting, with a branded “Starting KARE ULM…” offline page that reloads automatically as soon as `127.0.0.1:8000` answers. Verified live: with the server stopped, reloading the installed PWA opens the cached login/dashboard shell — no “can’t reach” browser page. (Nothing can run while the PC is fully off; at boot the Startup task starts the server headless in the background and the Logon task opens the dashboard automatically.)
- **Administrator reset controls (Admin page):** *Reset PWA on this device* (unregisters the service worker, clears caches, reloads fresh), *Reset software (archive first)* (archives the semester locally, then starts fresh and signs out), and *Restart faculty server* (graceful supervisor restart; the dashboard reconnects automatically).

### Earlier laboratory modules still present in the codebase (source + tests)
- Authentication and RBAC (admin, faculty, student roles)
- Academic master data (departments, academic years, semesters, class sections, subjects, practicals, faculty assignments, timetable)
- Student records and CSV/XLSX import with enrollment records
- Student device enrollment, faculty/admin approval and revocation, heartbeats
- Live monitoring overview and authenticated WebSocket updates (`/ws/lab-status`)
- Practical sessions (one active normal session per lab)
- PC allocation (automatic or manual, release, restore on session completion)
- Attendance (faculty manual marking and student-client marking validated by the backend)
- Examination Mode (separate roster, seating/allocation, exam attendance, release on end)
- Maintenance mode and maintenance history
- Reports: attendance CSV, branded PDF, devices/computers XLSX
- Admin-only audit logs
- Admin-only local SQLite backups (online backup API), download, and staged restore
- Faculty/student Windows packaging sources (PyInstaller + Inno Setup scripts)

**Honest limitations (details in section 10):**
- **Later phases of `docs/kare-ulm-design.md` not implemented yet:** Ed25519 `.ulic` vendor licence files (superseded by the chosen “new software build each semester” method above), student registration-number credential login, Windows kiosk configuration, expanded semester imports/reports. Semester expiry lock, countdown, auto-archive and reset **are** implemented.
- Windows `.exe`/installer binaries and auto-start task behavior cannot be built or tested on Linux. Build scripts, installer, auto-start scripts and launcher logic are committed and launcher-tested, but the actual Windows binaries, scheduled-task registration and PWA install prompt must be built/verified on Windows test machines.
- The student client displays sessions, allocation and attendance, can mark attendance, and now also shows the active examination + seat and can mark exam attendance (`features.examination_mode = true`).
- The packaged faculty server runs HTTP on the lab LAN by default; optional local HTTPS (self-signed certificate generated on the faculty PC) can be enabled from the Admin page — see below.
- Backup restore is intentionally staged as `<database>.restore-pending`; it never overwrites the live database while the server is running. Applying it is a manual, server-stopped step.
- Student records are managed by CSV/XLSX import, the admin sheet upload, and a per-student edit/deactivate form in the dashboard (linked sign-in account stays in sync).
- Passwords can be changed by their owner in Settings or reset by the administrator from Faculty & Users (“Set password”) or the admin sheet upload; `bootstrap_admin.py` remains the local recovery path if the sole administrator password is lost.

---

## 2. Architecture

### Independent lab architecture
- **Faculty computer = local server** (FastAPI + SQLite + dashboard + monitoring endpoint).
- **Student computers = PySide6 desktop clients** that talk to the local backend over LAN.
- **No direct DB access from student PCs.** Only the backend reads/writes SQLite.
- **No hardcoded server IP, credentials, student data, or faculty accounts** anywhere in source.

### Communication
- HTTP JSON APIs (FastAPI)
- Authenticated WebSocket `/ws/lab-status?token=<bearer token>` for live device heartbeat updates (dashboard also polls every 15 seconds as a fallback)
- Configurable server hostname/IP and port in local config (student client setup dialog or `.env` on the faculty server)

### Storage and stack
- **SQLite** (one DB per lab): WAL mode, foreign keys enforced, timestamps on core tables.
- **SQLAlchemy 2.0** ORM + **Alembic** migrations (`0001_initial_foundation` → `0002_student_devices` → `0003_academic_students` → `0004_operations` → `0005_foundation_phase1` → `0006_semester_lifecycle`).
- **Python 3.12+ / FastAPI / Uvicorn / Pydantic**, Argon2id (`argon2-cffi`), opaque revocable bearer sessions.
- **React + TypeScript + Vite + Tailwind** faculty dashboard, built as an installable local **PWA** and served same-origin by the backend (no separate static server, no npm/pip on lab PCs).
- **PySide6 + httpx** student desktop client
- **openpyxl / reportlab** for XLSX/PDF reports

---

## 3. Repository structure

```text
kare-ulm/
├── backend/                     # FastAPI backend
│   ├── app/
│   │   ├── api/                 # legacy /api routes + /api/v1 (health, auth, installation)
│   │   ├── core/                # settings and official branding constants
│   │   ├── models/              # SQLAlchemy models (foundation, academic, operations, devices, users, system)
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # business logic, auth, settings, audit logging, reports, backups
│   │   ├── security/            # Argon2id hashing, opaque hashed sessions, RBAC dependencies
│   │   ├── database/            # engine/session/Base, default lab seeding
│   │   ├── monitoring/          # WebSocket broadcast manager
│   │   └── main.py              # FastAPI app entry and router wiring
│   ├── migrations/versions/     # Alembic migrations 0001–0005
│   ├── tests/                   # pytest tests (30 passing)
│   ├── bootstrap_admin.py       # interactive/env-driven first admin creation (no default credentials)
│   ├── .env.example
│   └── requirements.txt
├── faculty-dashboard/           # React + TS + Vite + Tailwind dashboard
│   ├── public/kare-logo.png
│   ├── src/
│   │   ├── branding.ts
│   │   ├── context/AuthContext.tsx
│   │   ├── components/          # Brand, AboutModal, DataTable, CrudPage, FormFields, StatusBadge, etc.
│   │   ├── pages/               # Login, Dashboard, Help, Sessions, PC Allocation, Attendance, Exam Mode,
│   │   │                        # Maintenance, Students, Faculty & Users, academic pages, Computer Management,
│   │   │                        # Reports, Audit Logs, Settings & Backups
│   │   ├── services/api.ts
│   │   ├── types/api.ts
│   │   ├── App.tsx
│   │   └── main.tsx
│   └── vite.config.ts           # /api and /ws proxy to 127.0.0.1:8000
├── student-client/              # Installable PySide6 student app
│   ├── src/student_client/      # branding, config, API client, CLI, PySide6 UI
│   ├── tests/                   # 14 passing tests
│   └── README.md                # end-user setup and troubleshooting
├── deployment/windows/
│   ├── build-student-client.ps1
│   ├── build-faculty-server.ps1
│   ├── installer/               # Inno Setup scripts (student + faculty)
│   └── faculty/                 # server_launcher.py, env template, launcher tests, README
├── docs/architecture.md
├── docs/kare-ulm-design.md      # approved architecture and phased product design
├── .gitignore
└── README.md
```

---

## 4. Features implemented

### Authentication and RBAC
- Password hashing with **Argon2id** (`argon2-cffi`); legacy PBKDF2-HMAC-SHA256 hashes from earlier databases are verified and transparently rehashed to Argon2id on successful login.
- **Opaque, expiring, revocable bearer sessions** (`secrets.token_urlsafe(32)`): only the SHA-256 token hash is stored in `auth_sessions`; logout, password changes, role changes and deactivation revoke sessions.
- **Login rate limiting:** configurable failed-attempt threshold/window/lockout (`LOGIN_MAX_ATTEMPTS=5`, `LOGIN_WINDOW_SECONDS=900`, `LOGIN_LOCKOUT_SECONDS=900`), returning HTTP `429` with `Retry-After` and audit logging.
- Roles: `admin`, `faculty`, `student`, enforced server-side by RBAC dependencies.
- `POST /api/auth/login` and `POST /api/v1/auth/login` accept both JSON `{username, password}` and OAuth2 form-encoded payloads; `/api/v1/auth/me` and `/api/v1/auth/logout` are available.
- Admin-only user management (`/api/auth/users` and `/api/v1/auth/users`); admin/faculty device approval and revocation; admin-only audit logs and backups; admin/faculty academic reads and reports; academic and operations writes are admin-only (session/allocation/attendance/exam/maintenance operations allow admin/faculty as implemented in the operations API). See route dependencies for exact role checks.
- Admin/faculty can read persistent installation identity and settings from `GET /api/v1/installation`.
- Failed logins, rate-limit events, logout and actions are audit logged.
- First admin is created locally with `bootstrap_admin.py`; there are no default credentials.

### Product foundation (approved design Phase 1)
- KARE ULM branding and official KARE logo are fixed across the dashboard.
- **About** in the sidebar opens a private pop-up containing the product/version and the copyright/ownership notice for **Srinath Vatchavari Venkateshan**; the notice does not appear on the login page, dashboard or other pages.
- **Help** page covers **Update & Maintenance**, **Renew Software** and **Support Contact** (**Srinath Vatchavari Venkateshan**).
- The foundation tables (`auth_sessions`, `login_attempts`, `installation_records`, `application_settings`) are created by Alembic migration `0005_foundation_phase1`.

### Academic management and students
- CRUD APIs and dashboard pages for departments, academic years, semesters, class sections, subjects, practicals, faculty assignments, and timetable entries.
- Validation of references, unique codes, and timetable time ranges.
- Deletes are soft deactivations (`is_active = false`); historical rows are retained.
- Student list/detail and CSV/XLSX import. Import validates rows, creates/updates students, creates active enrollment records, and returns per-row errors without embedding student data in source.

### Devices, sessions, allocation, attendance, exams, maintenance
- Student client enrollment + admin/faculty approval/revocation (`/api/admin/devices`). Revoked or unapproved devices are rejected by client APIs.
- Heartbeat updates device `last_seen_at`, writes audit records, and broadcasts `device_update` over `/ws/lab-status`.
- Sessions: create, list, start, complete, enroll students. Only one active normal session per lab; completing a session releases allocations and frees computers.
- Allocation: automatic (next unallocated enrolled student to first available computer) or manual; release; active allocation required for attendance.
- Attendance: faculty manual marking and client self-marking; backend validates active session, approved device, student allocation/computer, and stores device ID.
- Examination Mode: separate exam sessions, roster with optional seat labels, exam allocations, exam attendance; ending an exam releases allocations. Exam state is separate from normal practical sessions.
- Maintenance: open issue puts computer in `maintenance` status (not allocatable); resolving restores `available`.
- Monitoring overview counters used by the dashboard.

### Reports, audit, backups
- `GET /api/reports/attendance.csv`, `/api/reports/attendance.pdf` (branded, optional `session_id` filter), `/api/reports/devices.xlsx` (Devices + Computers sheets).
- `GET /api/admin/audit-logs` (admin only, limit up to 1000).
- Backups (admin only): create consistent SQLite online backup, list, download, validate/stage restore as `.restore-pending`. Live DB is never overwritten while running.

---

## 5. Setup and run locally

### Prerequisites
- Python 3.12+
- Node.js 18+ and npm
- No Docker required

### A) Backend

```bash
cd backend

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install -r requirements.txt

cp .env.example .env               # set a strong SECRET_KEY for anything beyond local testing

# Optional: apply migrations explicitly
alembic upgrade head

# Create the first local admin (interactive; nothing is prefilled)
python bootstrap_admin.py

# Or non-interactive via environment variables:
# KARE_ULM_ADMIN_USERNAME=... KARE_ULM_ADMIN_PASSWORD='...' python bootstrap_admin.py

uvicorn app.main:app --host 127.0.0.1 --port 8000
```

For other PCs on the LAN to reach the server, bind `--host 0.0.0.0` (or set `API_HOST=0.0.0.0`) and allow inbound TCP `8000` in the local firewall.

Health check: `http://127.0.0.1:8000/api/health`

> Note: App startup also calls `Base.metadata.create_all()` and seeds the configured default lab and roles for local convenience. Alembic migrations are included for managed schema upgrades.

### B) Faculty dashboard (development)

```bash
cd faculty-dashboard
npm install
npm run dev
```

Open `http://localhost:5173` (or `http://127.0.0.1:5173`). Vite proxies `/api` and `/ws` to `http://127.0.0.1:8000`. Sign in with the admin account you created.

Production build:

```bash
npm run build     # outputs dist/
```

### C) Student client (development)

```bash
cd student-client
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python3 -m student_client --server http://127.0.0.1:8000 --check
python3 -m student_client
```

End-user installation, Windows setup, and troubleshooting are in `student-client/README.md`. Windows packaging instructions are in `deployment/windows/README.md` and `deployment/windows/faculty/README.md`.

---

## 6. Windows packaging

### Faculty backend + dashboard
On a Windows build machine (Python 3.12+, Node.js 20+, optionally Inno Setup 6):

```powershell
# Normal semester build:
.\deployment\windows\build-faculty-server.ps1

# Stamped semester build (recommended: one build per semester):
.\deployment\windows\build-faculty-server.ps1 -BuildId "2027-S1" -SemesterStart "2027-01-05"
```

Outputs `deployment\windows\output\KARE ULM Faculty Server.exe` and, when Inno Setup is available, `KARE-ULM-Faculty-Server-Setup.exe`. The installed app:
- stores data in `%APPDATA%\KARE ULM\Faculty Server\` (including `semester_archives\` for finished semesters),
- generates a random `SECRET_KEY` on first run,
- serves the API, built dashboard PWA and service worker from one origin — **no npm or pip is needed on the faculty PC**,
- adds a Windows Firewall rule for inbound TCP `8000`,
- **starts automatically when the PC turns on** (installer registers the `KARE ULM Faculty Server` scheduled task at logon + startup with restart-on-failure; `Install-KARE-ULM-Autostart.ps1` can be re-run any time; single-instance lock + supervisor restart loop in the launcher),
- opens/installs as the local PWA dashboard at `http://127.0.0.1:8000/` (desktop/Start-Menu “KARE ULM Dashboard” shortcuts; browser offers *Install app*).

Double-click `Start-KARE-ULM.bat` any time to start it manually. On Linux, use `scripts/start-kare-ulm-linux.sh` (start now) or `deployment/linux/install-autostart.sh` (systemd user service, auto-start on login).

### Student client
```powershell
.\deployment\windows\build-student-client.ps1
```

Outputs `student-client\dist\KARE ULM Student Client.exe` and optionally `KARE-ULM-Student-Client-Setup.exe`.

**Windows binaries cannot be cross-built on Linux.** These scripts are sources to run on Windows; they are not prebuilt `.exe` files in this repository.

---

## 7. Tests and verification

```bash
# Backend (last local result: 42 passed, 1 skipped, 1 dependency deprecation warning)
cd backend
PYTHONPATH=.:.deps python3 -m pytest -q

# Student client (last local result: 14 passed)
cd student-client
QT_QPA_PLATFORM=offscreen PYTHONPATH=src:.deps .deps/bin/pytest -q

# Faculty launcher/packaging helpers (last local result: 5 passed)
cd deployment/windows/faculty
PYTHONPATH=../../../backend:../../../backend/.deps python3 -m pytest -q tests

# Dashboard production build
cd faculty-dashboard
npm run build
```

With a normal virtualenv, use `PYTHONPATH=. pytest -q` for backend and `QT_QPA_PLATFORM=offscreen PYTHONPATH=src pytest -q` for the student client. Backend tests cover auth/RBAC, Argon2id/legacy rehash, opaque session revocation, login rate limiting, v1 health/installation, semester expiry lock (423), verified archive (backup integrity, manifest checksums, no password hashes), archive-and-reset, new-build rollover, PWA assets, device approval/revocation, academic/student import, sessions/allocation/attendance/exams/maintenance, monitoring overview, WebSocket authentication, reports (CSV/PDF/XLSX), and backup/staged restore. A route audit confirmed every `/api/...` path used by the dashboard and student client exists on the backend (100 routes).

---

## 8. API overview

Public/client endpoints:
- `GET /api/v1/health` — Phase 1 health response including `api_version`, `installation_id` and database status
- `GET /api/health`
- `GET /api/client/config` — branding, lab identity, feature flags, no secrets
- `POST /api/client/devices/enroll`
- `GET /api/client/devices/{device_id}`
- `POST /api/client/devices/{device_id}/heartbeat`
- `GET /api/client/me/session?device_id=...`
- `POST /api/client/attendance`

Authenticated staff endpoints:
- `/api/v1/auth/*` (login, logout, me, admin-only users)
- `/api/v1/installation` (admin/faculty installation identity and application settings)
- `/api/v1/semester/status` (public countdown/lock status), `/api/v1/semester` (admin/faculty), `POST /api/v1/semester/archive`, `GET /api/v1/semester/archives`, `POST /api/v1/semester/archive-and-reset` (admin only)
- `/api/auth/*` (legacy compatibility: login, logout, me, users)
- `/api/admin/*` (devices approve/revoke/list, audit logs)
- `/api/academic/*` (departments, academic-years, semesters, class-sections, subjects, practicals, faculty-assignments, timetable)
- `/api/students` + `/api/students/import` + `/api/students/{id}`
- `/api/operations/*` (computers, sessions, students, allocate, release, attendance, exams, roster, exam allocations/attendance, maintenance, monitoring overview)
- `/api/reports/*` (CSV/PDF/XLSX downloads)
- `/api/backups/*` (list/create/download/stage-restore)
- `WS /ws/lab-status?token=<admin-or-faculty-token>`

---

## 9. Configuration

Backend environment variables (`.env`; see `backend/.env.example`):

- `APP_NAME`, `APP_ENV`, `PRODUCT_VERSION` (default `0.1.0`)
- `INSTITUTION_NAME`, `FORMER_INSTITUTION_NAME`, `SYSTEM_NAME`, `SHORT_NAME`, `SERVICE_NAME`
- `LAB_ID`, `LAB_NAME`
- `API_HOST`, `API_PORT`
- `DATABASE_URL` (SQLite path, relative to the server working directory)
- `SECRET_KEY` (must be changed for real deployments; the packaged faculty server generates one automatically)
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `LOGIN_MAX_ATTEMPTS`, `LOGIN_WINDOW_SECONDS`, `LOGIN_LOCKOUT_SECONDS`
- `SINGLE_ADMIN_MODE` (`true` on packaged lab installs: exactly one administrator account, created by `Setup-Admin.ps1`)
- `PRODUCT_BUILD_ID`, `SEMESTER_START_AT`, `SEMESTER_EXPIRES_AT` (stamped per semester build; empty = start the 6-month window on first run)
- `ARCHIVE_DIR` (local folder for finished-semester archives, default `./semester_archives`)
- `KARE_ULM_DASHBOARD_DIR` (override the built PWA dashboard location; default auto-detected)
- `CORS_ORIGINS`
- `BACKUP_DIR`
- `HEARTBEAT_TIMEOUT_SECONDS`
- `STUDENT_ENROLLMENT_CODE` (optional; empty allows any student PC on the LAN to enroll)
- `CLIENT_POLL_INTERVAL_SECONDS`

Student-client overrides:
- `KARE_ULM_SERVER_URL` — prefill server on first launch
- `KARE_ULM_STUDENT_CONFIG` — use a different local config path

No hardcoded credentials or fixed lab IPs in source.

---

## 10. Security, data retention, and known limitations

### Security principles implemented
- SQLite DB stays on the faculty computer; student clients use only HTTP APIs.
- Backend enforces authentication and role checks on protected routes; frontend hides admin-only navigation as a convenience.
- Passwords stored only as Argon2id hashes; legacy PBKDF2 hashes are upgraded on successful login.
- Opaque bearer sessions are stored server-side only as SHA-256 token hashes and can be revoked by logout, password/role change or deactivation.
- Login rate limiting returns `429` with `Retry-After` after repeated failures.
- Copyright/ownership notice is shown only in the About pop-up opened by explicit click; it is not exposed on login/dashboard/other pages.
- No secrets committed; packaged faculty server generates a random `SECRET_KEY`.
- Device approval/revocation enforced by the backend for client APIs.
- WebSocket live-status connections require a valid admin/faculty bearer token.
- Audit logging for logins, rate limits, logout, user/device/academic/operations actions, reports/backup events.
- LAN/offline only; no external calls.

### Data retention
- Academic records and master data are deactivated rather than hard-deleted.
- Sessions, allocations, attendance, exam, maintenance, device, and audit history are retained.
- Backups are local SQLite snapshots.
- **Semester archives:** at the end of a 6-month semester build the finished semester is archived to `ARCHIVE_DIR/semester-<end>-<cycle>-<timestamp>/` (verified `database-backup.db`, `students.csv`, `attendance.csv`, `users.csv` without password hashes, `computers.csv`, `sessions.csv`, `audit_logs.csv`, `devices_and_computers.xlsx`, `manifest.json` with SHA-256 checksums and row counts) **before** the active dashboard resets to a fresh semester. If archiving fails, the reset aborts and the old data stays intact.

### Backup restore (staged, applied at restart)
1. In **Settings & Backups**, click **Prepare restore** for a backup. This validates it and stages `<database name>.restore-pending` next to the live database. Live data is not changed yet.
2. Click **Apply staged restore & restart** (administrator). The server restarts under its supervisor; before serving again the launcher verifies the staged file, moves the current database (`-wal`/`-shm` included) aside as `.pre-restore-<timestamp>` copies, installs the restored database, and starts. Invalid staged files are rejected to `.restore-rejected-<timestamp>` with the live database untouched.
3. Sign in again and verify your data. Manual stopped-server file replacement (previous procedure) still works as a fallback.

### Known limitations
- Roadmap items now implemented include the vendor Ed25519 licence manager, student registration-number login, Windows kiosk decision/module layer, expanded reports/imports and semester management. Physical lab checks (multi-PC LAN, Education/Enterprise kiosk activation) remain hardware verifications — see `docs/qa-acceptance.md`.
- Windows `.exe` installers, auto-start scheduled-task registration and kiosk behavior must be built and tested on Windows with the provided scripts; they are not built or verified as binaries here.
- Student client examination mode shows the current exam/seat and marks exam attendance (faculty still creates and controls exams from the dashboard).
- Local HTTPS is optional (Admin → Turn on HTTPS → restart faculty server; packaged launcher serves HTTPS with the generated certificate, fingerprint printed at startup). Student PCs pin the downloaded certificate file in client setup. Default remains plain HTTP on the trusted lab LAN.
- Dashboard live WebSocket currently broadcasts device heartbeat updates; other counters refresh via 15-second polling or page refresh.
- Student management is import/list/detail plus dashboard edit/deactivate (soft deactivate; history retained).
- No dashboard password-reset endpoint; use `bootstrap_admin.py` locally to reset/create an admin.
- Reports are attendance CSV/PDF and devices/computers XLSX; no additional report templates yet.

---

## 11. Roadmap status

### Approved product roadmap (`docs/kare-ulm-design.md`)
- Phase 1 — Foundation ✅ implemented and verified locally on Linux (branding, private About pop-up, Help page, `/api/v1` skeleton, Argon2id auth, opaque sessions, login rate limiting, RBAC, installation/settings migration, backend tests, dashboard build, live browser smoke test)
- Semester lifecycle + always-on PWA ✅ implemented and verified locally (6-month build expiry lock, full countdown, auto-archive to local folder with verified backup/exports/manifest, one-click or new-build archive-and-reset, backend-served installable PWA, Windows/Linux auto-start scripts; Windows binaries/tasks still need a Windows machine)
- Single administrator + IST-only + admin sheets ✅ implemented and verified locally (one-setup-admin rule, IST display everywhere incl. reports/archives/student client, downloadable faculty/student Excel sheets with one-click latest-sheet upload, simple non-technical faculty UI, admin route guards)
- Humanized UI + never-blank PWA + admin resets ✅ implemented and verified locally (grouped menu, IST greeting, fitted KARE logo/crest icons, sign-out always lands on login, network-first SW with offline fallback page and auto-recovery on localhost, Admin-page PWA/software reset + supervisor server restart, auto-show dashboard at faculty logon)
- Windows kiosk (Phase 5) ✅ decision logic + PowerShell module implemented and CI-verified on Windows (run #10 success: edition→mode planning, AppLocker generation, guarded Shell Launcher opt-in with rollback, supervised `--kiosk` fallback; real Education/Enterprise VM enforcement check still required — see `deployment/windows/kiosk/README.md`)
- Timetable, reports & exports (Phase 6) ✅ implemented (idempotent timetable session generation, timetable CSV/XLSX import, attendance analytics with actual-vs-missing (never inferred), date/class/subject/session/student-filtered CSV/PDF/XLSX reports, single-student PDF, students XLSX; Reports + Sessions pages updated)
- Semester management (Phase 7) ✅ implemented (one active semester per academic year, idempotent rollover copying classes/assignments/enrollments/timetable with source history preserved, semester package export/import round-trip with new-year overrides; Admin-page semester tools)
- Vendor licensing (Phase 8 remainder) ✅ implemented (vendor-only Ed25519 CLI in `vendor/` — private key never in repo; backend public-key verification, offline `.ulic` import bound to installation/lab with computer limit, grace days, clock-rollback guard, Admin licence card)
- First-run wizard (Phase 9) ✅ implemented (fresh installs detect zero administrators and show create-administrator setup in the dashboard — sole admin, optional vendor licence public key; verified live on a fresh database)
- QA & acceptance (Phase 10) ✅ executed — evidence matrix in `docs/qa-acceptance.md` (suites 64+14+12 green, live 40/40 acceptance E2E incl. restart recovery, expiry lock/auto-archive, licence unlock, upgrade-path preservation; Windows CI through run #16+ green). Physical multi-PC LAN and Education/Enterprise kiosk activation remain lab-hardware checks.
- Phases 2–10 — ⏳ pending (faculty portal/academic expansion, student records/imports/student app core, LAN monitoring/sessions/events, Windows kiosk, timetable/reports/exports, semester management, vendor licence manager, installation/deployment, QA/acceptance)
- Open decisions in `docs/kare-ulm-design.md` (owner-name spelling, copyright year behavior, support email/phone, initial student password, Windows Pro kiosk fallback, licence computer-limit policy, existing data migration details) remain to be confirmed before those phases.

### Earlier module baseline (kept and extended)
- Authentication and RBAC, academic management, student records/import, device enrollment, monitoring, sessions, allocation, attendance, examination mode, maintenance, reports, backups, Windows packaging sources ✅ (source + automated tests; binaries/kiosk need Windows verification)
