# KARE ULM

**Official software name:** Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM).

The short name used in the interface is **KARE ULM**. The KARE logo is applied in the faculty dashboard (sidebar, header, dashboard, every module placeholder page, footer, browser title/favicon), the backend API response, OpenAPI docs, the installable PySide6 student client, and this documentation.

KARE ULM is an offline, LAN-based university computer laboratory management system.

It is designed so that **each laboratory is independent**: the faculty computer in that lab runs the local backend, hosts the local SQLite database, serves the faculty dashboard, and communicates with student desktop clients over the same LAN. No cloud, no internet dependency, no university-wide central server.

> **Status:** Phase 1 (Foundation) completed. The Phase 4 student-client foundation is implemented and packagable for Windows. Authentication/RBAC, academic master data, sessions, allocation, attendance, exams, reports, backups, and faculty-side packaging are still planned and are not presented as finished.

---

## 1. What this project is

KARE ULM helps a university lab manage:
- Faculty/admin accounts and roles
- Students and semester enrollments (planned)
- Classes, sections, subjects, practicals, timetables (planned)
- Practical sessions (one active session per lab) (planned)
- Student-to-PC allocation (automatic/manual/replacement) (planned)
- Attendance (session-based, validated by backend) (planned)
- Computer inventory, enrollment, heartbeat, and monitoring (planned)
- Examination Mode (separate temporary roster/seating/attendance) (planned)
- Maintenance Mode and maintenance history (planned)
- Reports (PDF/CSV), audit logs, backups (planned)

All data stays local to the laboratory.

---

## 2. Architecture (Phase 1 decision)

### Independent lab architecture
- **Faculty computer = local server** (FastAPI + SQLite + dashboard + monitoring endpoint).
- **Student computers = PySide6 desktop clients** that talk to the local backend over LAN. The installable foundation now includes server setup, branding, enrollment, heartbeat, and status checks.
- **No direct DB access from student PCs.** Only backend reads/writes SQLite.
- **No hardcoded server IP in code.** Server host/port are configured via `.env`.

### Communication model
- HTTP JSON APIs (FastAPI)
- WebSockets planned for live status (Phase 5)
- Configurable server hostname/IP in local config

### Database model
- **SQLite** (single DB per lab) with:
  - WAL mode enabled
  - Foreign keys enforced
  - Timestamps on core tables
- **SQLAlchemy 2.0** ORM + **Alembic** migrations
- Repository/service-layer direction so PostgreSQL could be supported later without rewriting the app

### Why this stack
- **Python + FastAPI**: clear backend APIs, validation, easy local Windows deployment.
- **SQLite**: lightweight, offline, zero external DB server.
- **React + TypeScript + Vite + Tailwind**: maintainable faculty dashboard.
- **PySide6**: native Windows student desktop client (planned).

---

## 3. Repository structure

```text
kare-ulm/
├── backend/                  # FastAPI backend
│   ├── app/
│   │   ├── api/              # API routes (health now; modules later)
│   │   ├── core/             # config/settings and official branding constants
│   │   ├── models/           # SQLAlchemy models
│   │   ├── schemas/          # Pydantic schemas (Phase 2+)
│   │   ├── services/         # business logic (Phase 2+)
│   │   ├── repositories/     # DB access layer (Phase 2+)
│   │   ├── security/         # auth/permissions (Phase 2+)
│   │   ├── database/         # engine/session/Base
│   │   ├── monitoring/       # heartbeats/live status (Phase 5)
│   │   ├── reports/          # PDF/CSV reports (Phase 10)
│   │   ├── backups/          # backup/restore (Phase 11)
│   │   └── main.py           # FastAPI app entry
│   ├── migrations/           # Alembic migrations
│   │   └── versions/0001_initial_foundation.py
│   ├── tests/                # pytest tests
│   ├── .env.example
│   └── requirements.txt
├── faculty-dashboard/        # React + TS + Vite + Tailwind dashboard
│   ├── public/kare-logo.png   # supplied KARE logo (favicon + UI)
│   ├── src/
│   │   ├── branding.ts        # official KARE/KLU/ULM names
│   │   ├── pages/DashboardPage.tsx
│   │   ├── components/Brand.tsx
│   │   ├── layouts/
│   │   ├── services/
│   │   ├── hooks/
│   │   ├── types/
│   │   ├── routes/
│   │   ├── App.tsx
│   │   └── main.tsx
│   ├── package.json
│   └── vite.config.ts
├── student-client/           # Installable PySide6 student app (Phase 4 foundation)
│   ├── pyproject.toml + requirements*.txt + README.md
│   ├── src/student_client/   # branding, config, API client, CLI, PySide6 UI
│   │   └── ui/assets/kare-logo.png
│   └── tests/                # config, identity, API, UI smoke tests
├── deployment/windows/       # PyInstaller + Inno Setup scripts for student client
├── docs/                     # architecture/security/ops docs
├── .gitignore
└── README.md
```

