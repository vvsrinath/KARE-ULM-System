import mongoose from 'mongoose'

export type UniLabRole = 'SUPER_ADMIN' | 'FACULTY' | 'STUDENT'

export interface UserDocument {
  userId: string
  identity: string
  name: string
  role: UniLabRole
  passwordHash: string
  labIds: string[]
  active: boolean
  failedLoginCount: number
  lockedUntil?: Date
  createdAt: Date
  updatedAt: Date
}

const userSchema = new mongoose.Schema<UserDocument>({
  userId: { type: String, required: true, unique: true, trim: true },
  identity: { type: String, required: true, unique: true, lowercase: true, trim: true },
  name: { type: String, required: true, trim: true },
  role: { type: String, enum: ['SUPER_ADMIN', 'FACULTY', 'STUDENT'], required: true },
  passwordHash: { type: String, required: true, select: false },
  labIds: { type: [String], default: [] },
  active: { type: Boolean, default: true },
  failedLoginCount: { type: Number, default: 0, min: 0 },
  lockedUntil: Date
}, { timestamps: true })

userSchema.index({ role: 1, active: 1 })
userSchema.index({ labIds: 1 })

export const User = mongoose.models.User ?? mongoose.model<UserDocument>('User', userSchema)
