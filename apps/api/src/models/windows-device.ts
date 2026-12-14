import mongoose from 'mongoose'

export interface WindowsDeviceDocument {
  computerId: string
  labId: string
  devicePublicId: string
  credentialHash: string
  certFingerprintSha256?: string
  certPublicKeyPem?: string
  certSubject?: string
  certIssuedAt?: Date
  certExpiresAt?: Date
  certRevokedAt?: Date
  authMode: 'TOKEN_HASH' | 'MTLS_CERT'
  enrollmentStatus: 'PENDING' | 'ENROLLED' | 'RETIRED'
  agentVersion?: string
  lastSeenAt?: Date
  lastConfigVersionApplied?: number
  desiredConfigVersion?: number
  appliedState: 'PENDING' | 'APPLIED' | 'FAILED' | 'OFFLINE' | 'REQUIRES_RESTART'
  lastError?: string
  disabled: boolean
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<WindowsDeviceDocument>({
  computerId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  devicePublicId: { type: String, required: true, unique: true, trim: true },
  credentialHash: { type: String, required: true },
  certFingerprintSha256: { type: String, trim: true, index: true },
  certPublicKeyPem: { type: String },
  certSubject: { type: String, trim: true },
  certIssuedAt: Date,
  certExpiresAt: Date,
  certRevokedAt: Date,
  authMode: { type: String, enum: ['TOKEN_HASH', 'MTLS_CERT'], default: 'TOKEN_HASH' },
  enrollmentStatus: { type: String, enum: ['PENDING', 'ENROLLED', 'RETIRED'], default: 'PENDING' },
  agentVersion: { type: String, trim: true },
  lastSeenAt: Date,
  lastConfigVersionApplied: Number,
  desiredConfigVersion: Number,
  appliedState: { type: String, enum: ['PENDING', 'APPLIED', 'FAILED', 'OFFLINE', 'REQUIRES_RESTART'], default: 'PENDING' },
  lastError: { type: String, trim: true, maxlength: 500 },
  disabled: { type: Boolean, default: false }
}, { timestamps: true })

schema.index({ labId: 1, disabled: 1 })
schema.index({ lastSeenAt: 1 })

export const WindowsDevice = mongoose.models.WindowsDevice ?? mongoose.model<WindowsDeviceDocument>('WindowsDevice', schema)
