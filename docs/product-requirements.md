# UniLab Access Product Requirements

UniLab Access manages laboratory computers, schedules, student sessions, attendance, faculty oversight, administrative controls, and authorised inter-lab record exchange.

Phase 0 provides the branded PWA prototype and a minimal local API health endpoint. It is not a production access-control system.

## Computer States

AVAILABLE, AUTHENTICATING, OCCUPIED, EXPIRING, LOCKED, MAINTENANCE, OFFLINE.

## Force Mode States

DISABLED, ENABLE_REQUESTED, ENABLED, DISABLE_REQUESTED, ERROR, UNKNOWN.

The UI must distinguish requested policy state from confirmed Windows enforcement state.
