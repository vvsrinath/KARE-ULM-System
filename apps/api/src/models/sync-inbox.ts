import mongoose from 'mongoose'

export interface SyncInboxDocument {
  eventId: string
  eventType: string
  schemaVersion: number
  sourceLabId: string
  sourceDeviceId?: string
  payloadHash: string
  payload: Record<string, unknown>
  receivedAt: Date
  processedAt?: Date
  status: 'RECEIVED' | 'PROCESSED' | 'DUPLICATE' | 'REJECTED' | 'FAILED'
  error?: string
}

const schema = new mongoose.Schema<SyncInboxDocument>({
  eventId: { type: String, required: true, unique: true, trim: true },
  eventType: { type: String, required: true, trim: true },
  schemaVersion: { type: Number, required: true },
  sourceLabId: { type: String, required: true, trim: true },
  sourceDeviceId: { type: String, trim: true },
  payloadHash: { type: String, required: true },
  payload: { type: mongoose.Schema.Types.Mixed, required: true },
  receivedAt: { type: Date, required: true, default: () => new Date() },
  processedAt: Date,
  status: { type: String, enum: ['RECEIVED', 'PROCESSED', 'DUPLICATE', 'REJECTED', 'FAILED'], required: true },
  error: String
}, { timestamps: false })

schema.index({ sourceLabId: 1, receivedAt: -1 })
schema.index({ status: 1, receivedAt: -1 })

export const SyncInbox = mongoose.models.SyncInbox ?? mongoose.model<SyncInboxDocument>('SyncInbox', schema)
