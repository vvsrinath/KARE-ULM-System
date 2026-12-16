# KARE ULM

**Official software name:** Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM).

Short name used in the interface: **KARE ULM**. The KARE logo is used in the faculty dashboard (sidebar, header, login page, dashboard, footer, browser title/favicon), the backend branding responses, the installable PySide6 student client, and the Windows installer/build assets.

KARE ULM is an **offline, LAN-only** university computer laboratory management system.

Each laboratory is independent: the faculty computer in that lab runs the FastAPI backend, hosts the local SQLite database, serves the React faculty dashboard, and communicates with student desktop clients over the same LAN. There is no cloud, internet dependency, paid service, Docker requirement, or university-wide central server. Student PCs never access the SQLite database directly — only the backend reads/writes it.

---

## 1. Current status

All planned application modules are implemented in source and covered by automated tests:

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
- Faculty Windows packaging sources (PyInstaller + Inno Setup script, manually started server app, firewall rule for TCP `8000`)
- Student Windows packaging sources (PyInstaller + Inno Setup script)

**Honest limitations (details in section 10):**

- Windows `.exe`/installer binaries cannot be built on Linux. The build scripts and installer sources are committed and tested at the launcher level, but the actual Windows binaries must be built on Windows.
- The student client displays sessions, allocation and attendance and can mark attendance. **Examination Mode is not enabled in the student client** (`features.examination_mode = false`); exam mode is managed from the faculty dashboard.
- The packaged faculty server runs HTTP on the lab LAN; no HTTPS/TLS certificate setup is included yet.
- Backup restore is intentionally staged as `<database>.restore-pending`; it never overwrites the live database while the server is running. Applying it is a manual, server-stopped step.
- Student records are managed by CSV/XLSX import and viewing (list/detail); there is no per-student edit/delete form in the dashboard yet.
- Password reset for other users is done locally with `bootstrap_admin.py`; there is no dashboard password-reset endpoint.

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
- **SQLAlchemy 2.0** ORM + **Alembic** migrations (`0001_initial_foundation` → `0002_student_devices` → `0003_academic_students` → `0004_operations`).
- **Python 3.12+ / FastAPI / Uvicorn / Pydantic**
- **React + TypeScript + Vite + Tailwind** faculty dashboard
- **PySide6 + httpx** student desktop client
- **openpyxl / reportlab** for XLSX/PDF reports

---

## 3. Repository structure

```text
kare-ulm/
├── backend/                     # FastAPI backend
│   ├── app/
│   │   ├── api/                 # auth, admin, academic, students, operations, client, reports, backups, monitoring, health
│   │   ├── core/                # settings and official branding constants
│   │   ├── models/              # SQLAlchemy models (academic, operations, devices, users, system)
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── services/            # business logic, audit logging, reports, backups
│   │   ├── security/            # PBKDF2 password hashing, HMAC-signed tokens, RBAC dependencies
│   │   ├── database/            # engine/session/Base, default lab seeding
│   │   ├── monitoring/          # WebSocket broadcast manager
│   │   └── main.py              # FastAPI app entry and router wiring
│   ├── migrations/versions/     # Alembic migrations 0001–0004
│   ├── tests/                   # pytest tests (24 passing)
│   ├── bootstrap_admin.py       # interactive/env-driven first admin creation (no default credentials)
│   ├── .env.example
│   └── requirements.txt
├── faculty-dashboard/           # React + TS + Vite + Tailwind dashboard
│   ├── public/kare-logo.png
│   ├── src/
│   │   ├── branding.ts
│   │   ├── context/AuthContext.tsx
│   │   ├── components/          # Brand, DataTable, CrudPage, FormFields, StatusBadge, etc.
│   │   ├── pages/               # Login, Dashboard, Sessions, PC Allocation, Attendance, Exam Mode,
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
├── .gitignore
└── README.md
```

---

## 4. Features implemented

### Authentication and RBAC
- Password hashing with stdlib PBKDF2-HMAC-SHA256 (random per-password salt, 200,000 iterations).
- HMAC-SHA256 signed, expiring bearer tokens using `SECRET_KEY`; no third-party JWT dependency.
- Roles: `admin`, `faculty`, `student`.
- `POST /api/auth/login` accepts both JSON `{username, password}` and OAuth2 form-encoded payloads.
- Admin-only user management (`/api/auth/users`); admin/faculty device approval and revocation; admin-only audit logs and backups; admin/faculty academic reads and reports; academic and operations writes are admin-only (session/allocation/attendance/exam/maintenance operations allow admin/faculty as implemented in the operations API). See route dependencies for exact role checks.
- Failed logins and actions are audit logged.
- First admin is created locally with `bootstrap_admin.py`; there are no default credentials.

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
.\deployment\windows\build-faculty-server.ps1
```

Outputs `deployment\windows\output\KARE ULM Faculty Server.exe` and, when Inno Setup is available, `KARE-ULM-Faculty-Server-Setup.exe`. The installed app:
- stores data in `%APPDATA%\KARE ULM\Faculty Server\`,
- generates a random `SECRET_KEY` on first run,
- serves the API and built dashboard from one origin,
- adds a Windows Firewall rule for inbound TCP `8000`,
- is a manually started console server with optional login-startup shortcut (not a Windows service).

### Student client
```powershell
.\deployment\windows\build-student-client.ps1
```

Outputs `student-client\dist\KARE ULM Student Client.exe` and optionally `KARE-ULM-Student-Client-Setup.exe`.

**Windows binaries cannot be cross-built on Linux.** These scripts are sources to run on Windows; they are not prebuilt `.exe` files in this repository.

---

## 7. Tests and verification

```bash
# Backend (last local result: 24 passed, 1 dependency deprecation warning)
cd backend
PYTHONPATH=.:.deps .deps/bin/pytest -q

