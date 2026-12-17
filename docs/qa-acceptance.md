# KARE ULM — QA and Acceptance Evidence (Phase 10)

Date: 2026-12-18 · Commit: `444ef0c` (+ Phase 9 wizard) · Environment: Linux
(kare-qa live server) + GitHub `windows-latest` CI (runs #6–#16 all green;
latest full run verified at this commit's parent chain).

## Automated suites (executed)

| Suite | Result |
|---|---|
| Backend pytest (`backend/tests`) | **64 passed, 1 skipped** (last-admin test needs a fresh DB; also verified standalone) |
| Student client pytest | **14 passed** |
| Launcher + kiosk logic tests | **12 passed** |
| Dashboard production build (`tsc + vite`) | **passed** |
| Fresh Alembic migration 0001 → 0008 | **passed, all required tables present** |
| Upgrade path: DB created at `0005_foundation_phase1` with data → `upgrade head` | **department + admin preserved, old admin login works after upgrade** |
| Windows CI (`windows-latest`) | **Success**: PowerShell parse, backend + student tests on Windows, dashboard build, faculty exe build + live smoke (bootstrap → login → dashboard/PWA), student exe build, both Inno installers compile, artifacts uploaded |

## Live end-to-end acceptance (fresh DB, real uvicorn on 127.0.0.1:8011)

40/40 checks passed, including:

- **Startup:** server health OK; PWA assets served same-origin (`/`, manifest, `sw.js`, `offline.html`).
- **First-run wizard:** not-initialized → create sole admin (Srinath V V) → signed in; second setup attempt `409`.
- **Login/RBAC:** faculty created via sheet can log in; faculty is `403` on admin sheets; administrator has full access.
- **Sheet flow:** template downloads; one-click upload creates faculty + student.
- **Student client (real ClientApi library):** enrol → approve → heartbeat → registration-number login (forced change) → password change → token attendance recorded for the correct student.
- **Lab work:** computer created, session created/started, student enrolled, PC auto-allocated, attendance marked, monitoring shows the activity, session completes.
- **Reports:** attendance CSV contains the student with IST timestamps; analytics present=1, unmarked=0, inferred=0.
- **Backup:** created, downloaded, SQLite `integrity_check` = ok.
- **Server shutdown/recovery:** process terminated and restarted — admin logs in again, all data persisted.
- **Semester expiry:** cycle forced expired → status locked, student work returns `423 SEMESTER_LOCKED`, auto-archive folder + verified manifest created.
- **Offline renewal:** signed vendor licence imported → semester unlocks (`licence_valid=true`) without reinstall.
- **Academic rollover:** enrollments copied to the next semester.
- **Sign-out:** returns to the login page (never blank); **offline PWA reload** with the server stopped opens the cached app (no browser error page) — verified in earlier browser sessions.

## Scenario coverage vs design Phase 10

| Scenario | Evidence | Status |
|---|---|---|
| Multi-PC LAN startup/login | Live server + real student-client library + device approval/heartbeat; **physical second PC not used** | Partial — API-level proven, physical LAN pending lab test |
| Publish/start/end session | Live E2E (create → start → allocate → complete) | ✅ |
| Attendance (faculty + student token) | Live E2E + analytics/reports | ✅ |
| Disconnection / reconnect | Heartbeat + monitoring online counts; PWA connection banner polls and recovers; offline reload verified | ✅ (browser) |
| Server shutdown/recovery | Kill + restart uvicorn mid-E2E, data persisted | ✅ |
| Kiosk activation/recovery | Decision logic + PowerShell plan/AppLocker generation smoke on Windows CI; **actual Shell Launcher logon not activated here** | Partial — needs Education/Enterprise VM/lab PC |
| Subscription expiry / offline renewal | Forced expiry → 423 lock → auto-archive → signed licence import → unlock (live E2E) | ✅ |
| Semester rollover | Academic rollover copies enrollments/classes (live E2E + tests) | ✅ |
| App upgrade | 0005-schema DB with data upgraded to head; login + data preserved | ✅ |
| Backup/restore | Backup created/downloaded, integrity verified; restore staging tested in suite | ✅ |

## Known limitations (honest)

- **Physical multi-PC LAN test** (two real PCs, DHCP/firewall) has not been run — all networking evidence is localhost + API-level.
- **Windows kiosk enforcement** (Shell Launcher logon, AppLocker blocking) needs an Education/Enterprise VM or lab PC; CI verifies scripts, plans and builds only.
- **Installers are unsigned** — SmartScreen warning on first run; signing steps are documented in `docs/windows-testing.md`.
- **Student client Examination Mode screen** remains disabled (`examination_mode: false`); exams are managed from the faculty dashboard.
- **HTTPS/TLS** is not included (trusted lab LAN HTTP, as designed).
- One skipped test (`test_last_admin...` in the shared suite DB) is covered by a dedicated fresh-DB verification instead.

## How to reproduce

```bash
cd backend && PYTHONPATH=.:.deps python3 -m pytest -q
cd ../student-client && QT_QPA_PLATFORM=offscreen PYTHONPATH=src:.deps .deps/bin/pytest -q
cd .. && PYTHONPATH=backend:backend/.deps python3 -m pytest deployment/windows/faculty/tests deployment/windows/kiosk/tests -q
cd faculty-dashboard && npm run build
# Windows: push to main (or Actions -> Run workflow) -> windows-build.yml
```
