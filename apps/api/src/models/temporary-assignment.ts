import mongoose from 'mongoose'

export type TemporaryAssignmentStatus = 'ACTIVE' | 'EXPIRED' | 'CANCELLED' | 'COMPLETED'

export interface TemporaryAssignmentDocument {
  temporaryAssignmentId: string
  studentId: string
  permanentAssignmentId: string
  originalComputerId: string
  temporaryComputerId: string
  labId: string
  practicalSessionId: string
  assignedBy: string
  reason: string
  validFrom: Date
  validUntil: Date
  status: TemporaryAssignmentStatus
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<TemporaryAssignmentDocument>({
  temporaryAssignmentId: { type: String, required: true, unique: true, trim: true },
  studentId: { type: String, required: true, trim: true },
  permanentAssignmentId: { type: String, required: true, trim: true },
  originalComputerId: { type: String, required: true, trim: true },
  temporaryComputerId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  practicalSessionId: { type: String, required: true, trim: true },
  assignedBy: { type: String, required: true, trim: true },
  reason: { type: String, required: true, trim: true, maxlength: 300 },
  validFrom: { type: Date, required: true },
  validUntil: { type: Date, required: true },
  status: { type: String, enum: ['ACTIVE', 'EXPIRED', 'CANCELLED', 'COMPLETED'], required: true, default: 'ACTIVE' }
}, { timestamps: true })

schema.index({ studentId: 1, practicalSessionId: 1, status: 1 })
schema.index({ temporaryComputerId: 1, practicalSessionId: 1, status: 1 })
schema.index({ practicalSessionId: 1, status: 1 })
schema.index({ labId: 1, status: 1, validFrom: 1 })

export const TemporaryAssignment = mongoose.models.TemporaryAssignment ?? mongoose.model<TemporaryAssignmentDocument>('TemporaryAssignment', schema)
