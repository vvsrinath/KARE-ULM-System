import mongoose from 'mongoose'

export interface LabDocument {
  labId: string
  name: string
  code: string
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const labSchema = new mongoose.Schema<LabDocument>({
  labId: { type: String, required: true, unique: true, trim: true },
  name: { type: String, required: true, trim: true },
  code: { type: String, required: true, unique: true, uppercase: true, trim: true },
  active: { type: Boolean, default: true }
}, { timestamps: true })

labSchema.index({ active: 1, code: 1 })

export const Lab = mongoose.models.Lab ?? mongoose.model<LabDocument>('Lab', labSchema)
