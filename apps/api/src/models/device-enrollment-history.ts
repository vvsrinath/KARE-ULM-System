import mongoose from 'mongoose'

export interface DeviceEnrollmentHistoryDocument {
  historyId: string
  deviceId: string
  labId: string
  action: 'REQUESTED' | 'APPROVED' | 'REJECTED' | 'DISABLED' | 'ENABLED' | 'REVOKED' | 'REENROLLMENT_REQUIRED'
  actorId?: string
  actorRole?: 'SUPER_ADMIN' | 'FACULTY' | 'SYSTEM'
  reason?: string
  occurredAt: Date
  metadata?: Record<string, unknown>
}

const schema = new mongoose.Schema<DeviceEnrollmentHistoryDocument>({
  historyId: { type: String, required: true, unique: true, trim: true },
  deviceId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  action: { type: String, enum: ['REQUESTED', 'APPROVED', 'REJECTED', 'DISABLED', 'ENABLED', 'REVOKED', 'REENROLLMENT_REQUIRED'], required: true },
  actorId: { type: String, trim: true },
  actorRole: { type: String, enum: ['SUPER_ADMIN', 'FACULTY', 'SYSTEM'] },
  reason: { type: String, trim: true, maxlength: 300 },
  occurredAt: { type: Date, required: true, default: () => new Date() },
  metadata: { type: mongoose.Schema.Types.Mixed }
}, { timestamps: false })

schema.index({ deviceId: 1, occurredAt: -1 })
schema.index({ labId: 1, occurredAt: -1 })

export const DeviceEnrollmentHistory = mongoose.models.DeviceEnrollmentHistory ?? mongoose.model<DeviceEnrollmentHistoryDocument>('DeviceEnrollmentHistory', schema)
