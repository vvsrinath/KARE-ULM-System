# KARE ULM - Architecture

## Official name

**Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM)**, shortened in the UI to **KARE ULM**.

The KARE logo is used in the faculty dashboard (sidebar, header, login page, footer, browser tab/favicon), backend branding responses, and the installable PySide6 student client.

## Overview

- Each laboratory is independent: the faculty computer runs the local backend, SQLite database, dashboard, and monitoring endpoint.
- Student computers run an installable PySide6 client and communicate only over the lab LAN via HTTP APIs.
- Student clients never access SQLite directly.
- No fixed lab IP is compiled into the student client: the user enters the faculty PC name/IP on first launch (or the packaged faculty installer/launcher serves on port 8000 with a firewall rule).
- Offline/LAN-only: no cloud, external APIs, paid services, or central university server.

## Components

### Backend (`backend/app`)
- FastAPI + SQLAlchemy 2.0 + Alembic + SQLite (WAL, foreign keys, timestamps).
- Startup lifespan creates missing tables, seeds the default lab/roles (no credentials or student data), and registers all routers.
- **Auth/RBAC** (`security/auth.py`, `services/auth_service.py`, `api/auth.py`):
  - stdlib PBKDF2-HMAC-SHA256 password hashing,
  - HMAC-SHA256 signed expiring tokens using `SECRET_KEY`,
  - roles `admin`, `faculty`, `student`,
  - JSON and OAuth2 form login support,
  - admin-only user management; no default accounts.
- **Admin/device APIs** (`api/admin.py`, `services/device_admin_service.py`):
  - list devices, approve/revoke (admin/faculty), audit logs (admin only).
- **Academic APIs** (`api/academic.py`, `services/academic_service.py`):
  - departments, academic years, semesters, class sections, subjects, practicals, faculty assignments, timetable;
  - reads for admin/faculty, writes for admin; delete = soft deactivate.
- **Students** (`api/students.py`, `services/student_service.py`):
  - list/detail plus CSV/XLSX import with validation and StudentEnrollment records.
- **Operations** (`api/operations.py`, services `session_service`, `allocation_service`, `attendance_service`, `exam_service`, `maintenance_service`):
  - computers inventory and status,
  - practical sessions (one active normal session per lab; start/complete; enrolled students),
  - allocations (auto/manual/release; completion releases allocations),
  - attendance (active allocation required),
  - examination mode (separate exam sessions, roster, exam allocations, exam attendance),
  - maintenance records (computer status `maintenance` while open),
  - monitoring overview counters.
- **Student client APIs** (`api/client.py`, `api/client_operations.py`, `services/device_service.py`, `services/client_operations_service.py`):
  - public config with branding, lab identity, and feature flags (`health`, `device_enrollment`, `sessions`, `pc_allocation`, `attendance`, `examination_mode: true`),
  - enrollment, status, heartbeat, current session/allocation/attendance, client attendance marking,
  - rejected for revoked/unapproved devices.
- **Monitoring** (`api/monitoring.py`, `monitoring/manager.py`):
  - authenticated WebSocket `/ws/lab-status?token=...` (admin/faculty token),
  - heartbeat broadcasts `device_update` messages; dashboard also polls as fallback.
- **Reports** (`api/reports.py`, `services/report_service.py`): attendance CSV/PDF, devices/computers XLSX.
- **Backups** (`api/backups.py`, `services/backup_service.py`): SQLite online backup API, download, integrity check, staged `.restore-pending` restore (never overwrites live DB while server runs).
- **Admin bootstrap** (`backend/bootstrap_admin.py`): interactive or env-driven admin create/reset with no hardcoded credentials.

