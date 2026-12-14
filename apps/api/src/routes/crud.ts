import { randomUUID } from 'node:crypto'
import bcrypt from 'bcryptjs'
import { Router } from 'express'
import { z } from 'zod'
import { requireAuth, requireRole } from '../middleware/auth.js'
import { ClassModel } from '../models/class.js'
import { Department } from '../models/department.js'
import { Student } from '../models/student.js'
import { SystemSetting } from '../models/system-setting.js'
import { User } from '../models/user.js'
import { AuditEvent } from '../models/audit-event.js'

export const crudRouter = Router()

crudRouter.post('/departments', requireAuth, requireRole('SUPER_ADMIN'), async (req, res, next) => {
  try {
    const s = z.object({ departmentId: z.string().min(2), code: z.string().min(2), name: z.string().min(2) }).safeParse(req.body)
    if (!s.success) return res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Invalid department' } })
    const d = await Department.create({ ...s.data, code: s.data.code.toUpperCase(), active: true })
    res.status(201).json({ department: d })
  } catch (e) { next(e) }
})
crudRouter.get('/departments', requireAuth, async (_req, res, next) => { try { res.json({ departments: await Department.find().sort({ code: 1 }).lean() }) } catch (e) { next(e) } })

crudRouter.post('/classes', requireAuth, requireRole('SUPER_ADMIN'), async (req, res, next) => {
  try {
    const s = z.object({ classId: z.string().min(2), departmentId: z.string().min(2), academicYearId: z.string().min(2), name: z.string().min(1), section: z.string().optional() }).safeParse(req.body)
    if (!s.success) return res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Invalid class' } })
    const c = await ClassModel.create({ ...s.data, active: true })
    res.status(201).json({ class: c })
  } catch (e) { next(e) }
})
crudRouter.get('/classes', requireAuth, async (_req, res, next) => { try { res.json({ classes: await ClassModel.find().sort({ name: 1 }).lean() }) } catch (e) { next(e) } })

crudRouter.post('/students', requireAuth, requireRole('SUPER_ADMIN', 'FACULTY'), async (req, res, next) => {
  try {
    const s = z.object({ studentId: z.string().min(2), registrationNumber: z.string().min(2), name: z.string().min(2), departmentId: z.string().optional(), classId: z.string().optional(), email: z.string().email().optional(), password: z.string().min(8).optional() }).safeParse(req.body)
    if (!s.success) return res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Invalid student' } })
    const student = await Student.create({ studentId: s.data.studentId, registrationNumber: s.data.registrationNumber, name: s.data.name, departmentId: s.data.departmentId, active: true })
    if (s.data.password) {
      await User.create({ userId: s.data.studentId, identity: s.data.registrationNumber.toLowerCase(), name: s.data.name, role: 'STUDENT', passwordHash: await bcrypt.hash(s.data.password, 12), labIds: [], active: true })
    }
    res.status(201).json({ student })
  } catch (e) { next(e) }
})
crudRouter.get('/students', requireAuth, requireRole('SUPER_ADMIN', 'FACULTY'), async (_req, res, next) => { try { res.json({ students: await Student.find().sort({ registrationNumber: 1 }).lean() }) } catch (e) { next(e) } })

crudRouter.post('/faculty', requireAuth, requireRole('SUPER_ADMIN'), async (req, res, next) => {
  try {
    const s = z.object({ userId: z.string().min(2), identity: z.string().min(2), name: z.string().min(2), password: z.string().min(8), labIds: z.array(z.string()).default([]) }).safeParse(req.body)
    if (!s.success) return res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Invalid faculty payload' } })
    const user = await User.create({ userId: s.data.userId, identity: s.data.identity.toLowerCase(), name: s.data.name, role: 'FACULTY', passwordHash: await bcrypt.hash(s.data.password, 12), labIds: s.data.labIds, active: true })
    res.status(201).json({ user: { userId: user.userId, identity: user.identity, name: user.name, role: user.role, labIds: user.labIds, active: user.active } })
  } catch (e) { next(e) }
})
crudRouter.get('/faculty', requireAuth, requireRole('SUPER_ADMIN'), async (_req, res, next) => {
  try { res.json({ faculty: await User.find({ role: 'FACULTY' }).select('userId identity name role labIds active createdAt').sort({ name: 1 }).lean() }) } catch (e) { next(e) }
})

crudRouter.get('/settings', requireAuth, requireRole('SUPER_ADMIN'), async (_req, res, next) => { try { res.json({ settings: await SystemSetting.find().sort({ key: 1 }).lean() }) } catch (e) { next(e) } })
crudRouter.put('/settings/:key', requireAuth, requireRole('SUPER_ADMIN'), async (req, res, next) => {
  try {
    const s = z.object({ value: z.unknown(), scopeType: z.enum(['GLOBAL', 'LAB']).default('GLOBAL'), labId: z.string().optional() }).safeParse(req.body)
    if (!s.success) return res.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Invalid setting' } })
    const setting = await SystemSetting.findOneAndUpdate({ key: req.params.key, scopeType: s.data.scopeType, labId: s.data.labId }, { $set: { value: s.data.value, updatedBy: req.auth!.sub } }, { upsert: true, new: true })
    await AuditEvent.create({ eventId: randomUUID(), labId: s.data.labId ?? 'global', actorId: req.auth!.sub, actorRole: req.auth!.role, action: 'SETTING_UPDATED', resourceType: 'SETTING', resourceId: req.params.key, occurredAt: new Date(), metadata: { scopeType: s.data.scopeType } })
    res.json({ setting })
  } catch (e) { next(e) }
})
