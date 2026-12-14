import mongoose from 'mongoose'

export interface ComputerHeartbeatDocument {
  computerId: string
  labId: string
  receivedAt: Date
  status: 'CONNECTED' | 'WARNING' | 'OFFLINE'
  agentVersion?: string
}

const heartbeatSchema = new mongoose.Schema<ComputerHeartbeatDocument>({
  computerId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  receivedAt: { type: Date, required: true, default: () => new Date(), index: true },
  status: { type: String, enum: ['CONNECTED', 'WARNING', 'OFFLINE'], default: 'CONNECTED' },
  agentVersion: { type: String, trim: true }
}, { timestamps: false })

heartbeatSchema.index({ labId: 1, receivedAt: -1 })
heartbeatSchema.index({ computerId: 1, receivedAt: -1 })

export const ComputerHeartbeat = mongoose.models.ComputerHeartbeat ?? mongoose.model<ComputerHeartbeatDocument>('ComputerHeartbeat', heartbeatSchema)
