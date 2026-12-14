import bcrypt from 'bcryptjs'
import { connectDatabase, disconnectDatabase } from '../db/mongoose.js'
import { env } from '../config/env.js'
import { User } from '../models/user.js'

async function seedAdmin() {
  await connectDatabase(env.MONGODB_URI, env.MONGODB_SERVER_SELECTION_TIMEOUT_MS)

  const identity = process.env.SEED_ADMIN_IDENTITY?.trim().toLowerCase()
  const password = process.env.SEED_ADMIN_PASSWORD
  if (!identity || !password) throw new Error('SEED_ADMIN_IDENTITY and SEED_ADMIN_PASSWORD are required')
  if (password.length < 12) throw new Error('SEED_ADMIN_PASSWORD must contain at least 12 characters')

  const existing = await User.findOne({ identity })
  if (existing) {
    console.log('Super Admin seed account already exists')
  } else {
    await User.create({
      userId: `user-${identity}`,
      identity,
      name: 'Kalasalingam System Administrator',
      role: 'SUPER_ADMIN',
      passwordHash: await bcrypt.hash(password, 12),
      labIds: [],
      active: true
    })
    console.log('Super Admin seed account created')
  }

  await disconnectDatabase()
}

seedAdmin().catch(async error => {
  console.error(error instanceof Error ? error.message : 'Admin seed failed')
  await disconnectDatabase()
  process.exit(1)
})