---

## 4. Phase 1 completed (foundation)

### Implemented
- Project structure created (backend, faculty-dashboard, student-client, deployment, docs).
- FastAPI backend app (`backend/app/main.py`) with CORS and lifespan startup.
- SQLite + SQLAlchemy engine/session (`backend/app/database/session.py`).
- SQLite pragmas enabled on connect: `foreign_keys=ON`, `journal_mode=WAL`, `synchronous=NORMAL`.
- Initial SQLAlchemy models: `Lab`, `Role`, `User`, `SystemSetting`, `AuditLog`.
- Alembic configured (`backend/alembic.ini`, `backend/migrations/env.py`) and initial migration added (`0001_initial_foundation.py`).
- Health-check endpoint: `GET /api/health` (checks DB connectivity).
- Configuration management via env vars (`backend/app/core/config.py`, `.env.example`).
- Official KARE / former KLU / ULM branding with the supplied logo (`backend/app/core/branding.py`, `faculty-dashboard/public/kare-logo.png`, `faculty-dashboard/src/branding.ts`, `student-client/src/student_client/branding.py`).
- Basic faculty dashboard shell (sidebar, header, dashboard, every placeholder page, footer, favicon) that shows **real backend health** (no fake stats).
- Automated backend tests (pytest).

## 4b. Phase 4 student-client foundation completed (packagable)

### Implemented
- PySide6 student client package with `kare-ulm-student` CLI entry point.
- First-run server setup: user enters faculty PC name/IP and port; no hardcoded lab IP.
- Real backend checks against `/api/health` and `/api/client/config`.
- Stable local device ID, enrollment, heartbeat, and local config persistence (outside the app folder).
- Enrollment code support is driven by backend config; codes are never stored in the client.
- Client API endpoints in the backend with validation, audit logging for enrollment, and Alembic migration `0002_student_devices.py`.
- Windows build script (PyInstaller + generated KARE `.ico`) and Inno Setup installer script.
- End-user installation, setup, and troubleshooting instructions in `student-client/README.md`.
- Headless UI smoke test plus config/identity/API tests.

### Not implemented yet (by design, later phases)
- Login/RBAC enforcement and user management UI
- Student import/enrollment/academic structure
- Live monitoring/WebSockets and faculty-side device approval UI
- Sessions, allocation, attendance
- Examination mode, maintenance mode
- Reports, backups, faculty-side Windows packaging

---

## 5. Setup and run locally

### Prerequisites
- Python 3.12+
- Node.js 18+ and npm
- (No Docker required)

### A) Backend (FastAPI)

```bash
cd backend

# create venv (if python3-venv is available)
python3 -m venv .venv
source .venv/bin/activate   # Linux/macOS
# .venv\Scripts\activate    # Windows PowerShell

pip install --upgrade pip
pip install -r requirements.txt

# optional: copy env
cp .env.example .env

# run API
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health check:
- http://127.0.0.1:8000/api/health

### B) Database migrations (Alembic)

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
```

> Note: For local dev convenience, the app also calls `Base.metadata.create_all()` on startup. Production deployment should rely on Alembic migrations.

### C) Faculty dashboard (React)

```bash
cd faculty-dashboard
npm install
npm run dev
```

Dashboard:
- http://localhost:5173

The Vite dev server proxies `/api` to `http://127.0.0.1:8000` (see `faculty-dashboard/vite.config.ts`).

### D) Student client (development)

```bash
cd student-client
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

python3 -m student_client --server http://127.0.0.1:8000 --check
python3 -m student_client
```

For end users and installer/build instructions, see `student-client/README.md` and `deployment/windows/README.md`.

---

## 6. Run tests

Backend:

```bash
cd backend
source .venv/bin/activate
pytest -q
```

Student client:

```bash
cd student-client
source .venv/bin/activate
python -m pytest -q
```

