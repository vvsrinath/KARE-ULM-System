# UniLab Access - Architecture (Phase 1)

## Overview
- Each laboratory is independent.
- Faculty computer runs: FastAPI backend, SQLite DB, faculty dashboard, monitoring (later).
- Student computers run PySide6 client (later) and communicate via LAN HTTP/WebSocket APIs.
- Student clients never access SQLite directly.

## Phase 1 components
- Backend: FastAPI + SQLAlchemy + Alembic + SQLite
- Frontend: React + TypeScript + Vite + Tailwind
- Tests: pytest

## Data flow
Student Client -> LAN API -> FastAPI Service -> SQLAlchemy -> SQLite (local file)
Faculty Dashboard -> /api (Vite proxy in dev) -> FastAPI

## Next phases
Add auth/RBAC, academic master data, student import, device enrollment, monitoring, sessions, allocations, attendance, exams, maintenance, reports, backups.
