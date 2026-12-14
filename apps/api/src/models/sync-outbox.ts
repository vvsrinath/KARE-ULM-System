import mongoose from 'mongoose'

export interface SyncOutboxDocument {
  eventId: string
  eventType: string
  schemaVersion: number
  sourceLabId: string
  aggregateType: string
  aggregateId: string
  payload: Record<string, unknown>
  payloadHash: string
  status: 'PENDING' | 'SENT' | 'ACKED' | 'FAILED' | 'DEAD'
  attemptCount: number
  nextAttemptAt?: Date
  lastAttemptAt?: Date
  ackedAt?: Date
  createdAt: Date
}

const schema = new mongoose.Schema<SyncOutboxDocument>({
  eventId: { type: String, required: true, unique: true, trim: true },
  eventType: { type: String, required: true, trim: true },
  schemaVersion: { type: Number, required: true },
  sourceLabId: { type: String, required: true, trim: true },
  aggregateType: { type: String, required: true, trim: true },
  aggregateId: { type: String, required: true, trim: true },
  payload: { type: mongoose.Schema.Types.Mixed, required: true },
  payloadHash: { type: String, required: true },
  status: { type: String, enum: ['PENDING', 'SENT', 'ACKED', 'FAILED', 'DEAD'], required: true, default: 'PENDING' },
  attemptCount: { type: Number, required: true, default: 0 },
  nextAttemptAt: Date,
  lastAttemptAt: Date,
  ackedAt: Date,
  createdAt: { type: Date, required: true, default: () => new Date() }
}, { timestamps: false })

schema.index({ status: 1, nextAttemptAt: 1 })
schema.index({ aggregateType: 1, aggregateId: 1, createdAt: -1 })

export const SyncOutbox = mongoose.models.SyncOutbox ?? mongoose.model<SyncOutboxDocument>('SyncOutbox', schema)
