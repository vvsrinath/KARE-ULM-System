import mongoose from 'mongoose'

export type EnrollmentRequestStatus = 'PENDING' | 'APPROVED' | 'REJECTED' | 'EXPIRED'

export interface DeviceEnrollmentRequestDocument {
  requestId: string
  deviceId: string
  requestedLabId: string
  hostname: string
  platform: 'WINDOWS'
  osVersion?: string
  applicationVersion?: string
  enrollmentTokenHash: string
  status: EnrollmentRequestStatus
  requestedAt: Date
  reviewedAt?: Date
  reviewedBy?: string
  reviewReason?: string
  approvedComputerId?: string
}

const schema = new mongoose.Schema<DeviceEnrollmentRequestDocument>({
  requestId: { type: String, required: true, unique: true, trim: true },
  deviceId: { type: String, required: true, trim: true },
  requestedLabId: { type: String, required: true, trim: true },
  hostname: { type: String, required: true, trim: true },
  platform: { type: String, enum: ['WINDOWS'], required: true, default: 'WINDOWS' },
  osVersion: { type: String, trim: true },
  applicationVersion: { type: String, trim: true },
  enrollmentTokenHash: { type: String, required: true },
  status: { type: String, enum: ['PENDING', 'APPROVED', 'REJECTED', 'EXPIRED'], default: 'PENDING' },
  requestedAt: { type: Date, required: true, default: () => new Date() },
  reviewedAt: Date,
  reviewedBy: { type: String, trim: true },
  reviewReason: { type: String, trim: true, maxlength: 300 },
  approvedComputerId: { type: String, trim: true }
}, { timestamps: false })

schema.index({ deviceId: 1, status: 1, requestedAt: -1 })
schema.index({ requestedLabId: 1, status: 1, requestedAt: -1 })

export const DeviceEnrollmentRequest = mongoose.models.DeviceEnrollmentRequest ?? mongoose.model<DeviceEnrollmentRequestDocument>('DeviceEnrollmentRequest', schema)
