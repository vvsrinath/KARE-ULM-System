import { randomUUID } from 'node:crypto'
import { Router } from 'express'
import { z } from 'zod'
import { canTransitionSession } from '../config/session-state.js'
import { requireAuth, requireLabAccess, requireRole } from '../middleware/auth.js'
import { AttendanceEvent } from '../models/attendance-event.js'
import { AuditEvent } from '../models/audit-event.js'
import { Computer } from '../models/computer.js'
import { Schedule } from '../models/schedule.js'
import { Session, type SessionStatus } from '../models/session.js'

const scheduleSchema = z.object({
  scheduleId: z.string().trim().min(2).max(50),
  classId: z.string().trim().min(2).max(50),
  facultyId: z.string().trim().min(2).max(50),
  weekday: z.number().int().min(0).max(6),
  startUtc: z.string().datetime(),
  endUtc: z.string().datetime()
}).refine(value => new Date(value.endUtc) > new Date(value.startUtc), { message: 'End time must be after start time' })

const startSchema = z.object({
  scheduleId: z.string().trim().min(2).max(50),
  computerId: z.string().trim().min(2).max(50),
  studentId: z.string().trim().min(2).max(50).optional()
})

const transitionSchema = z.object({
  status: z.enum(['ACTIVE', 'EXPIRING', 'ENDED', 'AWAITING_APPROVAL']),
  reason: z.string().trim().min(3).max(300).optional()
})

export const sessionsRouter = Router()

sessionsRouter.post('/:labId/schedules', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = scheduleSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Schedule details are invalid.' } })

    const exists = await Schedule.findOne({ scheduleId: parsed.data.scheduleId })
    if (exists) return response.status(409).json({ error: { code: 'SCHEDULE_EXISTS', message: 'A schedule with this ID already exists.' } })

    const schedule = await Schedule.create({
      ...parsed.data,
      labId: request.params.labId,
      startUtc: new Date(parsed.data.startUtc),
      endUtc: new Date(parsed.data.endUtc)
    })
    response.status(201).json({ schedule })
  } catch (error) { next(error) }
})

sessionsRouter.get('/:labId/schedules', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const schedules = await Schedule.find({ labId: request.params.labId, active: true }).sort({ weekday: 1, startUtc: 1 }).lean()
    response.json({ schedules })
  } catch (error) { next(error) }
})

sessionsRouter.post('/:labId/sessions/start', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const parsed = startSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Session details are invalid.' } })

    const now = new Date()
    const schedule = await Schedule.findOne({ scheduleId: parsed.data.scheduleId, labId: request.params.labId, active: true })
    if (!schedule) return response.status(404).json({ error: { code: 'SCHEDULE_NOT_FOUND', message: 'Schedule was not found.' } })

    const computer = await Computer.findOne({ computerId: parsed.data.computerId, labId: request.params.labId, active: true })
    if (!computer) return response.status(404).json({ error: { code: 'COMPUTER_NOT_FOUND', message: 'Computer was not found.' } })
    if (computer.status !== 'AVAILABLE') return response.status(409).json({ error: { code: 'COMPUTER_UNAVAILABLE', message: 'Computer is not available for a new session.' } })

    const studentId = request.auth!.role === 'STUDENT' ? request.auth!.sub : parsed.data.studentId
    if (!studentId) return response.status(400).json({ error: { code: 'STUDENT_REQUIRED', message: 'Student ID is required.' } })

    const [studentBusy, computerBusy] = await Promise.all([
      Session.findOne({ studentId, status: 'ACTIVE' }),
      Session.findOne({ computerId: computer.computerId, status: 'ACTIVE' })
    ])
    if (studentBusy || computerBusy) return response.status(409).json({ error: { code: 'ACTIVE_SESSION_EXISTS', message: 'The student or computer already has an active session.' } })

    const sessionId = randomUUID()
    const attendanceEventId = `attendance-checkin-${sessionId}`
    const session = await Session.create({
      sessionId,
      scheduleId: schedule.scheduleId,
      studentId,
      computerId: computer.computerId,
      labId: request.params.labId,
      status: 'ACTIVE',
      startUtc: now,
      endUtc: schedule.endUtc,
      attendanceEventId
    })

    await AttendanceEvent.findOneAndUpdate(
      { eventId: attendanceEventId },
      { $setOnInsert: { eventId: attendanceEventId, labId: request.params.labId, sessionId, studentId, type: 'SESSION_CHECK_IN', occurredAt: now, source: 'LOCAL' } },
      { upsert: true, new: true }
    )

    computer.status = 'OCCUPIED'
    await computer.save()

    await AuditEvent.create({ eventId: randomUUID(), labId: request.params.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'SESSION_STARTED', resourceType: 'SESSION', resourceId: sessionId, occurredAt: now, metadata: { studentId, computerId: computer.computerId } })
    response.status(201).json({ session, attendanceRecorded: true })
  } catch (error) { next(error) }
})

sessionsRouter.patch('/:labId/sessions/:sessionId/status', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const parsed = transitionSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Session transition is invalid.' } })

    const session = await Session.findOne({ labId: request.params.labId, sessionId: request.params.sessionId })
    if (!session) return response.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Session was not found.' } })

    if (request.auth!.role === 'STUDENT' && request.auth!.sub !== session.studentId) {
      return response.status(403).json({ error: { code: 'SESSION_FORBIDDEN', message: 'You cannot change another student session.' } })
    }

    const target = parsed.data.status as SessionStatus
    if (!canTransitionSession(session.status as SessionStatus, target)) {
      return response.status(409).json({ error: { code: 'INVALID_STATE_TRANSITION', message: `Cannot change ${session.status} to ${target}.` } })
    }

    const previousStatus = session.status
    session.status = target
    await session.save()

    if (target === 'ENDED') {
      await AttendanceEvent.findOneAndUpdate(
        { eventId: `attendance-checkout-${session.sessionId}` },
        { $setOnInsert: { eventId: `attendance-checkout-${session.sessionId}`, labId: session.labId, sessionId: session.sessionId, studentId: session.studentId, type: 'SESSION_CHECK_OUT', occurredAt: new Date(), source: 'LOCAL' } },
        { upsert: true, new: true }
      )
      await Computer.updateOne({ computerId: session.computerId, labId: session.labId }, { $set: { status: 'AVAILABLE' } })
    }

    await AuditEvent.create({ eventId: randomUUID(), labId: session.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'SESSION_STATUS_CHANGED', resourceType: 'SESSION', resourceId: session.sessionId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { previousStatus, status: target } })
    response.json({ session })
  } catch (error) { next(error) }
})

sessionsRouter.get('/:labId/sessions/own', requireAuth, requireLabAccess, requireRole('STUDENT'), async (request, response, next) => {
  try {
    const sessions = await Session.find({ labId: request.params.labId, studentId: request.auth!.sub }).sort({ startUtc: -1 }).limit(20).lean()
    response.json({ sessions })
  } catch (error) { next(error) }
})
