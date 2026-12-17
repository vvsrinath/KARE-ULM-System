# KARE ULM Vendor Licence Manager — VENDOR ONLY

This folder issues signed offline licence files (`.ulic`) for KARE ULM
lab installations. **Never install this on a university/lab PC and
never commit the private signing key.**

## Setup (once, on the vendor computer)

```bash
python vendor/licence_manager.py keygen --out-dir vendor-keys
```

- `vendor-keys/private.pem` — **SECRET**. Keep it offline/backup only.
  It is gitignored; never commit, email or share it.
- `vendor-keys/public.b64` — give to the lab backend as
  `LICENCE_PUBLIC_KEY` (environment variable). Only the public key
  ever reaches a lab PC.

## Issue / renew a 6-month licence

```bash
python vendor/licence_manager.py issue \
  --private-key vendor-keys/private.pem \
  --installation-id inst_... \
  --lab-id lab-01 \
  --months 6 --max-computers 60 \
  --out licence.ulic
```

The administrator imports the `.ulic` file in the dashboard
(Admin → Licence). The backend verifies the Ed25519 signature,
installation/lab binding, validity window and computer limit.
Previous licences are superseded automatically.

## Suspend / revoke

```bash
python vendor/licence_manager.py suspend \
  --private-key vendor-keys/private.pem \
  --installation-id inst_... --lab-id lab-01 \
  --license-id LIC-... --out suspend.ulic
```

`revoke` works the same way. Importing a suspend/revoke file locks
student work again immediately (recovery/archive access remains).

## Grace period and clock protection (backend)

- `LICENCE_GRACE_DAYS` (default `0`): days after licence expiry during
  which the licence still counts as valid (status shows the grace).
- Clock rollback guard: the backend stores a persistent
  high-water-mark timestamp; if the faculty PC clock is wound back,
  expiry checks use the high-water mark and audit the rollback.

## Honest limits

Offline signing prevents casual forgery/tampering of licence files.
A local administrator with full control of the faculty PC can still
modify files/clocks/databases — signatures + installation binding +
audit logging make bypass visible and harder, not impossible.
Revocation takes effect when the signed file is imported (no internet).
