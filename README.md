# KARE ULM System

**KARE ULM System (Kalasalingam University Lab Management System)** is a LAN-first, offline-capable lab computer management platform for university computer labs.

It supports:
- Student PC one-time enrollment and admin approval
- Permanent (academic-year) PC allocation
- Temporary (one practical session) PC replacement
- BookMyShow-style PC grid for faculty/admin
- Attendance/session records, reports, and audit logging
- Windows device command queue (predefined commands only)
- Local LAN sync foundation (outbox/worker)
- Two Windows desktop apps (Student Kiosk, Faculty/Admin Lab Console) + a protected landing/download page

> Designed for local lab networks. Normal operation does not require internet.

---

## 1. Architecture (simple)

**Modular monolith (not microservices):**
- **Backend (authoritative):** Node.js + Express + TypeScript + MongoDB (Mongoose)
- **Student Kiosk app:** React + Vite + Tauri (Windows desktop, fullscreen kiosk)
- **Lab Console app:** React + Vite + Tauri (Windows desktop, faculty/admin)
- **Landing page:** static HTML (Netlify) with server-side Basic Auth (Edge Function)
- **Windows management:** PowerShell scripts/policies (IT-reviewed)

**Source of truth:** backend + MongoDB.  
**UI is not a security boundary.** Real enforcement is done by backend RBAC/auth + Windows/IT policy + device enrollment/approval.

---

## 2. Repository structure

```text
apps/
  api/                 # Express + MongoDB backend (main server)
  lab-console/         # Faculty/Admin desktop app (Tauri + React)
  student-kiosk/       # Student desktop kiosk app (Tauri + React)
  landing/             # Netlify landing/download page (protected)
packages/
  contracts/           # Shared Zod contracts/types
windows-management/    # Windows/PowerShell scripts (enrollment, kiosk, policies)
deployment/windows/    # Windows deployment scripts, checklist, cert/replica helpers
docs/                  # Design docs (DB, security, Windows management)
.github/workflows/     # GitHub Actions (Windows installer builds)
```

---

## 3. Apps and who uses them

### Student Kiosk (`apps/student-kiosk`)
- For **student lab PCs only**.
- One-time device enrollment request (lab + hostname + device id + admin-issued enrollment code).
- Shows device status (no fake session data).
- Fullscreen/kiosk behavior is configured in Tauri and must be enforced by Windows/IT policy for real lockdown.

### Faculty/Admin Lab Console (`apps/lab-console`)
- For **faculty/admin** on lab control PC (or authorized admin machine).
- Login (JWT cookie session).
- BookMyShow-style PC grid (status view/select).
- Create enrollment code, approve/reject enrollment requests.
- Create permanent assignments and temporary (one-session) replacements.
- Admin CRUD: departments, classes, students, faculty users, settings, academic years, practical sessions.
- Export PC condition report (HTML/PDF-print view).

### Landing page (`apps/landing`)
- Public-hosted download page, but protected by **Netlify Edge Basic Auth**.
- Contains Student Kiosk and Lab Console installer downloads.
- Set `LANDING_USER` and `LANDING_PASSWORD` in Netlify env vars.

---

## 4. Backend (API) features

Base URL (default local): `http://127.0.0.1:3001`

### Main modules
- **Auth/RBAC**: login/logout/me, roles `SUPER_ADMIN`, `FACULTY`, `STUDENT`
- **Labs/Computers**: lab create/get/patch, computers list/register
- **Enrollment**: admin creates one-time enrollment code; device submits request; admin approves/rejects
- **Device auth**: device token-hash bootstrap + mTLS certificate fingerprint mode (production path)
- **Device commands**: queue/list/ack predefined commands (no arbitrary shell)
- **Device config**: device config pull endpoint
- **Allocations**: academic years, practical sessions, permanent assignments, temporary one-session assignments
- **Reports**: PC condition report (`json|csv|html`)
- **Events/Sync**: event ingest (idempotent), sync outbox worker (retry/backoff/ack)
- **Admin CRUD**: departments, classes, students, faculty, settings

