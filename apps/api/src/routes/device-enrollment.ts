import { createHash, randomUUID } from 'node:crypto'
import { Router } from 'express'
import { z } from 'zod'
import { requireAuth, requireRole } from '../middleware/auth.js'
import { AuditEvent } from '../models/audit-event.js'
import { rateLimit } from '../middleware/rate-limit.js'
import { Computer } from '../models/computer.js'
import { DeviceEnrollmentHistory } from '../models/device-enrollment-history.js'
import { DeviceEnrollmentRequest } from '../models/device-enrollment-request.js'
import { EnrollmentCode } from '../models/enrollment-code.js'
import { Lab } from '../models/lab.js'
import { WindowsDevice } from '../models/windows-device.js'

const requestSchema = z.object({
  schemaVersion: z.literal(1),
  requestId: z.string().min(8).max(128),
  deviceId: z.string().min(8).max(128),
  requestedLabId: z.string().min(2).max(64),
  hostname: z.string().min(2).max(128),
  platform: z.literal('WINDOWS'),
  osVersion: z.string().max(128).optional(),
  applicationVersion: z.string().max(64).optional(),
  enrollmentToken: z.string().min(16).max(256),
  requestedAt: z.string().datetime({ offset: true })
})

const reviewSchema = z.object({ reason: z.string().trim().max(300).optional() })

function hashToken(token: string) {
  return createHash('sha256').update(token).digest('hex')
}

export const deviceEnrollmentRouter = Router()

const createCodeSchema = z.object({
  labId: z.string().min(2).max(64),
  expiresInMinutes: z.number().int().min(5).max(24 * 60).default(30)
})

deviceEnrollmentRouter.post('/codes', requireAuth, requireRole('SUPER_ADMIN'), rateLimit({ windowMs: 60 * 60 * 1000, max: 30, keyPrefix: 'enroll-code' }), async (request, response, next) => {
  try {
    const parsed = createCodeSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ success: false, error: { code: 'INVALID_INPUT', message: 'Enrollment code request is invalid.', details: parsed.error.flatten() } })

    const lab = await Lab.findOne({ labId: parsed.data.labId, status: 'ACTIVE' })
    if (!lab) return response.status(404).json({ success: false, error: { code: 'LAB_NOT_FOUND', message: 'Active laboratory not found.' } })

    const code = randomUUID().replace(/-/g, '') + randomUUID().replace(/-/g, '').slice(0, 8)
    const codeId = randomUUID()
    const expiresAt = new Date(Date.now() + parsed.data.expiresInMinutes * 60 * 1000)
    await EnrollmentCode.create({ codeId, labId: parsed.data.labId, codeHash: hashToken(code), createdBy: request.auth!.sub, createdAt: new Date(), expiresAt, active: true })

    await AuditEvent.create({ eventId: randomUUID(), labId: parsed.data.labId, actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', action: 'ENROLLMENT_CODE_CREATED', resourceType: 'LAB', resourceId: parsed.data.labId, occurredAt: new Date(), metadata: { codeId, expiresAt } })
    return response.status(201).json({ success: true, codeId, labId: parsed.data.labId, enrollmentCode: code, expiresAt: expiresAt.toISOString() })
  } catch (error) { return next(error) }
})

deviceEnrollmentRouter.post('/request', rateLimit({ windowMs: 15 * 60 * 1000, max: 30, keyPrefix: 'enroll-request' }), async (request, response, next) => {
  try {
    const parsed = requestSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ success: false, error: { code: 'INVALID_INPUT', message: 'Enrollment request is invalid.', details: parsed.error.flatten() } })

    const lab = await Lab.findOne({ labId: parsed.data.requestedLabId, status: 'ACTIVE' })
    if (!lab) return response.status(404).json({ success: false, error: { code: 'LAB_NOT_FOUND', message: 'Selected laboratory was not found or is not active.' } })

    const tokenHash = hashToken(parsed.data.enrollmentToken)
    const codeRecord = await EnrollmentCode.findOneAndUpdate(
      { labId: parsed.data.requestedLabId, codeHash: tokenHash, active: true, usedAt: { $exists: false }, expiresAt: { $gt: new Date() } },
      { $set: { usedAt: new Date(), usedByDeviceId: parsed.data.deviceId, active: false } },
      { new: true }
    )
    if (!codeRecord) return response.status(403).json({ success: false, error: { code: 'INVALID_ENROLLMENT_TOKEN', message: 'Enrollment code is invalid, expired, or already used.' } })

    const existingDevice = await WindowsDevice.findOne({ computerId: parsed.data.deviceId, enrollmentStatus: { $in: ['PENDING', 'ENROLLED'] } })
    if (existingDevice) return response.status(409).json({ success: false, error: { code: 'DEVICE_ALREADY_ENROLLED', message: 'Device is already enrolled or pending enrollment.' } })

    const existingPending = await DeviceEnrollmentRequest.findOne({ deviceId: parsed.data.deviceId, requestedLabId: parsed.data.requestedLabId, status: 'PENDING' })
    if (existingPending) return response.status(200).json({ success: true, requestId: existingPending.requestId, status: existingPending.status, message: 'Enrollment request already pending.' })

    const record = await DeviceEnrollmentRequest.create({
      requestId: parsed.data.requestId,
      deviceId: parsed.data.deviceId,
      requestedLabId: parsed.data.requestedLabId,
      hostname: parsed.data.hostname,
      platform: parsed.data.platform,
      osVersion: parsed.data.osVersion,
      applicationVersion: parsed.data.applicationVersion,
      enrollmentTokenHash: hashToken(parsed.data.enrollmentToken),
      status: 'PENDING',
      requestedAt: new Date(parsed.data.requestedAt)
    })

    await DeviceEnrollmentHistory.create({ historyId: randomUUID(), deviceId: record.deviceId, labId: record.requestedLabId, action: 'REQUESTED', actorRole: 'SYSTEM', occurredAt: new Date(), metadata: { hostname: record.hostname } })

    return response.status(201).json({ success: true, requestId: record.requestId, status: record.status, message: 'Enrollment request submitted for admin approval.' })
  } catch (error) { return next(error) }
})

