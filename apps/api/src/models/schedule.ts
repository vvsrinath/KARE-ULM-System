import mongoose from 'mongoose'

export interface ScheduleDocument {
  scheduleId: string
  labId: string
  classId: string
  facultyId: string
  weekday: number
  startUtc: Date
  endUtc: Date
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const scheduleSchema = new mongoose.Schema<ScheduleDocument>({
  scheduleId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  classId: { type: String, required: true, trim: true },
  facultyId: { type: String, required: true, trim: true },
  weekday: { type: Number, required: true, min: 0, max: 6 },
  startUtc: { type: Date, required: true },
  endUtc: { type: Date, required: true },
  active: { type: Boolean, default: true }
}, { timestamps: true })

scheduleSchema.index({ labId: 1, weekday: 1, startUtc: 1 })
scheduleSchema.index({ facultyId: 1, active: 1 })

export const Schedule = mongoose.models.Schedule ?? mongoose.model<ScheduleDocument>('Schedule', scheduleSchema)
