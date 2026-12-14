import { randomUUID } from 'node:crypto'
import { Router } from 'express'
import { z } from 'zod'
import { requireAuth, requireLabAccess, requireRole } from '../middleware/auth.js'
import { requireDeviceAuth } from '../middleware/device-auth.js'
import { AuditEvent } from '../models/audit-event.js'
import { Computer } from '../models/computer.js'
import { DeviceCommand } from '../models/device-command.js'

const commandSchema = z.object({
  type: z.enum(['LOCK', 'RESTART', 'SHUTDOWN', 'SYNC_CONFIG', 'END_SESSION']),
  reason: z.string().trim().min(3).max(300)
})

const statusSchema = z.object({
  status: z.enum(['ACKED', 'SUCCEEDED', 'FAILED']),
  error: z.string().trim().max(500).optional(),
  result: z.record(z.string(), z.unknown()).optional()
})

export const deviceCommandsRouter = Router()

// Faculty/Admin only: queue a predefined command for a managed lab computer.
deviceCommandsRouter.post('/:labId/computers/:computerId/commands', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const parsed = commandSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Command payload is invalid.', details: parsed.error.flatten() } })

    const computer = await Computer.findOne({ labId: request.params.labId, computerId: request.params.computerId, active: true })
    if (!computer) return response.status(404).json({ error: { code: 'COMPUTER_NOT_FOUND', message: 'Computer was not found.' } })

    const command = await DeviceCommand.create({
      commandId: randomUUID(),
      labId: request.params.labId,
      computerId: request.params.computerId,
      type: parsed.data.type,
      status: 'PENDING',
      reason: parsed.data.reason,
      requestedBy: request.auth!.sub,
      requestedByRole: request.auth!.role as 'SUPER_ADMIN' | 'FACULTY',
      requestedAt: new Date()
    })

    await AuditEvent.create({
      eventId: randomUUID(),
      labId: request.params.labId,
      actorId: request.auth!.sub,
      actorRole: request.auth!.role,
      action: 'DEVICE_COMMAND_QUEUED',
      resourceType: 'COMPUTER',
      resourceId: request.params.computerId,
      reason: parsed.data.reason,
      occurredAt: new Date(),
      metadata: { commandId: command.commandId, type: command.type }
    })

    return response.status(201).json({ command })
  } catch (error) { return next(error) }
})

deviceCommandsRouter.get('/:labId/computers/:computerId/commands', requireAuth, requireLabAccess, requireRole('SUPER_ADMIN', 'FACULTY'), async (request, response, next) => {
  try {
    const commands = await DeviceCommand.find({ labId: request.params.labId, computerId: request.params.computerId }).sort({ requestedAt: -1 }).limit(50).lean()
    return response.json({ commands })
  } catch (error) { return next(error) }
})

// Device agent poll (device-authenticated).
deviceCommandsRouter.get('/:labId/computers/:computerId/commands/pending', requireDeviceAuth, async (request, response, next) => {
  try {
    const device = (request as any).device as { computerId: string; labId: string } | undefined
    if (!device || device.computerId !== request.params.computerId) return response.status(403).json({ error: { code: 'DEVICE_FORBIDDEN', message: 'Device can only access its own commands.' } })
    const commands = await DeviceCommand.find({ labId: request.params.labId, computerId: request.params.computerId, status: 'PENDING' }).sort({ requestedAt: 1 }).limit(20).lean()
    return response.json({ commands })
  } catch (error) { return next(error) }
})

// Device agent acknowledgement/result (device-authenticated).
deviceCommandsRouter.patch('/:labId/computers/:computerId/commands/:commandId', requireDeviceAuth, async (request, response, next) => {
  try {
    const device = (request as any).device as { computerId: string; labId: string } | undefined
    if (!device || device.computerId !== request.params.computerId) return response.status(403).json({ error: { code: 'DEVICE_FORBIDDEN', message: 'Device can only access its own commands.' } })
    const parsed = statusSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Command status payload is invalid.' } })

    const command = await DeviceCommand.findOne({ commandId: request.params.commandId, labId: request.params.labId, computerId: request.params.computerId })
    if (!command) return response.status(404).json({ error: { code: 'COMMAND_NOT_FOUND', message: 'Command was not found.' } })

    command.status = parsed.data.status
    if (parsed.data.status === 'ACKED') command.ackedAt = new Date()
    if (parsed.data.status === 'SUCCEEDED' || parsed.data.status === 'FAILED') command.completedAt = new Date()
    if (parsed.data.error) command.error = parsed.data.error
    if (parsed.data.result) command.result = parsed.data.result
    await command.save()

    return response.json({ command })
  } catch (error) { return next(error) }
})
