import { createHash } from 'node:crypto'
import type { NextFunction, Request, Response } from 'express'
import { env } from '../config/env.js'
import { WindowsDevice } from '../models/windows-device.js'

function hashToken(token: string) {
  return createHash('sha256').update(token).digest('hex')
}

function normalizeFingerprint(value: string) {
  return value.replace(/:/g, '').trim().toLowerCase()
}

export async function requireDeviceAuth(request: Request, response: Response, next: NextFunction) {
  const deviceId = request.header('x-device-id')
  const deviceToken = request.header('x-device-token')
  if (!deviceId) {
    return response.status(401).json({ error: { code: 'DEVICE_AUTH_REQUIRED', message: 'Device id is required.' } })
  }

  const device = await WindowsDevice.findOne({ computerId: deviceId, disabled: false, enrollmentStatus: 'ENROLLED' }).lean()
  if (!device) {
    return response.status(401).json({ error: { code: 'DEVICE_NOT_ENROLLED', message: 'Device is not enrolled or is disabled.' } })
  }

  // Preferred (production): mTLS cert fingerprint forwarded by trusted local reverse proxy/TLS terminator.
  const trustCertHeader = env.TRUST_DEVICE_CERT_HEADER === 'true'
  const certFp = trustCertHeader ? request.header(env.DEVICE_CERT_HEADER) : undefined
  if (device.authMode === 'MTLS_CERT') {
    if (!certFp || !device.certFingerprintSha256) {
      return response.status(401).json({ error: { code: 'DEVICE_CERT_REQUIRED', message: 'Device certificate is required.' } })
    }
    if (device.certRevokedAt) {
      return response.status(401).json({ error: { code: 'DEVICE_CERT_REVOKED', message: 'Device certificate is revoked.' } })
    }
    if (device.certExpiresAt && device.certExpiresAt.getTime() < Date.now()) {
      return response.status(401).json({ error: { code: 'DEVICE_CERT_EXPIRED', message: 'Device certificate is expired.' } })
    }
    if (normalizeFingerprint(certFp) !== normalizeFingerprint(device.certFingerprintSha256)) {
      return response.status(401).json({ error: { code: 'DEVICE_CERT_INVALID', message: 'Device certificate is invalid.' } })
    }
  } else {
    // Bootstrap/dev fallback: token hash. Replace with MTLS_CERT after provisioning.
    if (!deviceToken) {
      return response.status(401).json({ error: { code: 'DEVICE_AUTH_REQUIRED', message: 'Device credentials are required.' } })
    }
    if (device.credentialHash !== hashToken(deviceToken)) {
      return response.status(401).json({ error: { code: 'DEVICE_AUTH_INVALID', message: 'Device credentials are invalid.' } })
    }
  }

  if (request.params.labId && request.params.labId !== device.labId) {
    return response.status(403).json({ error: { code: 'DEVICE_LAB_FORBIDDEN', message: 'Device is not assigned to this laboratory.' } })
  }

  ;(request as Request & { device?: { computerId: string; labId: string } }).device = { computerId: device.computerId, labId: device.labId }
  return next()
}
