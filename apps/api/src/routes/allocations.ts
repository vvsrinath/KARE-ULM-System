import { randomUUID } from 'node:crypto'
import { Router } from 'express'
import { z } from 'zod'
import { requireAuth, requireLabAccess, requireRole } from '../middleware/auth.js'
import { AcademicYear } from '../models/academic-year.js'
import { AuditEvent } from '../models/audit-event.js'
import { Computer } from '../models/computer.js'
import { PermanentAssignment } from '../models/permanent-assignment.js'
import { PracticalSession } from '../models/practical-session.js'
import { TemporaryAssignment } from '../models/temporary-assignment.js'
import { withOptionalTransaction } from '../db/transaction.js'

export const allocationsRouter = Router()

const academicYearSchema = z.object({
  academicYearId: z.string().min(2).max(64),
  name: z.string().min(4).max(64),
  startDate: z.string().datetime({ offset: true }),
  endDate: z.string().datetime({ offset: true }),
  status: z.enum(['DRAFT', 'ACTIVE', 'CLOSED']).default('DRAFT')
})

allocationsRouter.post('/academic-years', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = academicYearSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Academic year payload is invalid.', details: parsed.error.flatten() } })
    if (parsed.data.status === 'ACTIVE') await AcademicYear.updateMany({ status: 'ACTIVE' }, { $set: { status: 'CLOSED' } })
    const year = await AcademicYear.create({ ...parsed.data, startDate: new Date(parsed.data.startDate), endDate: new Date(parsed.data.endDate), createdBy: request.auth!.sub })
    response.status(201).json({ academicYear: year })
  } catch (error) { next(error) }
})

allocationsRouter.get('/academic-years', requireAuth, async (_request, response, next) => {
  try { response.json({ academicYears: await AcademicYear.find().sort({ startDate: -1 }).lean() }) } catch (error) { next(error) }
})

const permanentSchema = z.object({
  assignmentId: z.string().min(2).max(64),
  studentId: z.string().min(2).max(64),
  computerId: z.string().min(2).max(64),
  labId: z.string().min(2).max(64),
  academicYearId: z.string().min(2).max(64),
  reason: z.string().max(300).optional()
})

allocationsRouter.post('/labs/:labId/permanent-assignments', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = permanentSchema.safeParse({ ...request.body, labId: request.params.labId })
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Permanent assignment payload is invalid.', details: parsed.error.flatten() } })

    const assignment = await withOptionalTransaction(async (session) => {
      const computerQ = Computer.findOne({ computerId: parsed.data.computerId, labId: parsed.data.labId, active: true })
      const computer = await (session ? computerQ.session(session) : computerQ)
      if (!computer) throw Object.assign(new Error('Computer not found in this lab.'), { status: 404, code: 'COMPUTER_NOT_FOUND' })

      const studentQ = PermanentAssignment.findOne({ studentId: parsed.data.studentId, academicYearId: parsed.data.academicYearId, status: 'ACTIVE' })
      const existingStudent = await (session ? studentQ.session(session) : studentQ)
      if (existingStudent) throw Object.assign(new Error('Student already has an active permanent assignment for this academic year.'), { status: 409, code: 'STUDENT_ALREADY_ASSIGNED' })

      const compQ = PermanentAssignment.findOne({ computerId: parsed.data.computerId, academicYearId: parsed.data.academicYearId, status: 'ACTIVE' })
      const existingComputer = await (session ? compQ.session(session) : compQ)
      if (existingComputer) throw Object.assign(new Error('Computer already has an active permanent assignment for this academic year.'), { status: 409, code: 'COMPUTER_ALREADY_ASSIGNED' })

      const created = await PermanentAssignment.create([{ ...parsed.data, assignedBy: request.auth!.sub, validFrom: new Date(), status: 'ACTIVE' }], session ? { session } : {})
      const a = created[0]
      await AuditEvent.create([{ eventId: randomUUID(), labId: parsed.data.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'PERMANENT_ASSIGNMENT_CREATED', resourceType: 'PERMANENT_ASSIGNMENT', resourceId: a.assignmentId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { studentId: a.studentId, computerId: a.computerId, academicYearId: a.academicYearId } }], session ? { session } : {})
      return a
    })
    response.status(201).json({ assignment })
  } catch (error: any) {
    if (error?.status && error?.code) return response.status(error.status).json({ error: { code: error.code, message: error.message } })
    next(error)
  }
})

