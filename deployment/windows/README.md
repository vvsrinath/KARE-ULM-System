# KARE ULM System — Windows Deployment (No Docker)

Docker is not used (too heavy for lab machines). Use native Windows installers/services.

## Recommended setup (one-time per lab)

### 1) Lab Server PC (one PC per lab)
Install once:
- MongoDB Community Edition (local service)
- Node.js LTS
- KARE ULM API (this repo `apps/api`)
- KARE ULM Web/Lab Console build

Use `Setup-LabServer.ps1` (IT/admin) to:
- check Node/Mongo
- install npm dependencies (offline bundle or local cache)
- create `.env`
- seed Super Admin
- register Windows Scheduled Task/service for API auto-start

### 2) Faculty/Admin Main PC
Install one desktop app:
- **KARE ULM Lab Console** (Tauri installer `.msi/.exe`)
- Includes UI bundle; no Node/Mongo required on this PC.
- Connects to local lab server URL (LAN).

### 3) Student PCs
Install one desktop app:
- **KARE ULM Student Kiosk** (Tauri installer `.msi/.exe`)
- Includes UI bundle; no Node/Mongo required.
- Full-screen kiosk mode (Windows policy/Assigned Access + Tauri config).
- One-time enrollment only.

## Single installer option (recommended for users)
Use one Windows installer (`KARE-ULM-Setup.exe`) built with Inno Setup/Tauri bundling:
- Student PC: install **Student Kiosk** component only.
- Faculty/Admin main PC: install **Lab Console** component.
- Lab Server PC: install **Server** component (+ Node.js LTS + MongoDB Community prerequisites).

True one-click "everything" on a fresh PC requires bundling Node.js, MongoDB, and WebView2 runtimes (IT-approved). Template: `deployment/windows/KARE-ULM-Installer.iss`.

## Offline dependency strategy
- Build installers on an IT build machine.
- Bundle npm dependencies using `npm ci` with local cache/mirror.
- Install MongoDB/Node/WebView2 from offline installers.
- No internet required during normal lab operation.
