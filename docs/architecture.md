# KARE ULM - Architecture (Phase 1)

## Official name

**Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM)**, shortened in the UI to **KARE ULM**.

The KARE logo is used in the faculty dashboard (sidebar, header, every placeholder page, footer, browser tab/favicon) and is included in the student-client asset folder for the future PySide6 client.

## Overview

- Each laboratory is independent.
- Faculty computer runs: FastAPI backend, SQLite DB, faculty dashboard, monitoring (later).
- Student computers run PySide6 client (later) and communicate via LAN HTTP/WebSocket APIs.
- Student clients never access SQLite directly.

## Phase 1 components

- Backend: FastAPI + SQLAlchemy + Alembic + SQLite
- Frontend: React + TypeScript + Vite + Tailwind
- Tests: pytest
- Branding: shared constants in `backend/app/core/branding.py`, `faculty-dashboard/src/branding.ts`, `student-client/ui/branding.py`

## Data flow

```text
Student Client -> LAN API -> FastAPI Service -> SQLAlchemy -> SQLite (local file)
Faculty Dashboard -> /api (Vite proxy in dev) -> FastAPI
```

The `/api/health` response includes the official software, institution, former institution, and system names so the browser dashboard displays real backend branding rather than a hardcoded label.

## Next phases

Add auth/RBAC, academic master data, student import, device enrollment, monitoring, sessions, allocations, attendance, exams, maintenance, reports, backups.