deviceEnrollmentRouter.get('/requests', requireAuth, requireRole('SUPER_ADMIN'), async (_request, response, next) => {
  try {
    const requests = await DeviceEnrollmentRequest.find().sort({ requestedAt: -1 }).limit(200).lean()
    response.json({ requests })
  } catch (error) { next(error) }
})

deviceEnrollmentRouter.post('/requests/:requestId/approve', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = reviewSchema.safeParse(request.body ?? {})
    if (!parsed.success) return response.status(400).json({ success: false, error: { code: 'INVALID_INPUT', message: 'Review payload is invalid.' } })

    const enrollment = await DeviceEnrollmentRequest.findOne({ requestId: request.params.requestId })
    if (!enrollment) return response.status(404).json({ success: false, error: { code: 'REQUEST_NOT_FOUND', message: 'Enrollment request not found.' } })
    if (enrollment.status !== 'PENDING') return response.status(409).json({ success: false, error: { code: 'REQUEST_NOT_PENDING', message: 'Enrollment request is not pending.' } })

    const lab = await Lab.findOne({ labId: enrollment.requestedLabId, status: 'ACTIVE' })
    if (!lab) return response.status(409).json({ success: false, error: { code: 'LAB_NOT_ACTIVE', message: 'Laboratory is not active.' } })

    const existingApproved = await WindowsDevice.findOne({ computerId: enrollment.deviceId, enrollmentStatus: 'ENROLLED' })
    if (existingApproved) return response.status(409).json({ success: false, error: { code: 'DEVICE_ALREADY_ENROLLED', message: 'Device is already approved.' } })

    const approved = await DeviceEnrollmentRequest.findOneAndUpdate(
      { requestId: request.params.requestId, status: 'PENDING' },
      { $set: { status: 'APPROVED', reviewedAt: new Date(), reviewedBy: request.auth!.sub, reviewReason: parsed.data.reason } },
      { new: true }
    )
    if (!approved) return response.status(409).json({ success: false, error: { code: 'REQUEST_NOT_PENDING', message: 'Enrollment request is not pending.' } })
    Object.assign(enrollment, approved.toObject())

    await Computer.findOneAndUpdate(
      { computerId: enrollment.deviceId },
      { $setOnInsert: { computerId: enrollment.deviceId, labId: enrollment.requestedLabId, name: enrollment.hostname, status: 'OFFLINE', active: true } },
      { upsert: true, new: true }
    )

    await WindowsDevice.findOneAndUpdate(
      { computerId: enrollment.deviceId },
      { $set: { labId: enrollment.requestedLabId, devicePublicId: enrollment.deviceId, credentialHash: enrollment.enrollmentTokenHash, enrollmentStatus: 'ENROLLED', appliedState: 'PENDING', disabled: false }, $setOnInsert: { computerId: enrollment.deviceId } },
      { upsert: true, new: true }
    )

    await DeviceEnrollmentHistory.create({ historyId: randomUUID(), deviceId: enrollment.deviceId, labId: enrollment.requestedLabId, action: 'APPROVED', actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', reason: parsed.data.reason, occurredAt: new Date() })
    await AuditEvent.create({ eventId: randomUUID(), labId: enrollment.requestedLabId, actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', action: 'DEVICE_ENROLLMENT_APPROVED', resourceType: 'DEVICE', resourceId: enrollment.deviceId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { requestId: enrollment.requestId } })

    return response.json({ success: true, requestId: enrollment.requestId, status: 'APPROVED', message: 'Device approved. Permanent credential provisioning must be completed by device agent.' })
  } catch (error) { return next(error) }
})

deviceEnrollmentRouter.post('/requests/:requestId/reject', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = reviewSchema.safeParse(request.body ?? {})
    if (!parsed.success) return response.status(400).json({ success: false, error: { code: 'INVALID_INPUT', message: 'Review payload is invalid.' } })

    const enrollment = await DeviceEnrollmentRequest.findOne({ requestId: request.params.requestId })
    if (!enrollment) return response.status(404).json({ success: false, error: { code: 'REQUEST_NOT_FOUND', message: 'Enrollment request not found.' } })
    if (enrollment.status !== 'PENDING') return response.status(409).json({ success: false, error: { code: 'REQUEST_NOT_PENDING', message: 'Enrollment request is not pending.' } })

    enrollment.status = 'REJECTED'
    enrollment.reviewedAt = new Date()
    enrollment.reviewedBy = request.auth!.sub
    enrollment.reviewReason = parsed.data.reason
    await enrollment.save()

    await DeviceEnrollmentHistory.create({ historyId: randomUUID(), deviceId: enrollment.deviceId, labId: enrollment.requestedLabId, action: 'REJECTED', actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', reason: parsed.data.reason, occurredAt: new Date() })
    await AuditEvent.create({ eventId: randomUUID(), labId: enrollment.requestedLabId, actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', action: 'DEVICE_ENROLLMENT_REJECTED', resourceType: 'DEVICE', resourceId: enrollment.deviceId, reason: parsed.data.reason, occurredAt: new Date(), metadata: { requestId: enrollment.requestId } })

    return response.json({ success: true, requestId: enrollment.requestId, status: 'REJECTED' })
  } catch (error) { return next(error) }
})

const certSchema = z.object({
  certFingerprintSha256: z.string().min(16).max(256),
  certPublicKeyPem: z.string().max(10000).optional(),
  certSubject: z.string().max(300).optional(),
  certExpiresAt: z.string().datetime({ offset: true }).optional(),
  authMode: z.enum(['TOKEN_HASH', 'MTLS_CERT']).default('MTLS_CERT')
})

deviceEnrollmentRouter.post('/devices/:computerId/cert', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const parsed = certSchema.safeParse(request.body)
    if (!parsed.success) return response.status(400).json({ success: false, error: { code: 'INVALID_INPUT', message: 'Invalid certificate payload.', details: parsed.error.flatten() } })
    const device = await WindowsDevice.findOneAndUpdate(
      { computerId: request.params.computerId, enrollmentStatus: 'ENROLLED' },
      { $set: { certFingerprintSha256: parsed.data.certFingerprintSha256.toLowerCase().replace(/:/g, ''), certPublicKeyPem: parsed.data.certPublicKeyPem, certSubject: parsed.data.certSubject, certIssuedAt: new Date(), certExpiresAt: parsed.data.certExpiresAt ? new Date(parsed.data.certExpiresAt) : undefined, certRevokedAt: undefined, authMode: parsed.data.authMode } },
      { new: true }
    )
    if (!device) return response.status(404).json({ success: false, error: { code: 'DEVICE_NOT_FOUND', message: 'Enrolled device not found.' } })
    await AuditEvent.create({ eventId: randomUUID(), labId: device.labId, actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', action: 'DEVICE_CERT_REGISTERED', resourceType: 'DEVICE', resourceId: device.computerId, occurredAt: new Date(), metadata: { authMode: parsed.data.authMode } })
    return response.json({ success: true, computerId: device.computerId, authMode: device.authMode, certFingerprintSha256: device.certFingerprintSha256 })
  } catch (error) { return next(error) }
})

deviceEnrollmentRouter.post('/devices/:computerId/revoke-cert', requireAuth, requireRole('SUPER_ADMIN'), async (request, response, next) => {
  try {
    const device = await WindowsDevice.findOneAndUpdate(
      { computerId: request.params.computerId },
      { $set: { certRevokedAt: new Date(), authMode: 'TOKEN_HASH' } },
      { new: true }
    )
    if (!device) return response.status(404).json({ success: false, error: { code: 'DEVICE_NOT_FOUND', message: 'Device not found.' } })
    await AuditEvent.create({ eventId: randomUUID(), labId: device.labId, actorId: request.auth!.sub, actorRole: 'SUPER_ADMIN', action: 'DEVICE_CERT_REVOKED', resourceType: 'DEVICE', resourceId: device.computerId, occurredAt: new Date() })
    return response.json({ success: true, computerId: device.computerId, authMode: device.authMode })
  } catch (error) { return next(error) }
})
