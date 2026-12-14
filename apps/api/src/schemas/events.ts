import { z } from 'zod'

export const eventTypeSchema = z.enum([
  'STUDENT_REGISTERED',
  'STUDENT_LOGIN_RECORDED',
  'COMPUTER_REGISTERED',
  'COMPUTER_STATUS_CHANGED',
  'COMPUTER_HEARTBEAT',
  'ATTENDANCE_RECORDED',
  'PRACTICAL_SESSION_UPDATED',
  'PERMANENT_ASSIGNMENT_CHANGED',
  'TEMPORARY_ASSIGNMENT_CHANGED',
  'MAINTENANCE_UPDATED',
  'WINDOWS_POLICY_STATUS_UPDATED',
  'LAB_SYNC_EVENT'
])

export const eventEnvelopeSchema = z.object({
  schemaVersion: z.literal(1),
  eventId: z.string().min(8).max(128),
  eventType: eventTypeSchema,
  sourceLabId: z.string().min(1).max(64),
  sourceDeviceId: z.string().min(1).max(64).optional(),
  timestamp: z.string().datetime({ offset: true }),
  payload: z.record(z.string(), z.unknown())
})

export type EventEnvelope = z.infer<typeof eventEnvelopeSchema>

export const computerStatusPayloadSchema = z.object({
  computerId: z.string().min(1),
  status: z.enum(['AVAILABLE', 'OCCUPIED', 'RESERVED', 'MAINTENANCE', 'OFFLINE', 'DISABLED', 'LOCKED']),
  reason: z.string().max(300).optional()
})

export const heartbeatPayloadSchema = z.object({
  computerId: z.string().min(1),
  status: z.enum(['CONNECTED', 'WARNING', 'OFFLINE']).default('CONNECTED'),
  agentVersion: z.string().max(40).optional(),
  configVersion: z.number().int().nonnegative().optional()
})

export const attendancePayloadSchema = z.object({
  studentId: z.string().min(1),
  practicalSessionId: z.string().min(1).optional(),
  computerId: z.string().min(1).optional(),
  type: z.enum(['CHECK_IN', 'CHECK_OUT', 'PRESENT', 'ABSENT', 'CORRECTION']),
  occurredAt: z.string().datetime({ offset: true })
})

export const temporaryAssignmentPayloadSchema = z.object({
  temporaryAssignmentId: z.string().min(1),
  studentId: z.string().min(1),
  permanentAssignmentId: z.string().min(1),
  originalComputerId: z.string().min(1),
  temporaryComputerId: z.string().min(1),
  practicalSessionId: z.string().min(1),
  action: z.enum(['CREATED', 'EXPIRED', 'CANCELLED', 'COMPLETED']),
  reason: z.string().min(3).max(300)
})

export const permanentAssignmentPayloadSchema = z.object({
  assignmentId: z.string().min(1),
  studentId: z.string().min(1),
  computerId: z.string().min(1),
  academicYearId: z.string().min(1),
  action: z.enum(['CREATED', 'REPLACED', 'ENDED', 'CANCELLED']),
  reason: z.string().max(300).optional()
})

export const windowsPolicyStatusPayloadSchema = z.object({
  computerId: z.string().min(1),
  policyId: z.string().min(1),
  desiredConfigVersion: z.number().int().nonnegative(),
  appliedConfigVersion: z.number().int().nonnegative().optional(),
  applyResult: z.enum(['PENDING', 'APPLIED', 'FAILED', 'OFFLINE', 'REQUIRES_RESTART']),
  error: z.string().max(500).optional()
})

export const eventPayloadSchemas = {
  STUDENT_REGISTERED: z.object({ studentId: z.string(), registrationNumber: z.string(), fullName: z.string() }),
  STUDENT_LOGIN_RECORDED: z.object({ studentId: z.string(), computerId: z.string().optional(), result: z.enum(['SUCCESS', 'FAILED']) }),
  COMPUTER_REGISTERED: z.object({ computerId: z.string(), labId: z.string(), hostname: z.string().optional() }),
  COMPUTER_STATUS_CHANGED: computerStatusPayloadSchema,
  COMPUTER_HEARTBEAT: heartbeatPayloadSchema,
  ATTENDANCE_RECORDED: attendancePayloadSchema,
  PRACTICAL_SESSION_UPDATED: z.object({ practicalSessionId: z.string(), status: z.enum(['SCHEDULED', 'ACTIVE', 'COMPLETED', 'CANCELLED']) }),
  PERMANENT_ASSIGNMENT_CHANGED: permanentAssignmentPayloadSchema,
  TEMPORARY_ASSIGNMENT_CHANGED: temporaryAssignmentPayloadSchema,
  MAINTENANCE_UPDATED: z.object({ maintenanceId: z.string(), computerId: z.string(), status: z.enum(['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CANCELLED']) }),
  WINDOWS_POLICY_STATUS_UPDATED: windowsPolicyStatusPayloadSchema,
  LAB_SYNC_EVENT: z.object({ sourceEventId: z.string(), aggregateType: z.string(), aggregateId: z.string() })
} as const

export function validateEventPayload(eventType: EventEnvelope['eventType'], payload: unknown) {
  return eventPayloadSchemas[eventType].safeParse(payload)
}