### Faculty dashboard (`faculty-dashboard`)
- React + TypeScript + Vite + Tailwind.
- Login page with real `/api/auth/login`; token stored locally and attached to requests; 401 on non-login routes clears token and redirects to login.
- Protected layout with role-aware navigation (admin-only Faculty & Users, Audit Logs, Settings & Backups).
- Pages: Dashboard (real `/api/health` + `/api/operations/monitoring/overview`), Sessions, PC Allocation, Attendance, Examination Mode, Students (CSV/XLSX import), Faculty & Users, Departments, Academic Years, Semesters, Classes & Sections, Subjects, Practicals, Faculty Assignments, Timetable, Computer Management (computers + device approvals/revocations + WebSocket live events), Maintenance, Reports (downloads with bearer token), Audit Logs, Settings & Backups.
- Vite dev server proxies `/api` and `/ws` to `127.0.0.1:8000`.
- Packaged faculty launcher serves the built `dist/` from the same origin as the API (root static files like `/kare-logo.png`, SPA fallback for client routes, JSON 404 for unknown `/api` paths).

### Student client (`student-client`)
- PySide6 desktop app, packaged by PyInstaller into `KARE ULM Student Client.exe`.
- Inno Setup script creates a per-user Next/Next installer.
- Config stored in OS app-data folder (server URL, device ID, device name, lab ID, poll interval, app version); never stores passwords or enrollment codes.
- First-run setup tests `/api/health` and `/api/client/config` before saving.
- Main window shows connection, enrollment, current active session, allocated PC, attendance status; can enroll/heartbeat and mark attendance when faculty have an active session/allocation.
- Examination Mode is shown in the student client (current exam, seat, exam attendance) when faculty start an exam.
- CLI: `--server`, `--check`, `--config`, `--reset-config`, `--version`.

### Windows packaging (`deployment/windows`)
- Student: `build-student-client.ps1` + Inno Setup script.
- Faculty: `build-faculty-server.ps1`, `installer/kare-ulm-faculty.iss`, `faculty/server_launcher.py`, env template, README and tests.
- Faculty package is an installed, manually started console server (not a Windows service), stores data in `%APPDATA%\KARE ULM\Faculty Server\`, generates a random `SECRET_KEY`, creates a firewall rule for TCP `8000`, and serves API+dashboard together.
- Windows binaries must be built on Windows; scripts/sources are committed.

### Tests
- Backend pytest: auth/RBAC, device approval/revocation, academic/student imports, operations (sessions/allocation/attendance/exams/maintenance), monitoring overview, WebSocket auth, reports CSV/PDF/XLSX, backups/staged restore, client APIs.
- Student client pytest: config, device identity, API client, headless UI smoke including session/allocation/attendance rendering.
- Launcher pytest: env generation, parser flags, packaged dashboard/static/API serving.
- Alembic migration chain verified against a temporary SQLite database.

## Data flow

```text
Student Client -> LAN HTTP API -> FastAPI -> Service layer -> SQLAlchemy -> SQLite (local file)
Student Client -> /api/client/config, /api/client/me/session, /api/client/attendance
Faculty Dashboard -> /api (Vite proxy in dev; same origin when packaged) -> FastAPI
Faculty Dashboard -> WS /ws/lab-status?token=... -> Monitoring manager (broadcast on heartbeat)
Faculty Dashboard -> /api/reports/*, /api/backups/* (local downloads)
```

The `/api/health`, `/api/client/config`, `/api/auth/login`, and dashboard responses expose official KARE/KLU/ULM branding from backend constants.

## Data and retention model

- Academic and master records use `is_active` flags; deletes deactivate and retain history.
- Sessions, session students, allocations, attendance, exam sessions/rosters/allocations/attendance, maintenance, backups metadata, devices, and audit logs are append/update only by design.
- IDs and timestamps are stored on core tables; audit actions include actor ID and details.

## Known limitations

- Windows `.exe`/installers cannot be cross-built on Linux; verify the build scripts on Windows.
- Plain HTTP on trusted lab LAN; no HTTPS/TLS setup included.
- Backup restore staging requires manual application while the server is stopped.
- Student client examination mode remains disabled.
- Live WebSocket broadcast currently covers heartbeat `device_update` events; other overview counters refresh via dashboard polling.
