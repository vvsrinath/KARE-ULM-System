import mongoose from 'mongoose'

export type MaintenanceStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CANCELLED'

export interface ComputerMaintenanceDocument {
  maintenanceId: string
  computerId: string
  labId: string
  reportedBy: string
  assignedTo?: string
  status: MaintenanceStatus
  fault: string
  notes?: string
  openedAt: Date
  resolvedAt?: Date
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<ComputerMaintenanceDocument>({
  maintenanceId: { type: String, required: true, unique: true, trim: true },
  computerId: { type: String, required: true, trim: true },
  labId: { type: String, required: true, trim: true },
  reportedBy: { type: String, required: true, trim: true },
  assignedTo: { type: String, trim: true },
  status: { type: String, enum: ['OPEN', 'IN_PROGRESS', 'RESOLVED', 'CANCELLED'], default: 'OPEN' },
  fault: { type: String, required: true, trim: true, maxlength: 500 },
  notes: { type: String, trim: true, maxlength: 1000 },
  openedAt: { type: Date, required: true, default: () => new Date() },
  resolvedAt: Date
}, { timestamps: true })

schema.index({ computerId: 1, status: 1, openedAt: -1 })
schema.index({ labId: 1, status: 1 })

export const ComputerMaintenance = mongoose.models.ComputerMaintenance ?? mongoose.model<ComputerMaintenanceDocument>('ComputerMaintenance', schema)
