# KARE ULM System — Stage 2 Database Design (MongoDB)

## Scope
Stage 2 design for the KARE University Lab Management System (KARE ULM System). This defines MongoDB collections, relationships, indexes, and integrity rules for a **one-database-per-laboratory-server** deployment.

- Database name (per lab): `unilab_access` (or `kare_ulm_lab01` per deployment convention; configurable via env)
- DB: MongoDB Community Edition (local)
- ODM: Mongoose
- Time: UTC ISO 8601 timestamps (`Date` in Mongo; ISO strings in JSON)
- IDs: Mongo `ObjectId` for internal refs; business IDs (`labId`, `computerId`, `studentId`, etc.) as unique indexed strings

## Design rules
- Separate collections by domain; no giant mixed collection.
- Store references (`ObjectId`/business ID) not duplicated full documents.
- Append-only where required: `audit_logs`, `attendance`, `sync_inbox/outbox` events, assignment history.
- No plaintext passwords/secrets/tokens.
- Backend is authoritative; clients never connect to MongoDB.
- Student PCs never choose/modify assignment.

## Collections

### Identity
#### users
- `_id`, `userId` (unique), `identity` (normalized unique, login id/email/regno), `role` (`SUPER_ADMIN|FACULTY|STUDENT`), `passwordHash`, `studentId?`, `facultyId?`, `labIds[]`, `active`, `failedLoginCount`, `lockedUntil?`, `lastLoginAt?`, `createdAt`, `updatedAt`
- Indexes: `{identity:1}` unique, `{userId:1}` unique, `{role:1,active:1}`, `{labIds:1}`

#### students
- `_id`, `studentId` (unique), `registrationNumber` (normalized unique), `fullName`, `departmentId`, `classId`, `email?`, `registrationStatus` (`PENDING|COMPLETED|VERIFIED|DISABLED`), `registeredAt?`, `userId?`, `createdAt`, `updatedAt`
- Indexes: `{registrationNumber:1}` unique, `{studentId:1}` unique, `{departmentId:1,classId:1}`, `{registrationStatus:1}`

#### faculty
- `_id`, `facultyId` (unique), `userId` (unique), `name`, `departmentId?`, `assignedLabIds[]`, `phone?`, `active`, `createdAt`, `updatedAt`
- Indexes: `{facultyId:1}` unique, `{userId:1}` unique, `{assignedLabIds:1,active:1}`

#### departments
- `_id`, `departmentId` (unique), `code` (unique), `name`, `active`, timestamps
- Indexes: `{departmentId:1}` unique, `{code:1}` unique

#### classes
- `_id`, `classId` (unique), `departmentId`, `academicYearId`, `name`, `section?`, `active`, timestamps
- Indexes: `{classId:1}` unique, `{departmentId:1,academicYearId:1}`, `{academicYearId:1,active:1}`

### Infrastructure
#### labs
- `_id`, `labId` (unique), `code` (unique), `name`, `location?`, `serverHost?`, `active`, timestamps
- Indexes: `{labId:1}` unique, `{code:1}` unique, `{active:1}`

#### computers
- `_id`, `computerId` (unique), `hostname`, `displayName`, `labId`, `room?`, `os?`, `osEdition?`, `osBuild?`, `networkIdentity?`, `enrollmentStatus` (`PENDING|ENROLLED|RETIRED`), `operationalStatus` (`AVAILABLE|OCCUPIED|RESERVED|MAINTENANCE|OFFLINE|DISABLED|LOCKED`), `enabled`, `lastHeartbeatAt?`, `lastKnownIpHash?`, `createdBy`, timestamps
- Indexes: `{computerId:1}` unique, `{labId:1,operationalStatus:1,enabled:1}`, `{labId:1,enrollmentStatus:1}`, `{lastHeartbeatAt:1}`

#### windows_devices
- `_id`, `computerId` (unique), `labId`, `devicePublicId`, `credentialHash` (or cert fingerprint), `enrollmentStatus`, `agentVersion?`, `lastSeenAt?`, `lastConfigVersionApplied?`, `desiredConfigVersion?`, `appliedState` (`PENDING|APPLIED|FAILED|OFFLINE|REQUIRES_RESTART`), `lastError?`, `disabled`, timestamps
- Indexes: `{computerId:1}` unique, `{labId:1,disabled:1}`, `{lastSeenAt:1}`

