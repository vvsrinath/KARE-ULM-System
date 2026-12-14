import mongoose from 'mongoose'

export type DeviceCommandType = 'LOCK' | 'RESTART' | 'SHUTDOWN' | 'SYNC_CONFIG' | 'END_SESSION'
export type DeviceCommandStatus = 'PENDING' | 'SENT' | 'ACKED' | 'SUCCEEDED' | 'FAILED' | 'CANCELLED'

export interface DeviceCommandDocument {
  commandId: string
  labId: string
  computerId: string
  type: DeviceCommandType
  status: DeviceCommandStatus
  reason: string
  requestedBy: string
  requestedByRole: 'SUPER_ADMIN' | 'FACULTY'
  requestedAt: Date
  expiresAt?: Date
  ackedAt?: Date
  completedAt?: Date
  error?: string
  result?: Record<string, unknown>
}

const schema = new mongoose.Schema<DeviceCommandDocument>({
  commandId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  computerId: { type: String, required: true, trim: true },
  type: { type: String, enum: ['LOCK', 'RESTART', 'SHUTDOWN', 'SYNC_CONFIG', 'END_SESSION'], required: true },
  status: { type: String, enum: ['PENDING', 'SENT', 'ACKED', 'SUCCEEDED', 'FAILED', 'CANCELLED'], default: 'PENDING' },
  reason: { type: String, required: true, trim: true, maxlength: 300 },
  requestedBy: { type: String, required: true, trim: true },
  requestedByRole: { type: String, enum: ['SUPER_ADMIN', 'FACULTY'], required: true },
  requestedAt: { type: Date, required: true, default: () => new Date() },
  expiresAt: Date,
  ackedAt: Date,
  completedAt: Date,
  error: { type: String, trim: true, maxlength: 500 },
  result: { type: mongoose.Schema.Types.Mixed }
}, { timestamps: false })

schema.index({ computerId: 1, status: 1, requestedAt: -1 })
schema.index({ labId: 1, status: 1, requestedAt: -1 })

export const DeviceCommand = mongoose.models.DeviceCommand ?? mongoose.model<DeviceCommandDocument>('DeviceCommand', schema)