### Test results (executed here)
- Backend: `9 passed, 1 warning`
  - health, branding, config, client config, enrollment, status, heartbeat, audit, validation, enrollment-code enforcement
- Student client: `12 passed`
  - config parsing/persistence, device identity, API client (success and error paths), headless PySide6 UI smoke

---

## 7. API (Phase 1)

### Health
- `GET /api/health` — returns official software/institution branding, service status, environment, lab id, and SQLite DB connectivity.

Example response:
```json
{
  "status": "ok",
  "service": "kare-ulm-api",
  "software_name": "Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM)",
  "short_name": "KARE ULM",
  "institution": "Kalasalingam Academy of Research and Education (KARE)",
  "former_institution": "formerly Kalasalingam University (KLU)",
  "system_name": "University Lab Monitoring and Management System (ULM)",
  "environment": "development",
  "lab_id": "lab-01",
  "database": { "connected": true, "engine": "sqlite" }
}
```

### Student client API
- `GET /api/client/config` — public branding, lab identity, enrollment-code requirement, and feature flags (no secrets).
- `POST /api/client/devices/enroll` — validates/upserts a student PC and writes an audit log.
- `GET /api/client/devices/{device_id}` — returns enrollment status.
- `POST /api/client/devices/{device_id}/heartbeat` — records `last_seen_at`.

All enrollment/heartbeat data stays in the lab-local SQLite database. Student PCs never touch the DB file.

---

## 8. Configuration

Backend config is loaded from environment variables / `.env` (see `backend/.env.example`):

- `APP_NAME`, `APP_ENV`
- `INSTITUTION_NAME`, `FORMER_INSTITUTION_NAME`, `SYSTEM_NAME`, `SHORT_NAME`, `SERVICE_NAME` (branding)
- `LAB_ID`, `LAB_NAME`
- `API_HOST`, `API_PORT`
- `DATABASE_URL` (SQLite)
- `SECRET_KEY` (change in production)
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `CORS_ORIGINS`
- `BACKUP_DIR`
- `HEARTBEAT_TIMEOUT_SECONDS`
- `STUDENT_ENROLLMENT_CODE` (optional; leave empty to let any student PC enroll on the LAN)
- `CLIENT_POLL_INTERVAL_SECONDS`

Student-client overrides:

- `KARE_ULM_SERVER_URL` — prefill server on first launch
- `KARE_ULM_STUDENT_CONFIG` — use a different local config path

Do not hardcode credentials or fixed server IPs in source.

---

## 9. Security principles (baked in from start)

- SQLite DB is local to faculty computer; student clients must never access DB file directly.
- Backend will enforce auth/RBAC (not frontend-only).
- Password hashing will use Argon2id (dependency included; auth module in Phase 2).
- No plaintext passwords.
- No secrets/private keys in source.
- Audit logging table/model foundation included.
- LAN-only/offline design; HTTPS/local cert setup documented in later phase.

---

## 10. Development phases (roadmap)

- **Phase 1 — Foundation** ✅
- **Phase 2 — Authentication and Academic Management**
- **Phase 3 — Student Management**
- **Phase 4 — Computer Enrollment / Student Client** ✅ foundation (installable client, setup, enrollment, heartbeat; approval UI and live monitoring pending)
- **Phase 5 — Monitoring**
- **Phase 6 — Practical Sessions**
- **Phase 7 — PC Allocation**
- **Phase 8 — Attendance**
- **Phase 9 — Examination Mode**
- **Phase 10 — Maintenance and Reports**
- **Phase 11 — Security and Recovery**
- **Phase 12 — Windows Deployment**

---

## 11. Known limitations (current)

- Dashboard shows real health status but no operational modules yet.
- Auth/RBAC is not implemented yet (Phase 2).
- Alembic migrations exist for the foundation and student devices; academic tables are not created yet.
- The student client is installable and can connect/enroll/heartbeat, but sessions, allocation, attendance, and exam mode are not enabled.
- Faculty-side device approval/revocation UI is not built yet (revoked devices are handled server-side).
- Faculty backend/dashboard Windows packaging is still planned (Phase 12).

---

## 12. Next step

Proceed to **Phase 2 — Authentication and Academic Management**: roles/permissions, admin/faculty login, departments/classes/sections/years/semesters/subjects/practicals/faculty assignments/timetable. After that, finish the remaining Phase 4 items (faculty approval UI) and Phase 5+ monitoring/session workflows.
