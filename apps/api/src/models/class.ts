import mongoose from 'mongoose'

export interface ClassDocument {
  classId: string
  departmentId: string
  academicYearId: string
  name: string
  section?: string
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<ClassDocument>({
  classId: { type: String, required: true, unique: true, trim: true },
  departmentId: { type: String, required: true, trim: true },
  academicYearId: { type: String, required: true, trim: true },
  name: { type: String, required: true, trim: true },
  section: { type: String, trim: true },
  active: { type: Boolean, default: true }
}, { timestamps: true })

schema.index({ departmentId: 1, academicYearId: 1 })
schema.index({ academicYearId: 1, active: 1 })

export const ClassModel = mongoose.models.Class ?? mongoose.model<ClassDocument>('Class', schema)
