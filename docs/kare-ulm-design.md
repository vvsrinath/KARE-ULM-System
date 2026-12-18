# KARE ULM — Architecture and Product Design

**Status:** Phase 0 design approved. **Phase 1 — Foundation** and the **semester lifecycle + always-on PWA** are implemented and verified locally (Linux) as of 2026-12-17. Phases 2–10 (except the implemented parts of Phase 8/9 noted below) and the remaining open product decisions are pending.

**Product:** **KARE ULM** — Kalasalingam Academy of Research and Education (KARE), formerly Kalasalingam University (KLU) - University Lab Monitoring and Management System (ULM). Offline-first, LAN-only laboratory management and monitoring platform. Commercial model: one independent six-calendar-month licence per laboratory installation.

**Branding and ownership:** Use only the KARE ULM name and official KARE logo throughout the software. No other product name is used in the user interface. Copyright and ownership belong exclusively to **Srinath Vatchavari Venkateshan** and must be displayed in the **About** pop-up only, opened when the user clicks **About**; it must not be shown publicly on the login/dashboard screens or other pages. A **Help** section covers software updates, maintenance, licence renewal, and support contact details for **Srinath Vatchavari Venkateshan**.

> **Relationship to the existing repository:** this repository contains the earlier **KARE ULM** implementation (`kare-ulm-api`, KARE-branded dashboard/client, device approval, sessions, attendance, reports, backups) and has been evolved in place with **Phase 1 — Foundation** from this specification. The remaining specification work adds/changes licensing, student credential login, kiosk configuration, licence-bound startup, expanded events/reports, semester import preview, and subscription locking. Existing modules and data are preserved through additive Alembic migrations. Remaining work requires approval of the open decisions at the end of this document.

---

## 1. Complete System Architecture

### 1.1 Deployment model per laboratory

```text
                     University / Lab LAN (no internet required)
  ┌──────────────────────────────────────────────────────────────────────┐
  │                                                                      │
  │  FACULTY COMPUTER (authoritative local server)                      │
  │  ┌────────────────────────────────────────────────────────────────┐  │
  │  │ KARE ULM Faculty Server                                        │  │
  │  │  - FastAPI REST API /api/v1/*                                   │  │
  │  │  - WebSocket /ws/v1/*                                           │  │
  │  │  - serves built React Faculty Portal (same origin)              │  │
  │  │  - scheduler: offline detection, session expiry, backups        │  │
  │  │  - Ed25519 licence verifier (public key only)                   │  │
  │  │  - PDF / CSV / XLSX report and import engines                  │  │
  │  └───────────────┬────────────────────────────────────────────────┘  │
  │                  │ localhost / LAN only                              │
  │  ┌───────────────▼────────────────────────────────────────────────┐  │
  │  │ SQLite `kare_ulm.db` (WAL, FK ON, busy_timeout)                │  │
  │  │ only this server process accesses the database file            │  │
  │  └────────────────────────────────────────────────────────────────┘  │
  │  Local backup directory (verified SQLite online backups)            │
  └──────────────────────────────────────────────────────────────────────┘
             ▲                         ▲                        ▲
             │ LAN HTTP/WS             │ LAN HTTP/WS            │ LAN HTTP/WS
  ┌──────────┴──────────┐   ┌──────────┴──────────┐   ┌──────────┴──────────┐
  │ Student PC A        │   │ Student PC B        │   │ Student PC N        │
  │ KARE ULM Student.exe│   │ KARE ULM Student.exe│   │ KARE ULM Student.exe│
  │ PySide6 full-screen │   │ device credential   │   │ device credential   │
  │ device credential   │   │ DPAPI-protected     │   │ DPAPI-protected     │
  └─────────────────────┘   └─────────────────────┘   └─────────────────────┘

  VENDOR-CONTROLLED ENVIRONMENT (never installed on university PCs)
  ┌──────────────────────────────────────────────────────────────────────┐
  │ Vendor Licence Manager (CLI/GUI)                                    │
  │  - Ed25519 private signing key stored outside repo / customer PCs    │
  │  - creates customer/lab licence `.ulic` files and renewals          │
  └──────────────────────────────────────────────────────────────────────┘
```

### 1.2 Key architectural decisions

1. **One database and backend per laboratory.** No shared university server. A licence or outage in Lab A cannot affect Labs B/C. Each installation has its own `installation_id`, database and licence record.
2. **Student PCs never touch SQLite.** All student operations go through authenticated REST/WebSocket APIs on the faculty computer.
3. **The faculty computer is the single time and scheduling authority.** Sessions, countdown timers, attendance timestamps, offline detection and licence evaluation use server time in UTC; the portal displays the configured local timezone.
4. **Offline-first.** No cloud, paid API, internet dependency or external database. Server address is configured (for example `http://kare-ulm-server.local:8000` or a DHCP-reserved hostname), not hardcoded.
5. **Fixed KARE ULM product identity.** The user interface uses **KARE ULM**, the full official KARE/KLU/ULM name, and the official KARE logo everywhere. No other product name is shown in the software.
6. **Licence verification stays server-side.** The backend embeds only the Ed25519 public key. The vendor private key exists only in the vendor environment. Student clients ask the server for effective licence status.
7. **Events are append-only.** Student login/logout, scheduled session boundaries, faculty actions, connection loss/reconnection, licence changes and corrections are recorded separately. Connection loss is not a logout.
8. **Windows kiosk configuration is separate from the student GUI.** PowerShell configuration/removal modules and the installer call them after compatibility checks and explicit admin confirmation.
9. **Server reliability via supervisor + startup task.** A small launcher process supervises Uvicorn and restarts it on failure; Windows Task Scheduler starts it at boot/logon. A single-instance lock prevents two servers opening the same SQLite file.
10. **No claim of impossible offline tamper-proofing.** Local administrators with physical control can modify files, clocks or databases. The design uses signed licences, installation binding, persistent clock high-water marks and audit logging to make casual bypass harder, and documents the limit honestly.

### 1.3 Network and service surface

- Default LAN port: TCP `8000`, bind `0.0.0.0` on trusted lab LAN; Windows Firewall rule created by the faculty installer for the selected port.
- REST base path: `/api/v1/*`; health: `/api/v1/health`.
- WebSocket: `/ws/v1/student?device_id=...&token=...` (device/student connection) and `/ws/v1/monitor?token=...` (faculty/admin portal monitoring).
- Portal served from the same origin as `/api/v1` in packaged deployments, avoiding CORS issues and mixed-content mismatch.
- Security upgrade path: optional local TLS certificate generated on the faculty server with fingerprint pinning during student device registration; default/baseline is trusted-LAN HTTP until TLS is enabled in the security phase. See limitations.

### 1.4 Branding, About pop-up and Help section

- **Branding:** the user interface, window titles, browser tab/favicon, login screen, sidebar, reports, installers, executable names and documentation use only **KARE ULM** and the official **KARE logo**. The styling already established for KARE ULM is retained. No other product branding appears in the software.
- **Copyright and ownership (private About pop-up):**
  - Copyright and ownership belong exclusively to **Srinath Vatchavari Venkateshan**.
  - The notice is rendered only inside an **About** pop-up/dialog that opens when the user explicitly clicks **About**. It is not printed on the login screen, dashboard, session screens, reports, footers or any other page by default.
  - The About pop-up contains: KARE ULM product name/version/build, the official KARE logo, `Copyright © 2026 Srinath Vatchavari Venkateshan. All rights reserved.`, ownership statement, and a close button.
  - Portal: **About** control in the sidebar/footer for signed-in users. Student client: **About** control accessible from its Help/About action. Kiosk mode does not expose OS-level ways around this; the pop-up is a simple in-app modal, not a browser page.