### Important security rules
- Backend validates all sensitive actions (UI is not trusted).
- Enrollment code is random, short-lived, single-use (hash stored).
- Device enrollment requires Super Admin approval.
- Device command execution must be predefined/audited (no arbitrary command execution).
- CORS/same-origin protections and rate limiting are enabled.
- Passwords are hashed (bcrypt). JWT stored in httpOnly cookie.

---

## 5. Prerequisites

### For local development
- Node.js LTS (18+ recommended)
- npm
- MongoDB Community Edition (local)

### For Windows installer builds
- GitHub Actions (Windows runner) **or** a Windows IT machine with:
  - Node.js LTS
  - Rust toolchain (stable)
  - Visual Studio Build Tools (C++)
  - WebView2 Runtime

No Docker required.

---

## 6. Local setup (development)

### 1) Install dependencies
```bash
npm install
```

### 2) Configure environment
```bash
cp .env.example .env
```
Edit `.env` (minimum):
- `MONGODB_URI`
- `JWT_SECRET` (long random value)
- `CORS_ORIGIN` (include local app ports)
- `SEED_ADMIN_IDENTITY` / `SEED_ADMIN_PASSWORD` (for seed script)

### 3) Start MongoDB locally
Make sure MongoDB is running on `127.0.0.1:27017` (or your configured URI).

### 4) Start backend API
```bash
npm run dev:api
```
API health: `http://127.0.0.1:3001/api/health`

### 5) Seed an admin user (first time)
```bash
npm run seed:admin --workspace apps/api
```

### 6) Run desktop UIs (dev)
Lab Console:
```bash
cd apps/lab-console
npm install
npm run dev
```

Student Kiosk:
```bash
cd apps/student-kiosk
npm install
npm run dev
```

---

## 7. Environment variables (backend)

See `.env.example`. Key variables:

- `LAB_ID`, `LAB_NAME` - lab identity
- `API_HOST`, `API_PORT` - API bind
- `CORS_ORIGIN` - comma-separated allowed origins
- `MONGODB_URI` - MongoDB connection
- `JWT_SECRET` - JWT signing secret (required, strong)
- `AUTH_COOKIE_NAME`, `AUTH_SESSION_HOURS`
- `SEED_ADMIN_IDENTITY`, `SEED_ADMIN_PASSWORD`
- `TRUST_DEVICE_CERT_HEADER`, `DEVICE_CERT_HEADER` - mTLS fingerprint trust (behind reverse proxy)
- `SYNC_WORKER_ENABLED`, `SYNC_INTERVAL_MS`, `SYNC_PEER_TOKEN` - LAN sync worker
- `MONGO_TRANSACTIONS` - set `true` when using replica set

---

## 8. Core workflows

### A) One-time device enrollment
1. Super Admin logs into Lab Console.
2. Super Admin creates an enrollment code for a lab.
3. Student Kiosk app submits enrollment request (lab ID, hostname, device ID, enrollment code).
4. Super Admin approves/rejects request in Lab Console.
5. On approval, device/computer record is created/linked. Device receives permanent identity.

### B) Permanent PC assignment (academic year)
1. Admin/faculty creates academic year.
2. Admin/faculty selects a PC in the grid and assigns a student.
3. Backend enforces conflict checks (one active assignment per student/computer/academic year).

### C) Temporary one-session replacement
1. Create a practical session.
2. Select replacement PC and assign temporary mapping for that session only.
3. Original permanent assignment remains unchanged.

### D) PC condition report
- Lab Console export button opens report endpoint (`/api/labs/:labId/computers/condition?format=html`)
- Also supports `json` and `csv`.

---

## 9. Device auth and mTLS (production)

### Current supported modes
- **TOKEN_HASH** (bootstrap/dev fallback): device uses enrollment/device token hash.
- **MTLS_CERT** (production target): reverse proxy validates client cert and forwards fingerprint; backend verifies fingerprint.