const tempSchema = z.object({
  temporaryAssignmentId: z.string().min(2).max(64),
  studentId: z.string().min(2).max(64),
  permanentAssignmentId: z.string().min(2).max(64),
  originalComputerId: z.string().min(2).max(64),
  temporaryComputerId: z.string().min(2).max(64),
  practicalSessionId: z.string().min(2).max(64),
  reason: z.string().min(3).max(300)
})

allocationsRouter.post('/labs/:labId/temporary-assignments', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = tempSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Temporary assignment payload is invalid.', details: parsed.error.flatten() } })

    const session = await PracticalSession.findOne({ practicalSessionId: parsed.data.practicalSessionId, labId: request.params.labId })
    if (!session) return response.status(404).json({ error: { code: 'SESSION_NOT_FOUND', message: 'Practical session not found for this lab.' } })

    const conflict = await TemporaryAssignment.findOne({ temporaryComputerId: parsed.data.temporaryComputerId, practicalSessionId: parsed.data.practicalSessionId, status: 'ACTIVE' })
    if (conflict) return response.status(409).json({ error: { code: 'TEMP_COMPUTER_CONFLICT', message: 'Temporary computer is already assigned for this practical session.' } })

    const studentConflict = await TemporaryAssignment.findOne({ studentId: parsed.data.studentId, practicalSessionId: parsed.data.practicalSessionId, status: 'ACTIVE' })
    if (studentConflict) return response.status(409).json({ error: { code: 'STUDENT_TEMP_CONFLICT', message: 'Student already has a temporary assignment for this practical session.' } })

    const temp = await TemporaryAssignment.create({ ...parsed.data, labId: request.params.labId, assignedBy: request.auth!.sub, validFrom: session.startUtc, validUntil: session.endUtc, status: 'ACTIVE' })
    await AuditEvent.create({ eventId: randomUUID(), labId: request.params.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'TEMPORARY_ASSIGNMENT_CREATED', resourceType: 'TEMPORARY_ASSIGNMENT', resourceId: temp.temporaryAssignmentId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { studentId: temp.studentId, temporaryComputerId: temp.temporaryComputerId, practicalSessionId: temp.practicalSessionId } })
    response.status(201).json({ temporaryAssignment: temp })
  } catch (error) { next(error) }
})

const practicalSchema = z.object({
  practicalSessionId: z.string().min(2).max(64),
  academicYearId: z.string().min(2).max(64),
  departmentId: z.string().min(2).max(64),
  classId: z.string().min(2).max(64),
  subjectCode: z.string().min(2).max(64),
  facultyId: z.string().min(2).max(64),
  sessionDate: z.string().min(8).max(32),
  startUtc: z.string().datetime({ offset: true }),
  endUtc: z.string().datetime({ offset: true })
})

allocationsRouter.post('/labs/:labId/practical-sessions', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = practicalSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Practical session payload is invalid.', details: parsed.error.flatten() } })
    const session = await PracticalSession.create({ ...parsed.data, labId: request.params.labId, startUtc: new Date(parsed.data.startUtc), endUtc: new Date(parsed.data.endUtc), status: 'SCHEDULED', createdBy: request.auth!.sub })
    response.status(201).json({ practicalSession: session })
  } catch (error) { next(error) }
})

allocationsRouter.get('/labs/:labId/practical-sessions', requireAuth, requireLabAccess, async (request, response, next) => {
  try { response.json({ practicalSessions: await PracticalSession.find({ labId: request.params.labId }).sort({ startUtc: -1 }).limit(200).lean() }) } catch (error) { next(error) }
})

allocationsRouter.get('/labs/:labId/permanent-assignments', requireAuth, requireLabAccess, async (request, response, next) => {
  try { response.json({ assignments: await PermanentAssignment.find({ labId: request.params.labId }).sort({ createdAt: -1 }).limit(500).lean() }) } catch (error) { next(error) }
})

allocationsRouter.get('/labs/:labId/temporary-assignments', requireAuth, requireLabAccess, async (request, response, next) => {
  try { response.json({ temporaryAssignments: await TemporaryAssignment.find({ labId: request.params.labId }).sort({ createdAt: -1 }).limit(500).lean() }) } catch (error) { next(error) }
})