- **Help section (signed-in portal):** a **Help** page/section with:
  1. **Update & Maintenance** — how signed application updates are installed, pre-update backup and migration verification, maintenance mode and recovery steps.
  2. **Renew Software** — how to request and import a renewed signed `.ulic` licence, subscription status/countdown and renewal warning window.
  3. **Support Contact** — **Srinath Vatchavari Venkateshan**. Optional support email/phone fields can be configured by the administrator/vendor; no fake contact details are hardcoded until supplied.

---

## 2. Repository and Folder Structure

Target structure (existing working directories kept where practical):

```text
kare-ulm/
├── README.md
├── docs/
│   ├── kare-ulm-design.md                 # this document
│   ├── architecture.md
│   ├── kiosk.md                           # Windows compatibility/recovery runbook
│   └── licence-operations.md              # vendor + university renewal procedures
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── api/v1/                        # health, auth, admin, academic, students,
│   │   │                                  # computers, sessions, attendance, licence,
│   │   │                                  # reports, imports, backups, settings, ws
│   │   ├── core/                          # settings, time, logging, constants
│   │   ├── database/                      # engine, session, migrations bootstrap, seed
│   │   ├── models/                        # SQLAlchemy 2.0 models (section 3)
│   │   ├── schemas/                       # Pydantic request/response models
│   │   ├── services/                      # domain logic (no SQL in routers)
│   │   ├── security/                      # Argon2id, tokens, RBAC, rate limiting, device auth
│   │   ├── licensing/                     # Ed25519 verification, states, clock guard
│   │   ├── monitoring/                    # heartbeat sweeper, WS manager
│   │   ├── reports/                       # PDF (ReportLab), CSV, XLSX (OpenPyXL)
│   │   └── imports/                       # CSV/XLSX preview/validate/commit
│   ├── migrations/versions/               # Alembic revisions
│   ├── tests/                             # unit + integration + migration tests
│   ├── bootstrap_admin.py                 # interactive/env admin creation, no default creds
│   ├── requirements.txt
│   └── .env.example
├── faculty-dashboard/                     # React + TypeScript + Vite + Tailwind portal
│   ├── public/                            # official KARE logo + KARE ULM assets
│   ├── src/
│   │   ├── components/                    # layout, tables, forms, status badges
│   │   ├── pages/                         # Login, Dashboard, Students, Faculty, Academic,
│   │   │                                  # Timetable, Computers, Sessions, Attendance,
│   │   │                                  # Reports, Imports, Licence, Settings, Audit
│   │   ├── services/                      # typed API client, WS client
│   │   ├── context/                       # auth/session state
│   │   ├── types/
│   │   └── App.tsx
│   └── vite.config.ts
├── student-client/                        # PySide6 desktop application
│   ├── src/kare_ulm_student/
│   │   ├── app.py                         # entry point, full-screen orchestration
│   │   ├── config.py                      # machine config + DPAPI credential storage
│   │   ├── api_client.py                  # REST + WebSocket client, retry/backoff
│   │   ├── device_identity.py             # device credential lifecycle
│   │   ├── models.py                      # client state/session models
│   │   └── ui/                            # connection, waiting, login, session, expiry screens
│   ├── tests/
│   └── README.md                          # end-user install/setup/troubleshooting
├── licensing/                             # small shared pure-Python payload/canonicalization
│   ├── payload.py                         # canonical JSON schema, six-calendar-month helper
│   ├── verify.py                          # public-key verification used by backend
│   └── tests/
├── vendor/
│   └── licence-manager/                   # vendor-only tool; NOT packaged into installers
│       ├── cli.py                         # customer/lab, issue/renew/suspend/revoke `.ulic`
│       ├── keygen.py                      # Ed25519 key generation to external secure path
│       └── README.md                      # key custody and operations procedure
├── deployment/windows/
│   ├── faculty/
│   │   ├── server_launcher.py             # supervisor, single-instance, data dir, env
│   │   ├── faculty-server.env.example
│   │   └── tests/
│   ├── student/
│   │   └── build-student-client.ps1
│   ├── kiosk/
│   │   ├── detect-windows.ps1             # edition/build/arch/admin capability probe
│   │   ├── configure-assigned-access.ps1  # candidate Pro path, validated before apply
│   │   ├── configure-shell-launcher.ps1   # Education/Enterprise path
│   │   ├── configure-allowlist.ps1        # AppLocker/admin allowlist
│   │   ├── rollback-kiosk.ps1             # restore from rollback manifest
│   │   ├── test-kiosk-recovery.ps1
│   │   └── tests/                         # Pester tests (Windows CI)
│   ├── installer/
│   │   ├── kare-ulm-faculty.iss           # Inno Setup faculty installer
│   │   └── kare-ulm-student.iss           # Inno Setup student installer + kiosk stage
│   ├── build-faculty-server.ps1
│   └── README.md
├── scripts/                               # local dev helpers, backup verification CLI
└── .gitignore
```

**Key separation rule:** `licensing/verify.py` and the embedded public key may ship in the backend; `vendor/licence-manager/` and any private key path never ship in university installers and private keys are never committed.

---

## 3. Database Schema and Relationships

### 3.1 Conventions

- SQLite file `kare_ulm.db`, `PRAGMA journal_mode=WAL`, `PRAGMA foreign_keys=ON`, `busy_timeout=5000`, short transactions, indexes on FK and time lookup columns.
- All timestamps stored as timezone-aware UTC (`DATETIME`/ISO with UTC), converted to configured local timezone only for display/report.
- Alembic migrations; automatic verified backup before every upgrade; no destructive migration of historical attendance.
- Deactivation, not hard deletion, for students, faculty, subjects, classes, sections and computers. Events/audit rows are append-only and never updated/deleted.
- Integer surrogate primary keys; public `installation_id`/`device_id` UUIDs.
- Partial unique indexes enforce business invariants (for example one ACTIVE session per lab, one active assignment per computer/session, one active student session per student).

### 3.2 Tables (minimum set; spec table names kept)

