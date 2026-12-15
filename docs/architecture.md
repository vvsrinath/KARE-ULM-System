# KARE ULM - Architecture (Phases 1 + 4 foundation)

## Official name

**Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM)**, shortened in the UI to **KARE ULM**.

The KARE logo is used in the faculty dashboard (sidebar, header, every placeholder page, footer, browser tab/favicon) and in the installable PySide6 student client (window icon, setup dialog, main window).

## Overview

- Each laboratory is independent.
- Faculty computer runs: FastAPI backend, SQLite DB, faculty dashboard, monitoring (later).
- Student computers run an installable PySide6 client and communicate via LAN HTTP APIs (WebSockets planned later).
- Student clients never access SQLite directly.
- No fixed lab IP is compiled into the student client: the user enters the faculty PC name/IP on first launch, with optional env override.

## Components

### Backend
- FastAPI + SQLAlchemy 2.0 + Alembic + SQLite (WAL, foreign keys).
- Health endpoint: `GET /api/health`.
- Student client config endpoint: `GET /api/client/config` (public branding/lab identity/feature flags, no secrets).
- Device endpoints: enroll, status, heartbeat.
- `StudentDevice` table with device ID, lab ID, status, enrollment time, last seen time.
- Enrollment writes an `AuditLog` row. Optional shared enrollment code is enforced by the backend and never stored in the client.

### Faculty dashboard
- React + TypeScript + Vite + Tailwind.
- Shows real backend health only; other modules are marked planned.

### Student client
- PySide6 desktop app, packaged by PyInstaller into `KARE ULM Student Client.exe`.
- Inno Setup script creates a normal Next/Next per-user installer.
- Config stored in OS app-data folder (not next to the executable).
- First-run server setup tests `/api/health` and `/api/client/config` before saving.
- Main window polls health/config, shows device ID and enrollment status, and can enroll/heartbeat.
- CLI: `--server`, `--check`, `--config`, `--reset-config`, `--version`.

### Tests
- pytest for backend (health, branding, client API, enrollment code, audit).
- pytest for student client (config, identity, API client with MockTransport, headless UI smoke).

## Data flow

```text
Student Client -> LAN API -> FastAPI Service -> SQLAlchemy -> SQLite (local file)
Student Client -> GET /api/health + GET /api/client/config -> real status/branding
Student Client -> POST /api/client/devices/enroll -> AuditLog + student_devices
Faculty Dashboard -> /api (Vite proxy in dev) -> FastAPI
```

The `/api/health` and `/api/client/config` responses include the official software, institution, former institution, and system names so both UIs display real backend branding rather than hardcoded labels.

## Packaging flow (Windows)

```text
build-student-client.ps1
  -> venv + PySide6/httpx/PyInstaller/Pillow
  -> KARE logo converted to square .ico
  -> student-client/dist/KARE ULM Student Client.exe
  -> (optional) Inno Setup -> deployment/windows/output/KARE-ULM-Student-Client-Setup.exe
```

## Next phases

Add auth/RBAC, academic master data, student import, faculty-side device approval/revocation UI, live monitoring/WebSockets, sessions, allocations, attendance, exams, maintenance, reports, backups, and faculty-side Windows packaging.
