import mongoose from 'mongoose'

export type AcademicYearStatus = 'DRAFT' | 'ACTIVE' | 'CLOSED'

export interface AcademicYearDocument {
  academicYearId: string
  name: string
  startDate: Date
  endDate: Date
  status: AcademicYearStatus
  createdBy: string
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<AcademicYearDocument>({
  academicYearId: { type: String, required: true, unique: true, trim: true },
  name: { type: String, required: true, unique: true, trim: true },
  startDate: { type: Date, required: true },
  endDate: { type: Date, required: true },
  status: { type: String, enum: ['DRAFT', 'ACTIVE', 'CLOSED'], default: 'DRAFT', index: true },
  createdBy: { type: String, required: true, trim: true }
}, { timestamps: true })

export const AcademicYear = mongoose.models.AcademicYear ?? mongoose.model<AcademicYearDocument>('AcademicYear', schema)
