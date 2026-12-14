import mongoose from 'mongoose'

export type LabStatus = 'ACTIVE' | 'INACTIVE' | 'MAINTENANCE'

export interface LabDocument {
  labId: string
  name: string
  code: string
  department?: string
  building?: string
  room?: string
  description?: string
  serverIdentity?: string
  serverHostname?: string
  serverAddress?: string
  status: LabStatus
  createdBy?: string
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const labSchema = new mongoose.Schema<LabDocument>({
  labId: { type: String, required: true, unique: true, trim: true },
  name: { type: String, required: true, trim: true },
  code: { type: String, required: true, unique: true, uppercase: true, trim: true },
  department: { type: String, trim: true },
  building: { type: String, trim: true },
  room: { type: String, trim: true },
  description: { type: String, trim: true, maxlength: 500 },
  serverIdentity: { type: String, trim: true },
  serverHostname: { type: String, trim: true },
  serverAddress: { type: String, trim: true },
  status: { type: String, enum: ['ACTIVE', 'INACTIVE', 'MAINTENANCE'], default: 'ACTIVE' },
  createdBy: { type: String, trim: true },
  active: { type: Boolean, default: true }
}, { timestamps: true })

labSchema.index({ active: 1, code: 1 })
labSchema.index({ status: 1, department: 1 })

export const Lab = mongoose.models.Lab ?? mongoose.model<LabDocument>('Lab', labSchema)
