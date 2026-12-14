import { Router } from 'express'
import { requireDeviceAuth } from '../middleware/device-auth.js'
import { WindowsPolicy } from '../models/windows-policy.js'

export const deviceConfigRouter = Router()

// Device agent polls desired config (device-authenticated). No arbitrary commands.
deviceConfigRouter.get('/:labId/devices/:computerId/config', requireDeviceAuth, async (request, response, next) => {
  try {
    const device = (request as any).device as { computerId: string; labId: string } | undefined
    if (!device || device.computerId !== request.params.computerId) {
      return response.status(403).json({ error: { code: 'DEVICE_FORBIDDEN', message: 'Device can only access its own config.' } })
    }

    const policy = await WindowsPolicy.findOne({ $or: [{ computerId: request.params.computerId }, { labId: request.params.labId, scopeType: 'LAB' }, { scopeType: 'GLOBAL' }] })
      .sort({ scopeType: 1, configVersion: -1 }).lean()

    return response.json({
      config: policy ?? {
        scopeType: 'GLOBAL',
        forceMode: 'OFF',
        desiredState: 'DISABLED',
        configVersion: 0,
        launchUrl: 'http://127.0.0.1:5173',
        browserMode: 'KIOSK',
        disableDevTools: true,
        preventClose: true,
        autoEndOnSessionEnd: true,
        allowedApplications: [],
        controlledByRoles: ['SUPER_ADMIN', 'FACULTY']
      }
    })
  } catch (error) { return next(error) }
})
