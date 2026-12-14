# KARE ULM System — Kalasalingam University

KARE University Lab Management System (KARE ULM System): a lightweight, local-first laboratory computer management, attendance, allocation, and controlled-access platform.

## Current phase

Phase 0 includes:

- Kalasalingam University-branded React + Vite PWA prototype
- Admin, faculty preview, student preview, and computer demo screens
- Minimal Express API health endpoint
- Shared TypeScript contracts
- Static-only PWA shell caching
- Architecture and security documentation

This is a frontend and foundation prototype. It does not authenticate users, write to MongoDB, enforce Windows restrictions, or send management commands.

## Run

```bash
npm install
npm run dev
npm run dev:api
```

Open the Vite URL and API health endpoint:

```text
http://localhost:5173
http://127.0.0.1:3001/api/health
```

## Build and test

```bash
npm run build
npm run test
npm run typecheck
```

## Security boundary

The browser is not an operating-system security boundary. React and full-screen Chrome cannot prevent browser exit, restrict installed applications, or guarantee Windows session locking. Those controls require university-approved Windows account and management configuration.

## Branding

`public/university-logo.svg` is the working university identity asset for this build. If the supplied banner image must be used exactly, place the approved source image in `public/` and update the manifest and brand markup.

## Deployment model (no Docker)

Docker is not used (heavy). Recommended:
- **Lab Server PC:** install Node.js LTS + MongoDB Community once, run KARE ULM API as a Windows service/task.
- **Faculty/Admin PC:** install one **KARE ULM Lab Console** desktop installer (Tauri bundle).
- **Student PCs:** install one **KARE ULM Student Kiosk** desktop installer (Tauri bundle), one-time enrollment.

See `deployment/windows/README.md`.
