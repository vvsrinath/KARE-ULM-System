import mongoose from 'mongoose'

export interface AuditEventDocument {
  eventId: string
  labId: string
  actorId: string
  actorRole: 'SUPER_ADMIN' | 'FACULTY' | 'STUDENT' | 'SYSTEM'
  action: string
  resourceType: string
  resourceId: string
  reason?: string
  metadata: Record<string, unknown>
  occurredAt: Date
}

const auditEventSchema = new mongoose.Schema<AuditEventDocument>({
  eventId: { type: String, required: true, unique: true },
  labId: { type: String, required: true, index: true },
  actorId: { type: String, required: true },
  actorRole: { type: String, enum: ['SUPER_ADMIN', 'FACULTY', 'STUDENT', 'SYSTEM'], required: true },
  action: { type: String, required: true },
  resourceType: { type: String, required: true },
  resourceId: { type: String, required: true },
  reason: { type: String, trim: true },
  metadata: { type: mongoose.Schema.Types.Mixed, default: {} },
  occurredAt: { type: Date, required: true, default: () => new Date() }
}, { timestamps: false })

auditEventSchema.index({ labId: 1, occurredAt: -1 })
auditEventSchema.index({ resourceType: 1, resourceId: 1, occurredAt: -1 })

export const AuditEvent = mongoose.models.AuditEvent ?? mongoose.model<AuditEventDocument>('AuditEvent', auditEventSchema)