# Student client (last local result: 14 passed)
cd student-client
QT_QPA_PLATFORM=offscreen PYTHONPATH=src:.deps .deps/bin/pytest -q

# Faculty launcher/packaging helpers (last local result: 5 passed)
cd deployment/windows/faculty
PYTHONPATH=../../../backend:../../../backend/.deps ../../../backend/.deps/bin/pytest -q tests

# Dashboard production build
cd faculty-dashboard
npm run build
```

With a normal virtualenv, use `PYTHONPATH=. pytest -q` for backend and `QT_QPA_PLATFORM=offscreen PYTHONPATH=src pytest -q` for the student client. Backend tests cover auth/RBAC, device approval/revocation, academic/student import, sessions/allocation/attendance/exams/maintenance, monitoring overview, WebSocket authentication, reports (CSV/PDF/XLSX), and backup/staged restore.

---

## 8. API overview

Public/client endpoints:
- `GET /api/health`
- `GET /api/client/config` — branding, lab identity, feature flags, no secrets
- `POST /api/client/devices/enroll`
- `GET /api/client/devices/{device_id}`
- `POST /api/client/devices/{device_id}/heartbeat`
- `GET /api/client/me/session?device_id=...`
- `POST /api/client/attendance`

Authenticated staff endpoints:
- `/api/auth/*` (login, me, users)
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

- `APP_NAME`, `APP_ENV`
- `INSTITUTION_NAME`, `FORMER_INSTITUTION_NAME`, `SYSTEM_NAME`, `SHORT_NAME`, `SERVICE_NAME`
- `LAB_ID`, `LAB_NAME`
- `API_HOST`, `API_PORT`
- `DATABASE_URL` (SQLite path, relative to the server working directory)
- `SECRET_KEY` (must be changed for real deployments; the packaged faculty server generates one automatically)
- `ACCESS_TOKEN_EXPIRE_MINUTES`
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
- Passwords stored only as PBKDF2 hashes.
- No secrets committed; packaged faculty server generates a random `SECRET_KEY`.
- Device approval/revocation enforced by the backend for client APIs.
- WebSocket live-status connections require a valid admin/faculty bearer token.
- Audit logging for logins, user/device/academic/operations actions, reports/backup events.
- LAN/offline only; no external calls.

### Data retention
- Academic records and master data are deactivated rather than hard-deleted.
- Sessions, allocations, attendance, exam, maintenance, device, and audit history are retained.
- Backups are local SQLite snapshots.

### Backup restore (manual, server-stopped)
1. In **Settings & Backups**, click **Stage Restore** for a backup. This creates `<database name>.restore-pending` next to the live database and validates integrity.
2. Stop the KARE ULM faculty server completely.
3. Back up the current live database files (`.db`, `.db-wal`, `.db-shm`) somewhere safe.
4. Replace the live `.db` file with the `.restore-pending` file (rename it) and remove stale `-wal`/`-shm` files if present.
5. Restart the server and log in.

### Known limitations
- Windows `.exe` installers must be built on Windows with the provided scripts; they are not built or verified as binaries here.
- Student client examination mode is not implemented (`examination_mode: false`).
- Plain HTTP on the lab LAN; no HTTPS/TLS setup or certificate management yet.
- Dashboard live WebSocket currently broadcasts device heartbeat updates; other counters refresh via 15-second polling or page refresh.
- Student management is import/list/detail; no dashboard edit/delete form for individual students.
- No dashboard password-reset endpoint; use `bootstrap_admin.py` locally to reset/create an admin.
- Reports are attendance CSV/PDF and devices/computers XLSX; no additional report templates yet.

---

## 11. Roadmap status

- Phase 1 — Foundation ✅
- Phase 2 — Authentication and Academic Management ✅
- Phase 3 — Student Management ✅ (import/list/detail; see limitation)
- Phase 4 — Computer Enrollment / Student Client ✅
- Phase 5 — Monitoring ✅ (overview, heartbeat live updates, polling fallback)
- Phase 6 — Practical Sessions ✅
- Phase 7 — PC Allocation ✅
- Phase 8 — Attendance ✅
- Phase 9 — Examination Mode ✅ (faculty dashboard/backend; student client flag remains off)
- Phase 10 — Maintenance and Reports ✅
- Phase 11 — Security and Recovery ✅ (RBAC, audit, backups, staged restore)
- Phase 12 — Windows Deployment ✅ sources/scripts (binaries must be built on Windows)
