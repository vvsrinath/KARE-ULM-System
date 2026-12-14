import mongoose from 'mongoose'

export interface SystemSettingDocument {
  key: string
  scopeType: 'GLOBAL' | 'LAB'
  labId?: string
  value: unknown
  updatedBy: string
  createdAt: Date
  updatedAt: Date
}

const schema = new mongoose.Schema<SystemSettingDocument>({
  key: { type: String, required: true, trim: true },
  scopeType: { type: String, enum: ['GLOBAL', 'LAB'], required: true },
  labId: { type: String, trim: true },
  value: { type: mongoose.Schema.Types.Mixed, required: true },
  updatedBy: { type: String, required: true, trim: true }
}, { timestamps: true })

schema.index({ key: 1, scopeType: 1, labId: 1 }, { unique: true })

export const SystemSetting = mongoose.models.SystemSetting ?? mongoose.model<SystemSettingDocument>('SystemSetting', schema)