### Allocation
#### permanent_assignments
- `_id`, `assignmentId` (unique), `studentId`, `computerId`, `labId`, `academicYearId`, `assignedBy`, `validFrom`, `validUntil?`, `status` (`ACTIVE|REPLACED|ENDED|CANCELLED`), `reason?`, `createdAt`, `updatedAt`
- Indexes: `{assignmentId:1}` unique, `{studentId:1,academicYearId:1,status:1}`, `{computerId:1,academicYearId:1,status:1}`, `{labId:1,academicYearId:1,status:1}`, `{validFrom:1,validUntil:1}`
- Integrity: service-level atomic assignment; one active permanent assignment per student per academic year (policy) and one active per computer per academic year. Preserve history (no delete).

#### temporary_assignments
- `_id`, `temporaryAssignmentId` (unique), `studentId`, `permanentAssignmentId`, `originalComputerId`, `temporaryComputerId`, `labId`, `practicalSessionId`, `assignedBy`, `reason`, `validFrom`, `validUntil`, `status` (`ACTIVE|EXPIRED|CANCELLED|COMPLETED`), `createdAt`, `updatedAt`
- Indexes: `{temporaryAssignmentId:1}` unique, `{studentId:1,practicalSessionId:1,status:1}`, `{temporaryComputerId:1,practicalSessionId:1,status:1}`, `{practicalSessionId:1,status:1}`, `{labId:1,status:1,validFrom:1}`
- Integrity: must reference real practical session; no overlap/double booking for same computer+session; original permanent assignment unchanged; expires/completes at session end.

### Operations
#### practical_sessions
- `_id`, `practicalSessionId` (unique), `labId`, `academicYearId`, `departmentId`, `classId`, `subjectCode`, `facultyId`, `sessionDate`, `startUtc`, `endUtc`, `status` (`SCHEDULED|ACTIVE|COMPLETED|CANCELLED`), `createdBy`, timestamps
- Indexes: `{practicalSessionId:1}` unique, `{labId:1,sessionDate:1,startUtc:1}`, `{facultyId:1,startUtc:1}`, `{classId:1,startUtc:1}`, `{labId:1,status:1,startUtc:1}`

#### attendance
- `_id`, `eventId` (unique), `labId`, `practicalSessionId?`, `sessionRecordId?`, `studentId`, `computerId?`, `type` (`CHECK_IN|CHECK_OUT|PRESENT|ABSENT|CORRECTION`), `occurredAt`, `source` (`LOCAL|SYNCED`), `recordedBy?`, `metadata?`
- Indexes: `{eventId:1}` unique, `{studentId:1,occurredAt:-1}`, `{practicalSessionId:1,studentId:1}`, `{labId:1,occurredAt:-1}`

#### sessions
- `_id`, `sessionId` (unique), `labId`, `userId`, `studentId?`, `computerId?`, `practicalSessionId?`, `status` (`ACTIVE|EXPIRING|ENDED|AWAITING_APPROVAL`), `startUtc`, `endUtc`, `endedAt?`, `endReason?`, timestamps
- Indexes: `{sessionId:1}` unique, `{labId:1,status:1,endUtc:1}`, `{studentId:1,startUtc:-1}`, `{computerId:1,startUtc:-1}`, partial unique `{studentId:1,status:1}` where ACTIVE, partial unique `{computerId:1,status:1}` where ACTIVE

#### computer_maintenance
- `_id`, `maintenanceId` (unique), `computerId`, `labId`, `reportedBy`, `assignedTo?`, `status` (`OPEN|IN_PROGRESS|RESOLVED|CANCELLED`), `fault`, `notes?`, `openedAt`, `resolvedAt?`, timestamps
- Indexes: `{maintenanceId:1}` unique, `{computerId:1,status:1,openedAt:-1}`, `{labId:1,status:1}`

