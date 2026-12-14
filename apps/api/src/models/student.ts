import mongoose from 'mongoose'

export interface StudentDocument {
  studentId: string
  registrationNumber: string
  name: string
  active: boolean
  departmentId?: string
  createdAt: Date
  updatedAt: Date
}

const studentSchema = new mongoose.Schema<StudentDocument>({
  studentId: { type: String, required: true, unique: true, trim: true },
  registrationNumber: { type: String, required: true, unique: true, trim: true },
  name: { type: String, required: true, trim: true },
  active: { type: Boolean, default: true },
  departmentId: { type: String, trim: true }
}, { timestamps: true })

studentSchema.index({ name: 'text', registrationNumber: 'text' })
studentSchema.index({ active: 1, departmentId: 1 })

export const Student = mongoose.models.Student ?? mongoose.model<StudentDocument>('Student', studentSchema)