| # | Table | Key columns / notes |
|---|---|---|
| 1 | `academic_semesters` | `id`, `name`, `start_date`, `end_date`, `is_active`, timestamps. Only one active semester at a time (partial unique index). |
| 2 | `departments` | `id`, `code` unique, `name`, `is_active`. |
| 3 | `classes` | `id`, `department_id` FK, `name`, `code`, `is_active`. Program/class cohort under a department. |
| 4 | `sections` | `id`, `class_id` FK, `name`, `is_active`; unique (`class_id`,`name`). |
| 5 | `students` | `id`, `registration_number` unique (also login username), `full_name`, `department_id` FK, `status` (`active`/`inactive`/`alumni`), `password_hash` (Argon2id), `must_change_password` optional, timestamps. Permanent identity; not tied to one semester. |
| 6 | `student_enrollments` | `id`, `student_id` FK, `academic_semester_id` FK, `class_id` FK, `section_id` FK, `status`, timestamps; partial unique active enrollment per (`student_id`,`academic_semester_id`). Historical rows retained. |
| 7 | `faculty` | `id`, `user_id` FK to `users`, `employee_id` unique optional, `full_name`, `department_id` FK, `is_active`. `users` holds login identity/role (`admin`, `faculty`, `student` optional service identity) and `password_hash`. |
| 8 | `subjects` | `id`, `code` unique, `name`, `department_id` FK, `is_active`. |
| 9 | `faculty_assignments` | `id`, `faculty_id` FK, `subject_id` FK, `class_id` FK, `section_id` FK, `academic_semester_id` FK, `can_create_sessions` default true, `is_active`, timestamps. Uniqueness on active assignment tuple. Authorises faculty class/subject scope. |
| 10 | `timetables` | `id`, `faculty_assignment_id` FK, `day_of_week`, `start_time`, `end_time` (local time + `timezone` or derived from settings), `effective_from`, `effective_to`, `is_active`; check `start_time < end_time`. |
| 11 | `lab_sessions` | `id`, `lab_id`, `timetable_id` nullable, `faculty_assignment_id` FK, `subject_id`, `class_id`, `section_id`, `semester_id`, `title`, `kind` (`regular`/`custom`), `scheduled_start_at`, `scheduled_end_at` UTC, `actual_start_at`, `actual_end_at`, `status` (`scheduled`/`published`/`active`/`completed`/`cancelled`/`terminated`/`expired`), `created_by`, timestamps. Partial unique index: one `active` session per lab. Conflict check against overlapping non-cancelled sessions/timetables and same faculty/class room. |
| 12 | `session_students` | `id`, `session_id` FK, `student_id` FK, `enrollment_id` FK, `computer_id` nullable FK, `status` (`expected`/`present`/`absent`/`excused` derived or stored), unique (`session_id`,`student_id`). Roster snapshot for the session. |
| 13 | `computer_registry` | `id`, `device_id` UUID unique, `lab_id`, `name` unique per lab, `hostname`, `os_info`, `device_credential_hash`, `registration_status` (`pending`/`approved`/`revoked`), `maintenance_flag`, `last_heartbeat_at`, `last_connected_at`, `registered_at`, `approved_at`, `approved_by`, `revoked_at`. Connectivity is derived from `last_heartbeat_at`; not trusted MAC/IP. |
| 14 | `computer_assignments` | `id`, `computer_id` FK, `session_id` FK, `student_id` FK, `assigned_by`, `assigned_at`, `released_at` nullable, `active` derived from `released_at IS NULL`; unique active assignment per (`session_id`,`computer_id`) and (`session_id`,`student_id`). |
| 15 | `computer_heartbeats` | `id`, `computer_id` FK, `received_at` UTC, optional `client_sent_at`, `connectivity_state`; indexed on (`computer_id`,`received_at`). Retention policy documented; attendance/event history is never deleted. |
| 16 | `student_sessions` | `id`, `student_id` FK, `session_id` FK, `computer_id` FK, `student_session_token_hash`, `login_at` (authoritative server time), `logout_at` nullable (only actual confirmed logout), `invalidated_at` nullable, `end_reason` (`student_logout`/`scheduled_end`/`faculty_end`/`licence_lock`/`computer_restart`/`superseded`), `status` (`active`/`ended`), timestamps. Partial unique active student session per student. |
| 17 | `attendance_events` | `id` (append-only), `session_id` nullable, `student_id` nullable, `computer_id` nullable, `student_session_id` nullable, `event_type` (`student_login`, `student_logout`, `session_scheduled_start`, `session_scheduled_end`, `session_faculty_start`, `session_faculty_end`, `computer_connection_lost`, `computer_reconnected`, `computer_shutdown_detected`, `heartbeat_recorded` or rollup reference, `faculty_attendance_correction`, `subscription_lock`), `occurred_at` UTC server time, `source` (`student_client`/`faculty`/`server`), `actor_id`, `metadata` JSON, `corrects_event_id` nullable, `note`. No update/delete API. |
| 18 | `audit_logs` | `id`, `actor_type`, `actor_id`, `action`, `entity_type`, `entity_id`, `details` JSON, `occurred_at` UTC, optional request/device metadata. Append-only; admin view/export only. |
| 19 | `licence_records` | `id`, `license_id`, `customer_id`, `university_name`, `lab_id`, `installation_id`, `issued_at`, `starts_at`, `expires_at`, `maximum_computers`, `enabled_features` JSON, `payload_status` (`active`/`suspended`/`revoked`), `signature`, `payload_sha256`, `imported_at`, `imported_by`, `is_current` (single current per installation), `validation_result` JSON. All historic imports preserved. |
| 20 | `installation_records` | `id`, `installation_id` unique persistent UUID, `lab_id`, `product_version`, `schema_version`, `installed_at`, `updated_at`, `kiosk_records` via separate `kiosk_configurations` (host/computer/edition/method/applied_at/result/rollback_path) or JSON. |
| 21 | `application_settings` | `key` unique, `value_json`, `updated_at`, `updated_by`. Includes lab name, university display name/logo, timezone, heartbeat interval (default 15s), offline threshold (45s), backup schedule, renewal grace days, current heartbeat high-water/time guard `last_seen_utc`, feature flags. |

**Supporting tables/extensions recommended:** `users`/`roles` for RBAC login (admin/faculty), `import_batches`/`import_rows` for preview-before-commit, `backup_records` metadata. These are additions to the suggested list, needed for auth, transaction-safe imports and backup verification.

### 3.3 Derived computer statuses

Keep connectivity and usage as separate axes to avoid contradictions such as an offline computer that is still allocated:

- `registration_status`: `pending`, `approved`, `revoked`.
- Connectivity: `ONLINE` when `now - last_heartbeat_at <= offline_threshold` (default 45s), else `OFFLINE`; unregistered client without registry row is `NOT_REGISTERED`.
- Usage: `AVAILABLE`, `IN_USE` (active session assignment/student session), `MAINTENANCE`.
- API/dashboard returns both axes plus a display badge (e.g., `OFFLINE / IN_USE`). Going offline creates `computer_connection_lost`, never a student logout event.

### 3.4 Relationship summary

```text
department 1─* class 1─* section
department 1─* subject
academic_semester 1─* student_enrollment *─1 student
faculty_assignment *─1 faculty, subject, class, section, semester
timetable *─1 faculty_assignment
lab_session *─1 faculty_assignment, semester; 1─* session_students
session_student *─1 student; computer_assignments links session/student/computer
student_session *─1 student, session, computer; 1─* attendance_events
computer_registry 1─* computer_heartbeats
installation 1─* licence_records (one current)
```

---

## 4. Faculty-to-Student Communication Flow

### 4.1 REST + WebSocket protocol

