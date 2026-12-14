import mongoose from 'mongoose'

export interface DepartmentDocument {
  departmentId: string
  code: string
  name: string
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<DepartmentDocument>({
  departmentId: { type: String, required: true, unique: true, trim: true },
  code: { type: String, required: true, unique: true, uppercase: true, trim: true },
  name: { type: String, required: true, trim: true },
  active: { type: Boolean, default: true }
}, { timestamps: true })

export const Department = mongoose.models.Department ?? mongoose.model<DepartmentDocument>('Department', schema)
