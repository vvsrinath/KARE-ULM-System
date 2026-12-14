import mongoose from 'mongoose'

export interface LabPeerDocument {
  peerId: string
  labId: string
  name: string
  baseUrl: string
  certificateFingerprint: string
  enabled: boolean
  lastSeenAt?: Date
  lastSyncAt?: Date
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<LabPeerDocument>({
  peerId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, unique: true, trim: true },
  name: { type: String, required: true, trim: true },
  baseUrl: { type: String, required: true, trim: true },
  certificateFingerprint: { type: String, required: true, trim: true },
  enabled: { type: Boolean, default: true },
  lastSeenAt: Date,
  lastSyncAt: Date
}, { timestamps: true })

export const LabPeer = mongoose.models.LabPeer ?? mongoose.model<LabPeerDocument>('LabPeer', schema)
