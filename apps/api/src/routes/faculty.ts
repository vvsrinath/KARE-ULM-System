import bcrypt from 'bcryptjs'
import { randomUUID } from 'node:crypto'
import { Router } from 'express'
import { z } from 'zod'
import { requireAuth, requireRole } from '../middleware/auth.js'
import { AuditEvent } from '../models/audit-event.js'
import { User } from '../models/user.js'

const createFacultySchema = z.object({
  facultyId: z.string().trim().min(2).max(50),
  identity: z.string().trim().email().or(z.string().trim().min(3).max(100)),
  name: z.string().trim().min(2).max(100),
  departmentId: z.string().trim().min(1).max(50).optional(),
  labIds: z.array(z.string().trim().min(1).max(50)).max(20).default([]),
  temporaryPassword: z.string().min(12).max(128)
})

export const facultyRouter = Router()

facultyRouter.get('/', requireAuth, requireRole('SUPER_ADMIN'), async (_request, response, next) => {
  try {
    const faculty = await User.find({ role: 'FACULTY', active: true }).sort({ name: 1 }).select('-passwordHash').lean()
    response.json({ faculty })
  } catch (error) { next(error) }
})

facultyRouter.post('/', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = createFacultySchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Faculty details are invalid.' } })

    const identity = parsed.data.identity.toLowerCase()
    const existing = await User.findOne({ $or: [{ identity }, { userId: parsed.data.facultyId }] })
    if (existing) return response.status(409).json({ error: { code: 'FACULTY_EXISTS', message: 'Faculty identity or ID already exists.' } })

    const faculty = await User.create({
      userId: parsed.data.facultyId,
      identity,
      name: parsed.data.name,
      role: 'FACULTY',
      passwordHash: await bcrypt.hash(parsed.data.temporaryPassword, 12),
      labIds: parsed.data.labIds,
      active: true
    })

    await AuditEvent.create({
      eventId: randomUUID(), labId: parsed.data.labIds[0] ?? 'global', actorId: request.auth!.sub,
      actorRole: 'SUPER_ADMIN', action: 'FACULTY_CREATED', resourceType: 'FACULTY', resourceId: faculty.userId,
      occurredAt: new Date(), metadata: { departmentId: parsed.data.departmentId, labIds: parsed.data.labIds }
    })

    response.status(201).json({ faculty: { userId: faculty.userId, identity: faculty.identity, name: faculty.name, role: faculty.role, labIds: faculty.labIds, active: faculty.active } })
  } catch (error) { next(error) }
})
