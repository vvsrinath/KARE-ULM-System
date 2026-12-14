# Authentication Phase

UniLab uses HttpOnly, SameSite=Strict session cookies containing short-lived signed JWT claims. Passwords are hashed with bcrypt cost 12.

Supported roles are SUPER_ADMIN, FACULTY, and STUDENT. Resource-level laboratory checks must use server-held user assignments rather than browser-supplied laboratory IDs.

Mutating browser requests validate allowed Origins. Production requires HTTPS and a secret of at least 32 random characters.

Create an initial Super Admin only through the controlled seed script:

```bash
SEED_ADMIN_IDENTITY=admin@unilab.local SEED_ADMIN_PASSWORD='long-random-password' npm run seed:admin
```

No password is logged or returned by authentication APIs.