### Production mTLS flow (recommended)
1. Approve device enrollment.
2. Issue per-device cert/key from KARE IT CA.
3. Store private key securely on Windows (cert store / DPAPI-protected).
4. Register cert fingerprint in backend:
   - `POST /api/device-enrollment/devices/:computerId/cert`
5. Configure reverse proxy to require client cert and forward fingerprint header.
6. Set:
   - `TRUST_DEVICE_CERT_HEADER=true`
   - `DEVICE_CERT_HEADER=x-client-cert-sha256` (or your proxy header)
7. Revoke with:
   - `POST /api/device-enrollment/devices/:computerId/revoke-cert`

Template: `deployment/windows/certs/provision-device-cert.ps1`

---

## 10. LAN sync (lab-to-lab) foundation

- Outbox/inbox models and event ingestion are implemented.
- Worker: `apps/api/src/services/sync-worker.ts`
- Enable with:
  - `SYNC_WORKER_ENABLED=true`
  - `SYNC_INTERVAL_MS=15000`
  - `SYNC_PEER_TOKEN=...`
- Register peers in `lab_peers` collection.
- Worker retries with backoff and marks dead events after max attempts.
- Event ingest is idempotent (duplicate-safe).

---

## 11. Windows deployment (no Docker)

See:
- `deployment/windows/README.md`
- `deployment/windows/PRODUCTION-CHECKLIST.md`
- `deployment/windows/build-local.ps1`
- `deployment/windows/setup-mongo-replica.ps1`
- `deployment/windows/backup-mongodb.ps1`

### Typical deployment
- **Lab server PC:** Node.js + MongoDB + API service (local LAN)
- **Faculty/Admin PC:** install Lab Console (`.exe`)
- **Student PCs:** install Student Kiosk (`.exe`)

### Build installers
- GitHub Actions workflow: `.github/workflows/build-windows-installers.yml`
- Local Windows build: `deployment/windows/build-local.ps1`

---

## 12. Landing page / Netlify

`apps/landing/` is static and deploy-ready.

- Server-side Basic Auth via Netlify Edge Function (`apps/landing/netlify/edge-functions/basic-auth.js`)
- Configure Netlify env vars:
  - `LANDING_USER`
  - `LANDING_PASSWORD`
- Deploy `apps/landing` as site base directory.

This is for download access control. Real system security is still enforced by backend + device enrollment + Windows policy.

---

## 13. Windows kiosk enforcement (important)

A browser/app alone cannot fully prevent OS-level actions. For real student kiosk lockdown, use IT-approved Windows controls:
- Assigned Access / Shell Launcher (Windows edition dependent)
- Tauri fullscreen kiosk build
- Policy restrictions (Task Manager/lock/sign-out as approved)
- Auto-start tasks/services
- Browser/Edge policies if browser mode is used

Scripts/templates are in `windows-management/` and must be tested on real lab PCs by IT.

---

## 14. Testing

Run API tests:
```bash
npm run test
```

Current tests include state validation tests and a skipped-by-default Mongo integration/concurrency test:
- `apps/api/tests/integration-allocation-concurrency.test.ts` (runs when `MONGODB_URI_TEST` is set)

---

## 15. Known limitations / production notes

- Actual Windows installer builds require Windows runners/machines (GitHub Actions workflow provided).
- Real mTLS requires certificate issuance and trusted proxy configuration on deployment network.
- Mongo transactions require replica set (`MONGO_TRANSACTIONS=true` recommended).
- Kiosk lockdown must be validated on real Windows lab PCs with IT policy.
- This repo includes installer binaries in `apps/landing/downloads/` for convenience; for production you may prefer GitHub Releases or a secured artifact store.

---

## 16. Safety / operational notes

- Do **not** expose MongoDB directly to student PCs.
- Do **not** hardcode secrets in frontend code.
- Rotate any tokens/credentials that were shared in chat/logs.
- Use HTTPS on LAN (local CA) for production.
- Keep backups and test restore (`deployment/windows/backup-mongodb.ps1`).

---

## 17. License / ownership

Internal university project (Kalasalingam University). Add your official license/policy notice here if required.