- **REST (HTTPS/HTTP JSON):** configuration/bootstrap, device registration/auth, heartbeats, student login/logout, session status, attendance queries, licence status, reports/exports, admin/faculty CRUD.
- **WebSocket:** server-push channel for `session.published`, `session.started`, `session.extended`, `session.ended`, `session.cancelled`, `subscription.status_changed`, `computer.status_changed`. Student app also sends heartbeat/application-level ping or falls back to REST heartbeat if WS drops.
- **Heartbeat:** student client sends every 15 seconds (configurable); backend keeps `last_heartbeat_at`, records heartbeat rows/rollup; server sweeper marks offline after 45 seconds (configurable). Backend broadcasts status to monitoring portal via WS; portal also polls as fallback.
- **Reconnect:** exponential backoff with jitter (e.g., 1s → 2s → … max 30s), continuous retries; server URL configurable; no internet dependency.
- **Authorisation:** every student request carries approved device identity and, after login, a student session token; server re-checks active session, assignment, computer status and subscription on each protected action.
- **No offline attendance fabrication:** if the server is unreachable, the client shows a connection warning and retries; it does not accept student credentials locally or create attendance events. On recovery, it reconciles state from the server.

### 4.2 Event semantics

| Event | Recorded when | Important rule |
|---|---|---|
| `student_login` | Server validates credentials + device + active session + computer assignment and issues session token | Server UTC timestamp; login activity visible to faculty. |
| `student_logout` | Student explicitly logs out, or connected client acknowledges session end | Only actual logout; never inferred from network loss. |
| `session_scheduled_start` | Scheduler reaches `scheduled_start_at` for an active/published session | Separate from faculty start action. |
| `session_scheduled_end` | Scheduler reaches `scheduled_end_at` | Session closes; not reported as a student logout time. |
| `session_faculty_start` / `session_faculty_end` | Faculty starts/ends a session | Audit-logged with faculty actor. |
| `computer_connection_lost` | Heartbeat aging exceeds threshold | Does not create student logout. |
| `computer_reconnected` | First accepted heartbeat after an offline period | Reconciliation only; no fabricated events. |
| `computer_shutdown_detected` | Reliable signal (e.g., clean client shutdown message/connection close with explicit reason) | Best effort; power loss/network drop cannot be labelled shutdown. |
| `heartbeat` | Periodic | Stored in `computer_heartbeats`; not duplicated as huge attendance stream. |
| `faculty_attendance_correction` | Faculty/admin corrects attendance with reason | Appends correction event referencing original; history retained. |
| `subscription_lock` | Licence expires/suspends/revokes effective state | Locks student access; admin/faculty renewal/export access remains. |

### 4.3 Session publish-to-student sequence

```text
Faculty Portal -> POST /api/v1/sessions (create/schedule) -> backend conflict validation
Faculty publishes session -> backend persists PUBLISHED -> broadcasts session.published
Student clients (approved, online) receive event over WS:
  - if lab subscription ACTIVE and computer is authorised for the session/roster:
      show Student Login screen (university, lab, subject, faculty, class/section, times)
  - otherwise stay on Waiting / show licence-expired screen
Student submits registration number + password:
  POST /api/v1/student/auth/login (device credential + session + credentials)
  Backend validates role, enrollment/roster, assigned computer, active license,
  no duplicate active student session -> creates student_session + student_login event
  Returns student info, subject/faculty, authoritative server_time and scheduled_end
Student app runs countdown from server offset, continues heartbeat/WS
Scheduled end or faculty end -> backend invalidates session token, broadcasts session.ended,
  records session_scheduled_end/faculty_end; connected client logs out explicitly and
  records student_logout; disconnected client has no invented logout timestamp
```

---

## 5. Student Startup and Session Flow

### 5.1 Startup

1. Windows starts; kiosk configuration (or startup shortcut in non-kiosk pilot mode) launches `KARE ULM Student.exe` full-screen.
2. App loads local machine config: server URL, `device_id`, DPAPI-protected device credential. No hardcoded IP, credentials or student data.
3. If never registered: show device registration/enrollment screen (admin-issued enrollment code or installer-configured server). Request appears as pending; admin approves in Faculty Portal.
4. Device authenticates using its device credential over REST; TLS certificate pinning is used when local HTTPS is enabled.
5. Bootstrap call fetches: lab/university identity, server authoritative time, connection settings, effective subscription status, current active session state. Licence is checked server-side on every start, never trusted from the client.
6. App selects screen:
   - **Connection Screen** while connecting/retrying: KARE logo, lab name, computer identity, connection/retry status. Server unreachable → clear message + automatic retry.
   - **Waiting Screen** when connected but no active published session or computer not authorised: full-screen "COMPUTER LOCKED — Waiting for the next practical session", lab + computer identity.
   - **Subscription Locked Screen** when effective licence is expired/suspended/revoked/unlicensed: explains subscription lock; student login blocked; retries status so renewal activates over LAN without reinstall.
   - **Student Login Screen** when an active session authorises this computer: university, lab, subject, faculty name, class/section, scheduled start/end, registration number and password fields.
   - **Practical Session Screen** after login: student name, registration number, subject, faculty, session title, countdown using server time, connection status.
   - **Session Expiry Screen** when scheduled end (or faculty end) is reached: explicit client logout request/ack if connected, client records logout event only when it actually occurs, returns to Waiting for next session.

### 5.2 Time and countdown

- Server returns `server_time_utc` and `scheduled_end_utc`; client computes an offset and uses a monotonic timer, resyncing on heartbeat/WS messages.
- Client clock changes do not extend sessions; backend rejects actions after `scheduled_end_utc` or after faculty termination/licence expiry.
- Session extension by faculty updates `scheduled_end_utc` and pushes new expiry to connected clients.

### 5.3 Crash, disconnect, duplicate-login and expiry policy

- **Network loss / server down:** client shows connection screen and retries. Server marks computer OFFLINE after threshold; records connection-lost event; does not log student out. When connection returns, client/faculty see actual recorded events only. If a session ended while disconnected, backend records scheduled/faculty end; `student_sessions.logout_at` remains NULL unless an actual logout is later confirmed; reports mark logout as "not recorded / disconnected".
- **Power loss / reboot:** treated as connection loss, not logout. On restart, app re-auths device, retrieves active session state. If session still active and computer still assigned, student may be prompted to log in. A previous unclosed `student_session` is marked `superseded`/closed for authorisation without inventing `logout_at`; faculty can correct attendance.
- **Duplicate login:** one active `student_session` per student enforced by partial unique index. Login from another computer while active is rejected and flagged/audited unless faculty overrides by ending/correcting the prior session. Same-computer re-auth after crash closes prior session with reason `superseded` and logs a new actual login event.
- **Faculty session end / early termination:** backend sets actual end, invalidates tokens, records `session_faculty_end`, pushes event; connected client performs actual logout; disconnected client gets no fabricated logout event.
- **Owner/student auth choice:** for the initial implementation the spec requires the registration-number-based password workflow (username = registration number; initial password = registration number by default). This is explicitly weak because registration numbers are often known; the portal shows a warning and supports admin/forced password change. Server-side rate limits and lockouts apply. This assumption needs confirmation (see final section).

---

## 6. Windows Kiosk Compatibility Matrix

**Core rule:** compatibility is detected at install time from Windows edition, version/build, architecture and capability probes. The matrix identifies candidate Microsoft-supported mechanisms; it is **not** a hardcoded guarantee. Kiosk is never applied unless validated and explicitly confirmed by an authorised administrator.

