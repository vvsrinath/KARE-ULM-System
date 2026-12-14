import mongoose from 'mongoose'

export interface WindowsPolicyDocument {
  policyId: string
  scopeType: 'GLOBAL' | 'LAB' | 'COMPUTER'
  labId?: string
  computerId?: string
  forceMode: 'OFF' | 'ON'
  desiredState: 'DISABLED' | 'ENABLE_REQUESTED' | 'ENABLED' | 'DISABLE_REQUESTED' | 'ERROR' | 'UNKNOWN'
  appliedState: 'DISABLED' | 'ENABLE_REQUESTED' | 'ENABLED' | 'DISABLE_REQUESTED' | 'ERROR' | 'UNKNOWN'
  applyResult: 'PENDING' | 'APPLIED' | 'FAILED' | 'OFFLINE' | 'REQUIRES_RESTART'
  configVersion: number
  launchUrl: string
  browserMode: 'KIOSK' | 'FULLSCREEN' | 'WINDOWED'
  disableDevTools: boolean
  preventClose: boolean
  autoEndOnSessionEnd: boolean
  allowedApplications: string[]
  controlledByRoles: Array<'SUPER_ADMIN' | 'FACULTY'>
  updatedBy: string
  reason?: string
  lastAppliedAt?: Date
  lastError?: string
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<WindowsPolicyDocument>({
  policyId: { type: String, required: true, unique: true, trim: true },
  scopeType: { type: String, enum: ['GLOBAL', 'LAB', 'COMPUTER'], required: true },
  labId: { type: String, trim: true },
  computerId: { type: String, trim: true },
  forceMode: { type: String, enum: ['OFF', 'ON'], required: true, default: 'OFF' },
  desiredState: { type: String, enum: ['DISABLED', 'ENABLE_REQUESTED', 'ENABLED', 'DISABLE_REQUESTED', 'ERROR', 'UNKNOWN'], default: 'DISABLED' },
  appliedState: { type: String, enum: ['DISABLED', 'ENABLE_REQUESTED', 'ENABLED', 'DISABLE_REQUESTED', 'ERROR', 'UNKNOWN'], default: 'UNKNOWN' },
  applyResult: { type: String, enum: ['PENDING', 'APPLIED', 'FAILED', 'OFFLINE', 'REQUIRES_RESTART'], default: 'PENDING' },
  configVersion: { type: Number, required: true, default: 1 },
  launchUrl: { type: String, required: true },
  browserMode: { type: String, enum: ['KIOSK', 'FULLSCREEN', 'WINDOWED'], default: 'KIOSK' },
  disableDevTools: { type: Boolean, default: true },
  preventClose: { type: Boolean, default: true },
  autoEndOnSessionEnd: { type: Boolean, default: true },
  allowedApplications: { type: [String], default: [] },
  controlledByRoles: { type: [String], default: ['SUPER_ADMIN', 'FACULTY'] },
  updatedBy: { type: String, required: true },
  reason: { type: String, trim: true, maxlength: 300 },
  lastAppliedAt: Date,
  lastError: { type: String, trim: true, maxlength: 500 }
}, { timestamps: true })

schema.index({ scopeType: 1, labId: 1, computerId: 1 })
schema.index({ computerId: 1, configVersion: -1 })

export const WindowsPolicy = mongoose.models.WindowsPolicy ?? mongoose.model<WindowsPolicyDocument>('WindowsPolicy', schema)
