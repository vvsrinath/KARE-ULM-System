# KARE ULM Production Checklist (No Docker)

## 1. MongoDB (local, hardened)
- Install MongoDB Community Edition on lab server PC.
- Enable authentication and create least-privilege app user.
- For **transaction support** (recommended for allocation atomicity), run MongoDB as a replica set (single-node replica set is enough).
  - `mongod --replSet rs0 --dbpath <path>`
  - `mongosh --eval "rs.initiate()"`
  - Set `MONGODB_URI=mongodb://user:pass@127.0.0.1:27017/unilab_access?replicaSet=rs0&authSource=admin`
  - Set `MONGO_TRANSACTIONS=true`
- Without replica set, app falls back to non-transactional writes (unique indexes still protect key conflicts).

## 2. HTTPS (LAN)
- Use a local CA (KARE IT CA) and issue a server cert for the lab server hostname/IP.
- Run API behind Caddy/Nginx/Windows reverse proxy with TLS.
- Set `CORS_ORIGIN` to the exact console/kiosk origins.
- Install CA trust on lab PCs (Group Policy).

## 3. Device auth / mTLS (replace token-hash foundation)
- Current foundation: one-time enrollment code + device token hash.
- Production target: per-device certificate/private key.
  1. Approve enrollment request in console.
  2. Provision device cert/key on student PC (Windows cert store / DPAPI-protected file).
  3. Register cert fingerprint via `POST /api/device-enrollment/devices/:computerId/cert`.
  4. Configure reverse proxy to require client cert and forward `x-client-cert-sha256` to API.
  5. Set `TRUST_DEVICE_CERT_HEADER=true` and `DEVICE_CERT_HEADER=x-client-cert-sha256`.
  6. Set device `authMode=MTLS_CERT`.
- Revoke lost device cert via `POST /api/device-enrollment/devices/:computerId/revoke-cert`.

## 4. Backups / monitoring
- Schedule `deployment/windows/backup-mongodb.ps1` daily (Task Scheduler).
- Store backups on separate disk and periodically test restore.
- Monitor API `/api/health` and disk/memory/service status.
- Forward logs to local file/Windows Event Log (configure service wrapper).

## 5. Windows kiosk enforcement (IT-approved, real PCs)
- Student kiosk: use Tauri release build + Windows Assigned Access / Shell Launcher.
- Apply Chrome/Edge policies (if browser mode used): disable DevTools, disable extensions, restrict URLs.
- Use Task Scheduler/agent service for heartbeat and allowed command execution.
- Only predefined commands (shutdown/restart/lock/logoff/sync/refresh) — no arbitrary shell.
- Test on real lab PCs before rollout.

## 6. LAN sync
- Set `SYNC_WORKER_ENABLED=true` on server.
- Register peers in `lab_peers` collection (baseUrl, labId, enabled).
- Use `SYNC_PEER_TOKEN` / mTLS between lab servers.
- Worker retries with backoff and marks dead-letter after max attempts.

## 7. Installers
- GitHub Actions: `.github/workflows/build-windows-installers.yml` (cloud build).
- Local/offline: `deployment/windows/build-local.ps1` on prepared Windows IT machine.
- Place built MSI/EXE in `apps/landing/downloads/` before Netlify deploy.
