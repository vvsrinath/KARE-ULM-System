import bcrypt from 'bcryptjs'
import jwt from 'jsonwebtoken'
import { Router } from 'express'
import { z } from 'zod'
import { env } from '../config/env.js'
import { requireAuth } from '../middleware/auth.js'
import { rateLimit } from '../middleware/rate-limit.js'
import { User } from '../models/user.js'

const loginSchema = z.object({
  identity: z.string().trim().min(3).max(100),
  password: z.string().min(8).max(128)
})

export const authRouter = Router()

authRouter.post('/login', rateLimit({ windowMs: 15 * 60 * 1000, max: 20, keyPrefix: 'login' }), async (request, response, next) => {
  try {
    const parsed = loginSchema.safeParse(request.body)
    if (!parsed.success) {
      return response.status(400).json({ error: { code: 'INVALID_INPUT', message: 'Identity and password are required.' } })
    }

    const identity = parsed.data.identity.toLowerCase()
    const user = await User.findOne({ identity }).select('+passwordHash')

    if (!user || !user.active) {
      return response.status(401).json({ error: { code: 'INVALID_CREDENTIALS', message: 'Sign-in details are incorrect.' } })
    }

    if (user.lockedUntil && user.lockedUntil > new Date()) {
      return response.status(423).json({ error: { code: 'ACCOUNT_LOCKED', message: 'This account is temporarily locked.' } })
    }

    const valid = await bcrypt.compare(parsed.data.password, user.passwordHash)
    if (!valid) {
      const failures = user.failedLoginCount + 1
      user.failedLoginCount = failures
      if (failures >= 5) user.lockedUntil = new Date(Date.now() + 15 * 60 * 1000)
      await user.save()
      return response.status(401).json({ error: { code: 'INVALID_CREDENTIALS', message: 'Sign-in details are incorrect.' } })
    }

    user.failedLoginCount = 0
    user.lockedUntil = undefined
    await user.save()

    const token = jwt.sign(
      { sub: user.userId, role: user.role, labIds: user.labIds },
      env.JWT_SECRET,
      { expiresIn: `${env.AUTH_SESSION_HOURS}h`, issuer: 'unilab-access', audience: 'unilab-web' }
    )

    response.cookie(env.AUTH_COOKIE_NAME, token, {
      httpOnly: true,
      secure: env.NODE_ENV === 'production',
      sameSite: 'strict',
      maxAge: env.AUTH_SESSION_HOURS * 60 * 60 * 1000,
      path: '/'
    })

    return response.json({
      user: { userId: user.userId, name: user.name, role: user.role, labIds: user.labIds }
    })
  } catch (error) {
    return next(error)
  }
})

authRouter.get('/me', requireAuth, (request, response) => {
  response.json({ user: request.auth })
})

authRouter.post('/logout', requireAuth, (_request, response) => {
  response.clearCookie(env.AUTH_COOKIE_NAME, { httpOnly: true, sameSite: 'strict', secure: env.NODE_ENV === 'production', path: '/' })
  response.status(204).send()
})
