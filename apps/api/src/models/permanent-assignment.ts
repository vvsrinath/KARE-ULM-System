import mongoose from 'mongoose'

export type AssignmentStatus = 'ACTIVE' | 'REPLACED' | 'ENDED' | 'CANCELLED'

export interface PermanentAssignmentDocument {
  assignmentId: string
  studentId: string
  computerId: string
  labId: string
  academicYearId: string
  assignedBy: string
  validFrom: Date
  validUntil?: Date
  status: AssignmentStatus
  reason?: string
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<PermanentAssignmentDocument>({
  assignmentId: { type: String, required: true, unique: true, trim: true },
  studentId: { type: String, required: true, trim: true },
  computerId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  academicYearId: { type: String, required: true, trim: true },
  assignedBy: { type: String, required: true, trim: true },
  validFrom: { type: Date, required: true },
  validUntil: Date,
  status: { type: String, enum: ['ACTIVE', 'REPLACED', 'ENDED', 'CANCELLED'], required: true, default: 'ACTIVE' },
  reason: { type: String, trim: true, maxlength: 300 }
}, { timestamps: true })

schema.index({ studentId: 1, academicYearId: 1, status: 1 })
schema.index({ computerId: 1, academicYearId: 1, status: 1 })
schema.index({ labId: 1, academicYearId: 1, status: 1 })
schema.index({ validFrom: 1, validUntil: 1 })

export const PermanentAssignment = mongoose.models.PermanentAssignment ?? mongoose.model<PermanentAssignmentDocument>('PermanentAssignment', schema)