| Windows edition | Assigned Access (single app) | Shell Launcher v2 | Kiosk plan |
|---|---|---|---|
| Windows 10/11 Pro | Available as OS feature, but direct support for an unpackaged Win32 `KARE ULM Student.exe` must be verified per build/feature capability; do not assume it works | Not assumed available on Pro | Probe Assigned Access capability. If verified compatible, use it with dedicated standard account + restrictions. If not, mark kiosk unsupported for that build and do not force settings; allow approved alternative (e.g., app autostart/full-screen supervised mode or upgrade to Education/Enterprise) and log result. |
| Windows 10/11 Education | Available | Supported candidate for Win32 custom shell | Prefer Shell Launcher v2 launching `KARE ULM Student.exe` as shell for dedicated standard student account; add AppLocker allowlist for approved practical apps; verify recovery. Assigned Access optional if capability verified. |
| Windows 10/11 Enterprise | Available | Supported candidate | Same as Education. Validate build-specific support and test recovery; combine with AppLocker allowlist. |
| Windows 10/11 Enterprise LTSC / IoT Enterprise | Validate per build | Validate per build | Treat as Enterprise only after capability test; otherwise unsupported. |
| Windows 10/11 Home | Not supported for kiosk configuration | Not supported | No kiosk modifications. Allow ordinary student app installation/startup (with admin approval of non-kiosk mode) and log incompatibility; no forced settings. |
| Windows Server | Not a supported kiosk target | Not a supported student kiosk target | Reject kiosk stage with clear message. |
| ARM64 Windows | Only if app/PySide6 is packaged for ARM64 | Only if packaged for ARM64 | Check binary architecture; unsupported if no ARM64 build. |

### 6.1 Configuration, allowlist and recovery rules

