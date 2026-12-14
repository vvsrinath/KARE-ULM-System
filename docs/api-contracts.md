# Initial API Contracts

## Health

`GET /api/health`

Returns local API and database availability.

## Authentication

- `POST /api/auth/login`
- `GET /api/auth/me`
- `POST /api/auth/logout`

Authentication uses HttpOnly session cookies. Every mutating request is origin-protected.

## Laboratories and Computers

- `GET /api/labs` — Super Admin only
- `POST /api/labs` — Super Admin only
- `GET /api/labs/:labId/computers` — assigned Faculty or Super Admin
- `POST /api/labs/:labId/computers` — Super Admin only
- `PATCH /api/labs/:labId/computers/:computerId/status` — assigned Faculty or Super Admin
- `POST /api/labs/:labId/computers/:computerId/heartbeat` — assigned Faculty or Super Admin in the current foundation

Status changes are validated with an explicit state-transition table. Every accepted state change creates an append-only audit event.

PC-native heartbeat credentials and a Windows-specific acknowledgement protocol remain separate future integration work.

## Standard Error

```json
{
  "error": { "code": "NOT_FOUND", "message": "Human-readable description" },
  "requestId": "uuid",
  "timestamp": "2026-12-14T12:00:00.000Z"
}
```

Phase 0 mock data must never be treated as confirmed backend or Windows state.
