import mongoose from 'mongoose'

export type PracticalSessionStatus = 'SCHEDULED' | 'ACTIVE' | 'COMPLETED' | 'CANCELLED'

export interface PracticalSessionDocument {
  practicalSessionId: string
  labId: string
  academicYearId: string
  departmentId: string
  classId: string
  subjectCode: string
  facultyId: string
  sessionDate: string
  startUtc: Date
  endUtc: Date
  status: PracticalSessionStatus
  createdBy: string
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<PracticalSessionDocument>({
  practicalSessionId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  academicYearId: { type: String, required: true, trim: true },
  departmentId: { type: String, required: true, trim: true },
  classId: { type: String, required: true, trim: true },
  subjectCode: { type: String, required: true, trim: true },
  facultyId: { type: String, required: true, trim: true },
  sessionDate: { type: String, required: true, trim: true },
  startUtc: { type: Date, required: true },
  endUtc: { type: Date, required: true },
  status: { type: String, enum: ['SCHEDULED', 'ACTIVE', 'COMPLETED', 'CANCELLED'], default: 'SCHEDULED' },
  createdBy: { type: String, required: true, trim: true }
}, { timestamps: true })

schema.index({ labId: 1, sessionDate: 1, startUtc: 1 })
schema.index({ facultyId: 1, startUtc: 1 })
schema.index({ classId: 1, startUtc: 1 })
schema.index({ labId: 1, status: 1, startUtc: 1 })

export const PracticalSession = mongoose.models.PracticalSession ?? mongoose.model<PracticalSessionDocument>('PracticalSession', schema)
