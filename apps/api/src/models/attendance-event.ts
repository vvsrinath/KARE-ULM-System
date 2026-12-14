import mongoose from 'mongoose'

export type AttendanceType = 'SESSION_CHECK_IN' | 'SESSION_CHECK_OUT' | 'CORRECTION'

export interface AttendanceEventDocument {
  eventId: string
  labId: string
  sessionId: string
  studentId: string
  type: AttendanceType
  occurredAt: Date
  source: 'LOCAL' | 'SYNCED'
}

const attendanceEventSchema = new mongoose.Schema<AttendanceEventDocument>({
  eventId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  sessionId: { type: String, required: true, trim: true },
  studentId: { type: String, required: true, trim: true },
  type: { type: String, enum: ['SESSION_CHECK_IN', 'SESSION_CHECK_OUT', 'CORRECTION'], required: true },
  occurredAt: { type: Date, required: true, default: () => new Date() },
  source: { type: String, enum: ['LOCAL', 'SYNCED'], default: 'LOCAL' }
}, { timestamps: false })

attendanceEventSchema.index({ labId: 1, occurredAt: -1 })
attendanceEventSchema.index({ studentId: 1, occurredAt: -1 })
attendanceEventSchema.index({ sessionId: 1, type: 1 })

export const AttendanceEvent = mongoose.models.AttendanceEvent ?? mongoose.model<AttendanceEventDocument>('AttendanceEvent', attendanceEventSchema)