### System
#### windows_policies
- `_id`, `policyId` (unique), `scopeType` (`GLOBAL|LAB|COMPUTER`), `labId?`, `computerId?`, `forceMode` (`OFF|ON`), `desiredState`, `appliedState`, `applyResult` (`PENDING|APPLIED|FAILED|OFFLINE|REQUIRES_RESTART`), `configVersion`, `launchUrl`, `browserMode` (`KIOSK|FULLSCREEN|WINDOWED`), `disableDevTools`, `preventClose`, `autoEndOnSessionEnd`, `allowedApplications[]`, `controlledByRoles[]`, `updatedBy`, `reason?`, `lastAppliedAt?`, `lastError?`, timestamps
- Indexes: `{policyId:1}` unique, `{scopeType:1,labId:1,computerId:1}`, `{computerId:1,configVersion:-1}`

#### audit_logs
- `_id`, `eventId` (unique), `labId`, `actorId`, `actorRole`, `action`, `entityType`, `entityId`, `reason?`, `before?`, `after?`, `metadata?`, `occurredAt`
- Indexes: `{eventId:1}` unique, `{labId:1,occurredAt:-1}`, `{entityType:1,entityId:1,occurredAt:-1}`, `{actorId:1,occurredAt:-1}`
- Append-only; no update/delete in normal operation.

#### system_settings
- `_id`, `key` (unique), `scopeType` (`GLOBAL|LAB`), `labId?`, `value` (typed JSON), `updatedBy`, timestamps
- Indexes: `{key:1,scopeType:1,labId:1}` unique

### LAN synchronisation
#### lab_peers
- `_id`, `peerId` (unique), `labId` (unique), `name`, `baseUrl`, `certificateFingerprint`, `enabled`, `lastSeenAt?`, `lastSyncAt?`, timestamps
- Indexes: `{peerId:1}` unique, `{labId:1}` unique, `{enabled:1}`

#### sync_outbox
- `_id`, `eventId` (unique), `eventType`, `schemaVersion`, `sourceLabId`, `aggregateType`, `aggregateId`, `payload`, `payloadHash`, `status` (`PENDING|SENT|ACKED|FAILED|DEAD`), `attemptCount`, `nextAttemptAt?`, `lastAttemptAt?`, `ackedAt?`, `createdAt`
- Indexes: `{eventId:1}` unique, `{status:1,nextAttemptAt:1}`, `{aggregateType:1,aggregateId:1,createdAt:-1}`

#### sync_inbox
- `_id`, `eventId` (unique), `eventType`, `schemaVersion`, `sourceLabId`, `sourceDeviceId?`, `payloadHash`, `receivedAt`, `processedAt?`, `status` (`RECEIVED|PROCESSED|DUPLICATE|REJECTED|FAILED`), `error?`
- Indexes: `{eventId:1}` unique, `{sourceLabId:1,receivedAt:-1}`, `{status:1,receivedAt:-1}`

## Relationships (summary)
- `users.studentId -> students`, `users.facultyId -> faculty`
- `students.departmentId/classId -> departments/classes`
- `faculty.assignedLabIds[] -> labs`
- `computers.labId/windows_devices.computerId -> labs/computers`
- `permanent_assignments.studentId/computerId/labId/academicYearId/assignedBy`
- `temporary_assignments` references permanent assignment, both computers, practical session, student
- `practical_sessions` references lab/year/department/class/faculty
- `attendance/sessions` reference student/computer/session/lab
- `sync_outbox/inbox` reference source lab and aggregate IDs

## Integrity & concurrency
- Use unique indexes for business IDs and event IDs.
- Use partial unique indexes for one active session per student/computer.
- Allocation service must run atomic check-then-write (Mongo transaction on replica set; fallback guarded atomic update + unique constraints on standalone with documented limitation).
- Overlap check for temporary reservations: `newStart < existingEnd && newEnd > existingStart` scoped to computer and active statuses.
- Never delete assignment/audit/attendance history; use status transitions.

## Storage/network optimisation
- Delta event payloads only (no full snapshots except registration/reconciliation).
- Projection + pagination for list endpoints.
- Compact heartbeat (`computerId`, `status`, `configVersion`, `timestamp`).
- Retention: heartbeats short (e.g. 30-90 days), audit/attendance/assignments long-term per university policy.
- Gzip/Brotli for JSON responses/events where supported.

## Stage 2 outcome
Design is ready for implementation in Stage 4 (models/indexes) after Stage 3 event schemas/contracts are approved.
