import { createHash } from 'node:crypto'
import type { NextFunction, Request, Response } from 'express'
import { WindowsDevice } from '../models/windows-device.js'

function hashToken(token: string) {
  return createHash('sha256').update(token).digest('hex')
}

export async function requireDeviceAuth(request: Request, response: Response, next: NextFunction) {
  const deviceId = request.header('x-device-id')
  const deviceToken = request.header('x-device-token')
  if (!deviceId || !deviceToken) {
    return response.status(401).json({ error: { code: 'DEVICE_AUTH_REQUIRED', message: 'Device credentials are required.' } })
  }

  const device = await WindowsDevice.findOne({ computerId: deviceId, disabled: false, enrollmentStatus: 'ENROLLED' }).lean()
  if (!device) {
    return response.status(401).json({ error: { code: 'DEVICE_NOT_ENROLLED', message: 'Device is not enrolled or is disabled.' } })
  }

  if (device.credentialHash !== hashToken(deviceToken)) {
    return response.status(401).json({ error: { code: 'DEVICE_AUTH_INVALID', message: 'Device credentials are invalid.' } })
  }

  // Bind device to lab route when present.
  if (request.params.labId && request.params.labId !== device.labId) {
    return response.status(403).json({ error: { code: 'DEVICE_LAB_FORBIDDEN', message: 'Device is not assigned to this laboratory.' } })
  }

  ;(request as Request & { device?: { computerId: string; labId: string } }).device = { computerId: device.computerId, labId: device.labId }
  return next()
}
