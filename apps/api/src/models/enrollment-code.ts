import mongoose from 'mongoose'

export interface EnrollmentCodeDocument {
  codeId: string
  labId: string
  codeHash: string
  createdBy: string
  createdAt: Date
  expiresAt: Date
  usedAt?: Date
  usedByDeviceId?: string
  active: boolean
}

const schema = new mongoose.Schema<EnrollmentCodeDocument>({
  codeId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  codeHash: { type: String, required: true, unique: true },
  createdBy: { type: String, required: true, trim: true },
  createdAt: { type: Date, required: true, default: () => new Date() },
  expiresAt: { type: Date, required: true },
  usedAt: Date,
  usedByDeviceId: { type: String, trim: true },
  active: { type: Boolean, default: true }
}, { timestamps: false })

schema.index({ labId: 1, active: 1, expiresAt: 1 })

export const EnrollmentCode = mongoose.models.EnrollmentCode ?? mongoose.model<EnrollmentCodeDocument>('EnrollmentCode', schema)
