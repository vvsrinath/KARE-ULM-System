import { Router } from 'express'
import { randomUUID } from 'node:crypto'
import { z } from 'zod'
import { canTransitionComputer } from '../config/computer-state.js'
import { requireAuth, requireLabAccess, requireRole } from '../middleware/auth.js'
import { AuditEvent } from '../models/audit-event.js'
import { Computer, type ComputerStatus } from '../models/computer.js'
import { ComputerHeartbeat } from '../models/computer-heartbeat.js'
import { Lab } from '../models/lab.js'

const labCreateSchema = z.object({
  labId: z.string().trim().min(2).max(50),
  name: z.string().trim().min(2).max(100),
  code: z.string().trim().min(2).max(20),
  department: z.string().trim().min(2).max(100).optional(),
  building: z.string().trim().min(1).max(100).optional(),
  room: z.string().trim().min(1).max(100).optional(),
  description: z.string().trim().max(500).optional(),
  serverIdentity: z.string().trim().max(100).optional(),
  serverHostname: z.string().trim().max(255).optional(),
  serverAddress: z.string().trim().max(255).optional(),
  status: z.enum(['ACTIVE', 'INACTIVE', 'MAINTENANCE']).optional()
})

const computerCreateSchema = z.object({
  computerId: z.string().trim().min(2).max(50),
  name: z.string().trim().min(2).max(100)
})

const statusSchema = z.object({
  status: z.enum(['AVAILABLE', 'AUTHENTICATING', 'OCCUPIED', 'EXPIRING', 'LOCKED', 'MAINTENANCE', 'OFFLINE']),
  reason: z.string().trim().min(3).max(300).optional()
})

const heartbeatSchema = z.object({
  status: z.enum(['CONNECTED', 'WARNING', 'OFFLINE']).default('CONNECTED'),
  agentVersion: z.string().trim().max(40).optional()
})

export const labsRouter = Router()

labsRouter.get('/', requireAuth, requireRole('SUPER_ADMIN'), async (_request, response, next) => {
  try {
    const labs = await Lab.find({ active: true }).sort({ code: 1 }).lean()
    response.json({ labs })
  } catch (error) { next(error) }
})

labsRouter.post('/', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = labCreateSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Lab details are invalid.' } })

    const exists = await Lab.findOne({ $or: [{ labId: parsed.data.labId }, { code: parsed.data.code.toUpperCase() }] })
    if (exists) return response.status(409).json({ error: { code: 'LAB_EXISTS', message: 'A laboratory with this ID or code already exists.' } })

    const lab = await Lab.create({
      ...parsed.data,
      code: parsed.data.code.toUpperCase(),
      status: parsed.data.status ?? 'ACTIVE',
      active: (parsed.data.status ?? 'ACTIVE') !== 'INACTIVE',
      createdBy: request.auth!.sub
    })
    await AuditEvent.create({ eventId: randomUUID(), labId: lab.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'LAB_CREATED', resourceType: 'LAB', resourceId: lab.labId, occurredAt: new Date(), metadata: { code: lab.code, status: lab.status } })
    response.status(201).json({ lab })
  } catch (error) { next(error) }
})

labsRouter.get('/:labId/computers', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const computers = await Computer.find({ labId: request.params.labId, active: true }).sort({ computerId: 1 }).lean()
    response.json({ computers })
  } catch (error) { next(error) }
})

labsRouter.post('/:labId/computers', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const lab = await Lab.findOne({ labId: request.params.labId, active: true })
    if (!lab) return response.status(404).json({ error: { code: 'LAB_NOT_FOUND', message: 'Laboratory was not found.' } })

    const parsed = computerCreateSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Computer details are invalid.' } })

    const exists = await Computer.findOne({ computerId: parsed.data.computerId })
    if (exists) return response.status(409).json({ error: { code: 'COMPUTER_EXISTS', message: 'A computer with this ID already exists.' } })

    const computer = await Computer.create({ ...parsed.data, labId: lab.labId, status: 'AVAILABLE' })
    await AuditEvent.create({ eventId: randomUUID(), labId: lab.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'COMPUTER_REGISTERED', resourceType: 'COMPUTER', resourceId: computer.computerId, occurredAt: new Date(), metadata: { name: computer.name } })
    response.status(201).json({ computer })
  } catch (error) { next(error) }
})