- **Separate stage:** the student installer's kiosk stage is optional and distinct from app installation. The student GUI contains no kiosk logic.
- **Preconditions:** confirm at least one separate authorised administrator account exists (never apply restrictions to the only admin or to the current admin's account); check Windows build, admin rights, binary architecture, existing kiosk policies; create/select a dedicated standard (non-admin) student account; show summary and require explicit confirmation.
- **Rollback manifest:** before applying, export current shell/Assigned Access/locale/policy state and kiosk account details to a protected recovery file (`%ProgramData%\KARE ULM\kiosk-backup\...`). Scripts validate before activation.
- **Security services untouched:** do not disable Windows Defender, Windows Update, Task Manager, system recovery, Safe Mode, UAC or security policies. Do not modify BIOS, bootloader or kernel. Do not create hidden administrator accounts.
- **Recovery procedure:** documented/admin-tested path using an authorised administrator account (switch user / local console / standard Windows recovery methods) and `rollback-kiosk.ps1`; removal script restores previous settings and can optionally remove the kiosk account. A validation test confirms admin sign-in/recovery remains available before activation. Test kiosk startup after required restart.
- **Practical application allowlist:** administrator-managed list of approved app paths/AUMIDs (e.g., MATLAB, Python IDEs, Office, engineering tools), stored server-side with installer applying OS allowlist (AppLocker where supported, Shell Launcher/assigned access restrictions as appropriate). Students cannot edit the allowlist. Exact support depends on edition; unsupported combinations are reported, not forced.
- **Limitation:** Shell Launcher controls the shell, not every executable; application restrictions require supported policy features (AppLocker on Enterprise/Education). An unpackaged PySide6 exe may need packaging/AUMID or Shell Launcher. Each target Windows build must be tested on real hardware/VM before broad deployment.

---

## 7. Installer Workflow

### 7.1 Faculty Server Installer

1. Inno Setup installer checks admin rights, Windows version/architecture and stops on incompatible environment.
2. Installs `KARE ULM Faculty Server` (PyInstaller bundle: FastAPI backend, migrations, built React portal, report engine, launcher) under `Program Files\KARE ULM\Faculty Server\`.
3. Creates data directory under `%ProgramData%\KARE ULM\Faculty Server\` with restricted ACLs (or configured location), containing `kare_ulm.db`, config/env, backups directory, logs.
4. Registers Windows Firewall inbound rule for configured TCP port (default 8000, bound to LAN profile) and a Task Scheduler startup task plus supervisor launcher. Supervisor runs Uvicorn, writes rolling logs, restarts on failure with backoff, enforces single instance.
5. First-run setup wizard (admin): set university/lab display name, timezone, port; generate persistent `installation_id`; create first administrator with interactive/strong password (no default credentials); configure backup interval/location; display server hostname/URL and firewall instructions.
6. Import signed `.ulic` licence in the wizard (or skip → `UNLICENSED` state; admin can log in locally/dashboard to import later). Verify Ed25519 signature, installation binding, dates and computer limit.
7. Optional local TLS setup (certificate generation + fingerprint display) in the security phase; default HTTP LAN with documented risk.
8. Start server, verify `/api/v1/health`, dashboard login, and create first verified SQLite backup.

### 7.2 Student Installer + Kiosk Stage

1. Inno Setup installer presents standard install vs install + kiosk configuration. An answer file can supply server URL/options for multi-PC deployment without manual per-PC coding; still requires admin confirmation for kiosk.
2. Detect Windows edition/build/architecture and admin permissions. Show compatibility summary and available kiosk method. If unsupported, allow app-only install (or supervised startup alternative) and write incompatibility to install log; never force settings.
3. Install `KARE ULM Student.exe`, required config and start menu/startup entries; configure server URL/hostname (prompt or answer file; default example `http://kare-ulm-server.local:8000`).
4. Kiosk stage (if selected and supported):
   - Confirm/create/select dedicated standard student Windows account with admin approval.
   - Verify separate recovery administrator exists; display recovery procedure.
   - Select approved practical applications/allowlist from admin-provided config.
   - Save rollback manifest + recovery script path; display full summary; require confirmation.
   - Apply supported method (Pro: validated Assigned Access; Education/Enterprise: Shell Launcher + supported allowlist). Record result in installation log.
   - Request Windows restart. After restart, verify kiosk starts `KARE ULM Student.exe` and connects; verify admin recovery path. On failure, provide/perform rollback using manifest.
5. First app launch registers device (Ed25519/random device credential stored DPAPI-protected) with faculty server; admin approves in portal before full access.
6. Removal/uninstall script: restore original Windows configuration from rollback manifest, remove startup/kiosk policy, optionally remove kiosk account after admin confirmation; does not touch server data/history.
7. Build limitation: Windows `.exe` installers and PowerShell kiosk scripts must be built and tested on Windows (Inno Setup, PowerShell/Pester, real Windows editions). Linux CI can test pure Python compatibility decision logic and script generation, not actual OS kiosk behavior.

---

## 8. Six-Month Licensing Architecture

### 8.1 Vendor Licence Manager (vendor-only)

- Separate tool in `vendor/licence-manager/`, never bundled with customer installers.
- Generates/manages an Ed25519 keypair. Private key lives only in the vendor-controlled environment (external path/password-protected store); public key is embedded in backend configuration/build. Build/test checks reject any private-key material in distributed artifacts.
- Manages: universities/customers, laboratories, issuance/renewal dates, maximum computers, enabled features, suspend/revoke replacement licences.
- Computes six calendar months with calendar arithmetic (e.g., timezone-aware start plus month addition with end-of-month clamping; Dec 16 2026 + 6 months = Jun 16 2027; Jan 31 + 6 months = Jul 31). Store UTC instants.
- Emits signed `.ulic` JSON containing: `license_id`, `customer_id`, `university_name`, `lab_id`, `installation_id`, `issued_at`, `starts_at`, `expires_at`, `maximum_computers`, `enabled_features`, `subscription_status`, `digital_signature`.
- Canonicalisation: UTF-8 JSON with sorted keys and compact separators; sign payload bytes with Ed25519; signature base64url; hash recorded for audit.

### 8.2 University-side verification and states

- Backend loads embedded public key; validates Ed25519 signature over canonical payload, `installation_id`, `lab_id`, dates, `maximum_computers` vs approved computer count, enabled features.
- Persistent `installation_id` generated on first server run and stored in `installation_records` + restricted file; shown to admin when requesting a licence. Not derived solely from MAC address; optional future hardware binding can be added.
- States:
  - `UNLICENSED` — no valid licence for this installation/lab.
  - `ACTIVE` — signature valid, current, starts_at ≤ now < expires_at, not suspended/revoked.
  - `RENEWAL_DUE` — active/near expiry (configurable warning window; optionally covers configured grace period).
  - `EXPIRED` — past expiry and any configured grace period.
  - `SUSPENDED` — signed current licence status suspended (imported offline).
  - `REVOKED` — signed current licence status revoked (imported offline).
- Student functionality requires effective ACTIVE/RENEWAL_DUE-within-validity; `SUBSCRIPTION_LOCKED` effective state blocks student login/sessions and student screens show subscription expired. Admin/faculty login, renewal import, data export, backups and audit remain available.
- If a computer was powered off at expiry, it verifies current server licence state on startup before enabling student screens.
- New licence import requires admin; checks installation/lab binding, dates, computer limit. Policy proposal: reject import if `maximum_computers` is below currently approved computers (admin must revoke/deactivate excess devices first; history retained), preventing silent over-limit operation.
- Offline renewal: vendor issues new `.ulic` → transfer via USB/approved method → admin Settings → Subscription → import → verify → record in `licence_records`/audit → effective state updates → server pushes licence change to student clients and they reconnect; no reinstall.
- Suspension/revocation is offline like renewal: it takes effect only when the signed replacement is imported; document that remote instant kill is impossible without connectivity.

### 8.3 Subscription countdown and expiry UX

The six-month subscription is evaluated and displayed from the faculty server's authoritative time:

- Every licence has `starts_at` and `expires_at`; the full subscription term is shown from day 0 through expiry (using calendar-month arithmetic, not 180 days).
- The Faculty Portal shows a persistent subscription panel (header badge + Settings → Subscription) with:
  - current state (`ACTIVE`, `RENEWAL_DUE`, `EXPIRED`, `SUSPENDED`, `REVOKED`, `UNLICENSED`);
  - subscription start date and expiry date in the configured university timezone;
  - a progress bar covering the complete term, plus remaining months/days/hours computed from server time;
  - clear warnings as expiry approaches (default 30, 15 and 7 days); and
  - a `SUBSCRIPTION_LOCKED` banner after expiry with the offline `.ulic` renewal/import action.
- Student client screens show the current subscription state; while active they display remaining validity read from the server on waiting/login/session screens, and after expiry they display the full-screen subscription-expired lock screen. Countdown values are never calculated from the student PC clock.
- On expiry (default grace period = 0 days, configurable):
  1. student logins and new student sessions are rejected;
  2. active student sessions are ended/blocked and are not recorded as student logouts unless the client actually confirms logout;
  3. connected student clients switch to the subscription-expired screen; powered-off clients check server status at startup and stay locked;
  4. the backend records `subscription_lock` / licence state audit events;
  5. administrator and faculty accounts can still log in, export data, manage backups, view history and import a signed renewal `.ulic`.
- A renewal replaces the current licence record with a new six-calendar-month term; the portal countdown resets to the new `starts_at`/`expires_at` and student clients receive the status change over LAN without reinstall.
- API: `GET /api/v1/licence/status` returns effective state, start/expiry timestamps, server time, remaining time and feature flags. It requires authenticated admin/faculty access for full details; the student bootstrap endpoint returns only the effective state and remaining validity needed for the lock screen.

### 8.4 Clock and licence integrity

- Server clock is authoritative for schedule and licence evaluation; all timestamps UTC; portal displays configured timezone.
- Persistent clock guard: `last_seen_utc` high-water mark stored in DB/settings, updated periodically; if system clock falls materially behind high-water, log `clock_rollback_detected` audit event, show admin warning and evaluate licence using high-water time (preventing rollback to extend expiry).
- Documented limitation: a local administrator with physical/OS control can edit clocks, files or database; no offline local software can be absolutely tamper-proof. Use backups, audit logs and legally/contractually appropriate measures; never claim impossible enforcement.

---

# 9. Security and Recovery Architecture

## 9.1 Security

- **Passwords:** Argon2id (argon2-cffi) with per-password salt; never plaintext; no default credentials; bootstrap admin locally with strong password policy. Password hash upgrades on login if parameters change.
- **Sessions:** unpredictable 256-bit server-generated opaque tokens, stored hashed, short expiry, revocable; portal token delivered with secure cookie/header policy; student session tokens bound to device + session + student and invalidated on logout/expiry/termination/licence lock. Server checks session on every protected request.
- **RBAC server-side:** administrator, faculty, student roles. Faculty endpoints scope queries to `faculty_assignments` authorised by admin; admins manage academic setup, computers, licences, users and audit. React hiding is convenience only.
- **Student auth limitations:** initial registration-number password is weak (numbers are often known); document prominently. Mitigations: server-side rate limiting (per username/device/IP with backoff/lockout), audit logging, approved-device validation, active-session + assigned-computer validation, duplicate-login detection, faculty supervision, optional/forced password change.
- **Device authentication:** per-PC random 256-bit credential generated client-side, stored hashed server-side and DPAPI-protected client-side; server approves/revokes device; requests rejected unless approved, assigned and session/licence valid. MAC/IP/hostname are display metadata only, never sole auth. Optional signed challenge and local TLS certificate fingerprint pinning in security phase.
- **API/input security:** Pydantic validation, SQLAlchemy parameterised queries, upload type/size checks, filename/path safety, transaction boundaries, CSRF protection if cookie auth used, CORS restricted same-origin/LAN origins, security headers.
- **Network:** trusted isolated lab LAN; optional local HTTPS certificates with pinning where feasible (later security phase), clear in-product warning when HTTP-only. No security services disabled on Windows.
- **Secrets/keys:** vendor private key never in repo or customer builds; public key only in backend; server secrets random per installation; DPAPI for device credentials; `.env`/config restricted ACL; no student data/credentials in source.
- **Audit:** append-only audit logs for auth, admin/faculty actions, licence import/state changes, session/attendance corrections, device approval/revocation, backups/restores, kiosk configuration, clock anomalies.
- **Backups:** SQLite online backup API, integrity check, checksum, backup metadata, scheduled automatic backups and pre-migration backups, restricted permissions, downloadable/exportable. Restore never overwrites live DB while server runs: stage verified restore and apply with server stopped; document rollback copy.
- **Reporting/import security:** output encoding in PDF, formula injection guard for CSV/XLSX exports, strict templates and validation for imports.

## 9.2 Reliability and recovery

- **Faculty server supervision:** launcher under Windows Task Scheduler at startup; child Uvicorn monitored, restarted with backoff on failure; health check; single-instance lock; logs retained.
- **SQLite durability:** WAL, synchronous appropriate setting, busy timeout, short transactions, FK constraints, integrity check on startup/backup; recovery from interrupted WAL.
- **Power/network interruption:** startup migrates/validates DB from backup if corrupted; interrupted sessions reconstructed from DB; offline sweeper uses heartbeat threshold; students reconnect with exponential backoff; no imagined login/logout/shutdown events; faculty corrections append events.
- **Client resilience:** WS auto-reconnect and REST fallback; local diagnostics log; config persists; no offline auth or false attendance; server unreachable shows warning and retries.
- **Upgrades:** versioned Alembic migrations; automatic backup before upgrade; compatibility check; preserve all records; rollback package/DB snapshot documented; updates separate from licence renewal.
- **Recovery docs/tests:** backup/restore drill, server-kill restart test, SQLite corruption/rollback test, client reconnect test, kiosk rollback test on Windows VMs.

---

# 10. Development Roadmap (Phased, with Gates)

No phase is marked complete until implementation, tests, and required platform checks actually pass. Windows kiosk/installer behavior is only verified on real Windows test machines/VMs.

### Phase 1 — Foundation ✅ Implemented (2026-12-17)
- **Product identity and portal additions:** fixed **KARE ULM** name and official KARE logo, private **About** pop-up showing `Copyright © 2026 Srinath Vatchavari Venkateshan. All rights reserved.` only when **About** is clicked, and a **Help** page covering **Update & Maintenance**, **Renew Software** and **Support Contact** (`Srinath Vatchavari Venkateshan`; no invented email/phone).
- **API/schema foundation:** `/api/v1` FastAPI skeleton with health, auth and installation/settings endpoints; additive SQLite/Alembic migration `0005_foundation_phase1` adding `auth_sessions`, `login_attempts`, `installation_records` and `application_settings`; persistent installation ID and default settings; existing tables/data untouched.
- **Authentication/RBAC:** Argon2id password hashing (legacy PBKDF2 hashes verified and rehashed on successful login), opaque revocable bearer session tokens stored only as SHA-256 hashes, login rate limiting, server-side admin/faculty/student RBAC, session revocation on password/role/deactivation changes and logout.
- **Frontend:** React/Vite/Tailwind portal shell, login/auth guard/protected layout, About pop-up and Help page; dashboard uses `/api/v1/health` and `/api/v1/auth/*`.
- **Verification:** backend pytest suite (30 passed), fresh Alembic migration check through `0005_foundation_phase1`, dashboard production build, and a live local browser smoke test (login, private About visibility, Help page, logout revoking the server session, v1 health/installation).
- *Decision resolved:* evolve the existing repository in place; no destructive migration of existing lab data.
- *Remaining for later phases:* vendor Ed25519 licence files (superseded by the adopted new-build-per-semester method), student registration-number login, kiosk configuration, expanded imports/reports, and real Windows verification of installers/auto-start. See Phases 2–10 and open decisions below.
- **Semester lifecycle + always-on PWA (implemented 2026-12-17):** one build = one 6-calendar-month semester (`semester_cycles`, migration `0006`); full countdown/progress in portal, health response and student client; at expiry the build locks (`423 SEMESTER_LOCKED`, student work stopped, recovery/backup/export available) and auto-archives to the local `ARCHIVE_DIR` folder (verified SQLite backup + CSV/XLSX exports + `manifest.json` with SHA-256 checksums); admin one-click **Archive & start new semester** or a new stamped build (`PRODUCT_BUILD_ID`) archives and resets the dashboard to a fresh semester. The backend serves the built dashboard PWA same-origin; Windows installer/launcher auto-starts at PC boot/logon with supervision and single-instance lock (Linux: systemd user service / start script). No npm/pip is needed on lab PCs.

### Phase 2 — Faculty Portal and Academic Management
- Admin/faculty dashboards, departments, classes, sections, subjects, semesters, faculty assignments, timetable; faculty scoping enforced server-side; UI CRUD with soft deactivation; tests.

### Phase 3 — Student Records, Imports and Student App Core
- Permanent student identity/enrollments, CSV/XLSX preview-validate-commit imports with duplicate detection/error reports/transaction safety; PySide6 screens (connection, waiting, login, session, expiry); device identity DPAPI; server-authoritative time; auth/session flows; tests.

### Phase 4 — LAN Monitoring, Sessions and Events
- Computer registry/approval, heartbeat 15s/offline 45s configurable, REST + WS with auth/reconnect, append-only events, connection lost/reconnected without false logout, duplicate-login handling, faculty session scheduling/start/end/extension/termination/cancel/conflict validation, attendance corrections.

### Phase 5 — Windows Kiosk Integration
- Capability detection PowerShell modules, Pro Assigned Access validated path, Education/Enterprise Shell Launcher + AppLocker allowlist, dedicated standard account, rollback/recovery scripts, installer kiosk stage, Windows VM tests/Pester; unsupported edition behavior.
- **Implemented (2026-12-18) as far as verifiable without Education/Enterprise hardware:** pure edition→mode decision logic (`deployment/windows/kiosk/kiosk_logic.py`, unit-tested) mirrored by the PowerShell module (`KARE-ULM-Kiosk.psm1`: plan, AppLocker XML generation, dedicated standard account, supervised `--kiosk` Startup shortcut, guarded Shell Launcher WMI with explicit opt-in + verify/rollback, `Remove-KAREULMKiosk` rollback); student installer gains an unchecked kiosk task using safe defaults; student client `--kiosk` fullscreen flag. CI on `windows-latest` parses all scripts and smoke-tests plan + AppLocker generation (run #10 success). *Still required:* real-issue verification of Shell Launcher/AppLocker enforcement on Education/Enterprise VMs/lab PCs (see `deployment/windows/kiosk/README.md`).

### Phase 6 — Timetable, Reports and Exports
- Regular/custom session generation from timetable, attendance analytics, PDF reports (single student/session/class/subject/date range/semester) with explicit actual vs inferred/missing events, CSV/XLSX exports/imports, branding, tests.
- **Implemented (2026-12-18):** idempotent timetable→scheduled-session generation for a date range (IST times, duplicate-safe); timetable CSV/XLSX import with per-row savepoint errors; attendance analytics endpoint + Reports-page summary distinguishing recorded present/absent/late from unmarked-missing (`inferred` is always 0 — attendance is never fabricated); attendance CSV/PDF/XLSX filtered by session/date range (IST)/class/subject/student; single-student PDF report; students XLSX (students + enrollments). Tests in `backend/tests/test_phase6_reports.py`. **Clash detection (added 2026-12-18):** `GET /api/academic/timetable/clashes` reports lab/faculty/class overlaps pairwise; session generation skips occurrences clashing with existing scheduled/active sessions (same lab or same faculty) and returns them as `clashes` with the conflicting session identified (touching slots do not clash).

### Phase 7 — Semester Management
- Semester creation/activation, imports for students/faculty/classes/subjects/schedules, enrollment/assignment updates, historical preservation, export/import round-trip and rollover tests.
- **Implemented (2026-12-18):** one-active-semester-per-academic-year activation (`POST /api/academic/semesters/{id}/activate`, `GET .../active`); idempotent rollover copying class sections, faculty assignments, student enrollments and timetable entries to a target semester without modifying source history; semester package export/import (one workbook: Semester, ClassSections, Subjects, Practicals, FacultyAssignments, Timetable, Enrollments) with new-year/semester overrides and re-import idempotency, tested round-trip. Admin page gains semester tools (rollover, package download/upload). Distinct from the 6-month build lifecycle (Phase 8 semester cycles), which archives/resets whole builds.

### Phase 8 — Subscription and Licensing
- **Implemented via the adopted semester-build method (2026-12-17):** installation identity, six-calendar-month arithmetic, active/locked/archived/superseded states, full progress/countdown in portal + health + student client, `SEMESTER_LOCKED` enforcement (students blocked; admin/faculty archive/backup/export remain), automatic verified archive to a local folder, archive-and-reset to a fresh semester, new-build rollover via stamped `PRODUCT_BUILD_ID`, portal semester UI (banner, locked screen, Settings & Backups), and tests for expiry-boundary, lock, archive integrity, failed-archive abort, reset and rollover.
- **Implemented additionally (2026-12-18):** vendor Ed25519 licence manager (`vendor/licence_manager.py`: keygen/issue/renew/suspend/revoke; private key gitignored and vendor-only), backend public-key verification (`LICENCE_PUBLIC_KEY`), offline `.ulic` import bound to installation/lab with computer-limit check, grace period (`LICENCE_GRACE_DAYS`), persistent clock high-water-mark rollback guard with audit, Admin-page licence card, and tamper/wrong-installation/expired/over-limit/clock tests (`backend/tests/test_licence.py`). A valid licence extends operation past semester-build expiry without reinstall.

### Phase 9 — Installation and Deployment
- PyInstaller builds, Inno Setup faculty/student installers, Task Scheduler supervisor/startup/firewall, first-run wizard, student kiosk stage integration, upgrade/migration path, removal/rollback, unsigned/signed installer documentation, Windows build verification.
- **Implemented (2026-12-18):** first-run wizard in the dashboard — a fresh install's login page detects zero administrator accounts (`GET /api/v1/setup/status`) and shows create-administrator setup (default name Srinath V V, username `admin`, show/hide password, optional vendor licence public key stored in DB settings and honoured by licence verification); `POST /api/v1/setup/admin` refuses once any administrator exists and signs the new admin straight in. Verified live on a fresh database (wizard → dashboard as Administrator). Installer signing notes in `docs/windows-testing.md` (unsigned by default; `signtool` commands for a code-signing certificate).

### Phase 10 — QA and Acceptance
- Multi-computer LAN test: startup, login, publish/start/end, attendance, disconnection, server shutdown/recovery, kiosk activation/recovery, subscription expiry/offline renewal, semester rollover, app upgrade, backup/restore. Document evidence and known limitations.
- **Completed (2026-12-18), evidence in `docs/qa-acceptance.md`:** backend 64 passed/1 skipped, student 14, launcher+kiosk 12, dashboard build, fresh + upgrade-path migrations (0005→head preserves data/logins), live 40/40-check acceptance E2E (wizard → sheets → student login/attendance → restart recovery → expiry lock/auto-archive → licence unlock → rollover), and Windows CI runs #6–#16 green. Honest partials: physical multi-PC LAN and real Education/Enterprise kiosk activation still need lab hardware.

---

## Technical Limitations (stated honestly before implementation)

1. **Windows binaries/installers and kiosk behavior cannot be cross-built or fully tested on Linux.** Python logic/scripts can be unit-tested here, but final `.exe` and kiosk compatibility/recovery require Windows build machines and real Windows VMs/devices.
2. **Unpackaged Win32 PySide6 app + Assigned Access support varies by Windows edition/build.** Compatibility must be probed; some Pro builds may not support the desired kiosk; installer must not force unsupported settings.
3. **Registration-number-as-password is inherently weak** because registration numbers are often public/guessable. It is implemented only because the specification requires it, with rate limiting, device/assignment checks and warnings; stronger password/reset flow recommended.
4. **Offline licensing cannot be absolutely tamper-proof.** A local administrator with physical/OS access can modify clock/files/DB. Ed25519 signatures + installation binding + clock high-water marks + audit are reasonable mitigations, not impossibility.
5. **Revocation/suspension is not instantaneous offline.** It applies when the signed replacement `.ulic` is imported into the lab; no internet push exists.
6. **Plain HTTP on trusted LAN unless TLS is enabled.** Local TLS certificate issuance/pinning is feasible but adds setup complexity; documented risk until implemented.
7. **Single faculty computer is a single point of failure.** Supervision and backups reduce downtime/risk, but no high-availability server exists in the specified architecture. Local backups on same disk are not disaster recovery; admin should copy backups offline.
8. **Client-side physical events can be ambiguous.** Power loss/network loss cannot be reliably distinguished from shutdown; system records only reliably observed events and never fabricates logout/shutdown times.
9. **SQLite heartbeats storage growth.** Heartbeats should be sampled/rolled up while preserving attendance/event history; retain complete attendance events, document heartbeat retention.
10. **No internet/time server assumed.** Faculty clock must be manually correct; clock rollback guard can only compare against locally stored high-water marks.

---

## Decisions and Open Items

1. **Codebase strategy — approved:** evolve the existing repository (preserve working modules/tests, keep KARE branding, add new schema via additive Alembic migrations and preserve existing KARE data); no clean-slate rewrite.
2. **Branding — approved and implemented in Phase 1:** **KARE ULM only** with official KARE logo. The private About pop-up copyright/ownership and Help/update/maintenance/renewal section are implemented.
3. **Initial student password — open:** confirm initial password equals registration number (weak, documented, forced-change supported) or use admin-provided/password-reset credential instead.
4. **Pro edition fallback:** when Pro build cannot kiosk an unpackaged Win32 PySide6 exe, should the installer (a) refuse kiosk configuration and allow app-only, or (b) offer an approved non-kiosk supervised startup mode? Recommendation: allow app-only/approved alternate, never force unsupported OS kiosk settings.
5. **Licence computer limit:** reject licence import if `max_computers` is below currently approved computer count (admin must revoke excess first), or allow import and block excess/new approvals? Recommendation: reject with clear error.
6. **Existing data migration:** is there an existing KARE database that must be migrated into the new baseline, or is this a fresh baseline? If migration is required, specify source version/sample schema for a migration tool.
7. **Owner name spelling and copyright year — open:** document and software currently use **Srinath Vatchavari Venkateshan** and copyright year `2026`. Confirm this exact spelling for the About copyright/ownership notice and Help contact, and whether the copyright year should remain fixed at 2026 or auto-update. Also provide optional support email/phone if those should appear in Help; otherwise only the name is shown.
8. **Existing data migration — open:** if an existing KARE lab database is in use, confirm its version/sample schema for the migration path. Current migrations are additive and preserve existing tables; a destructive baseline reset is not performed.
