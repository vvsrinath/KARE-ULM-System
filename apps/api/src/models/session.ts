import mongoose from 'mongoose'

export type SessionStatus = 'ACTIVE' | 'EXPIRING' | 'ENDED' | 'AWAITING_APPROVAL'

export interface SessionDocument {
  sessionId: string
  scheduleId: string
  studentId: string
  computerId: string
  labId: string
  status: SessionStatus
  startUtc: Date
  endUtc: Date
  attendanceEventId?: string
  createdAt: Date
  updatedAt: Date
}

const sessionSchema = new mongoose.Schema<SessionDocument>({
  sessionId: { type: String, required: true, unique: true, trim: true },
  scheduleId: { type: String, required: true, trim: true },
  studentId: { type: String, required: true, trim: true },
  computerId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  status: { type: String, enum: ['ACTIVE', 'EXPIRING', 'ENDED', 'AWAITING_APPROVAL'], required: true },
  startUtc: { type: Date, required: true },
  endUtc: { type: Date, required: true },
  attendanceEventId: { type: String, trim: true }
}, { timestamps: true })

sessionSchema.index({ labId: 1, status: 1, endUtc: 1 })
sessionSchema.index({ studentId: 1, startUtc: -1 })
sessionSchema.index({ computerId: 1, startUtc: -1 })
sessionSchema.index({ studentId: 1, status: 1 }, { unique: true, partialFilterExpression: { status: 'ACTIVE' } })
sessionSchema.index({ computerId: 1, status: 1 }, { unique: true, partialFilterExpression: { status: 'ACTIVE' } })

export const Session = mongoose.models.Session ?? mongoose.model<SessionDocument>('Session', sessionSchema)