labsRouter.patch('/:labId/computers/:computerId/status', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = statusSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Computer status or reason is invalid.' } })

    const computer = await Computer.findOne({ labId: request.params.labId, computerId: request.params.computerId, active: true })
    if (!computer) return response.status(404).json({ error: { code: 'COMPUTER_NOT_FOUND', message: 'Computer was not found.' } })

    const target = parsed.data.status as ComputerStatus
    if (!canTransitionComputer(computer.status as ComputerStatus, target)) {
      return response.status(409).json({ error: { code: 'INVALID_STATE_TRANSITION', message: `Cannot change ${computer.status} to ${target}.` } })
    }

    const previousStatus = computer.status
    computer.status = target
    await computer.save()

    await AuditEvent.create({ eventId: randomUUID(), labId: request.params.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'COMPUTER_STATUS_CHANGED', resourceType: 'COMPUTER', resourceId: computer.computerId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { previousStatus, status: target } })
    response.json({ computer })
  } catch (error) { next(error) }
})

labsRouter.get('/:labId', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const lab = await Lab.findOne({ labId: request.params.labId }).lean()
    if (!lab) return response.status(404).json({ error: { code: 'LAB_NOT_FOUND', message: 'Laboratory was not found.' } })
    response.json({ lab })
  } catch (error) { next(error) }
})

labsRouter.patch('/:labId', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const patchSchema = z.object({
      name: z.string().trim().min(2).max(100).optional(),
      department: z.string().trim().min(2).max(100).optional(),
      building: z.string().trim().min(1).max(100).optional(),
      room: z.string().trim().min(1).max(100).optional(),
      description: z.string().trim().max(500).optional(),
      serverIdentity: z.string().trim().max(100).optional(),
      serverHostname: z.string().trim().max(255).optional(),
      serverAddress: z.string().trim().max(255).optional(),
      status: z.enum(['ACTIVE', 'INACTIVE', 'MAINTENANCE']).optional()
    })
    const parsed = patchSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Lab update is invalid.' } })

    const lab = await Lab.findOne({ labId: request.params.labId })
    if (!lab) return response.status(404).json({ error: { code: 'LAB_NOT_FOUND', message: 'Laboratory was not found.' } })

    Object.assign(lab, parsed.data)
    if (parsed.data.status) lab.active = parsed.data.status !== 'INACTIVE'
    await lab.save()

    await AuditEvent.create({ eventId: randomUUID(), labId: lab.labId, actorId: request.auth!.sub, actorRole: request.auth!.role, action: 'LAB_UPDATED', resourceType: 'LAB', resourceId: lab.labId, occurredAt: new Date(), metadata: parsed.data as Record<string, unknown> })
    response.json({ lab })
  } catch (error) { next(error) }
})

labsRouter.post('/:labId/computers/:computerId/heartbeat', requireAuth, requireLabAccess, async (request, response, next) => {
  try {
    const parsed = heartbeatSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Heartbeat details are invalid.' } })

    const computer = await Computer.findOne({ labId: request.params.labId, computerId: request.params.computerId, active: true })
    if (!computer) return response.status(404).json({ error: { code: 'COMPUTER_NOT_FOUND', message: 'Computer was not found.' } })

    const receivedAt = new Date()
    await ComputerHeartbeat.create({ computerId: computer.computerId, labId: request.params.labId, receivedAt, ...parsed.data })

    computer.lastHeartbeatAt = receivedAt
    if (parsed.data.status === 'OFFLINE' && computer.status !== 'OFFLINE') computer.status = 'OFFLINE'
    if (parsed.data.status === 'CONNECTED' && computer.status === 'OFFLINE') computer.status = 'AVAILABLE'
    await computer.save()

    response.status(202).json({ acknowledged: true, receivedAt: receivedAt.toISOString() })
  } catch (error) { next(error) }
})
