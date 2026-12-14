import mongoose from 'mongoose'

export type ComputerStatus = 'AVAILABLE' | 'AUTHENTICATING' | 'OCCUPIED' | 'EXPIRING' | 'LOCKED' | 'MAINTENANCE' | 'OFFLINE'

export interface ComputerDocument {
  computerId: string
  labId: string
  name: string
  status: ComputerStatus
  lastHeartbeatAt?: Date
  active: boolean
  createdAt: Date
  updatedAt: Date
}

const computerSchema = new mongoose.Schema<ComputerDocument>({
  computerId: { type: String, required: true, unique: true, trim: true },
  labId: { type: String, required: true, trim: true },
  name: { type: String, required: true, trim: true },
  status: { type: String, enum: ['AVAILABLE', 'AUTHENTICATING', 'OCCUPIED', 'EXPIRING', 'LOCKED', 'MAINTENANCE', 'OFFLINE'], default: 'AVAILABLE' },
  lastHeartbeatAt: Date,
  active: { type: Boolean, default: true }
}, { timestamps: true })

computerSchema.index({ labId: 1, status: 1 })
computerSchema.index({ labId: 1, active: 1 })

export const Computer = mongoose.models.Computer ?? mongoose.model<ComputerDocument>('Computer', computerSchema)
