import type { NextFunction, Request, Response } from 'express'
import jwt from 'jsonwebtoken'
import { corsOrigins, env } from '../config/env.js'
import type { UniLabRole } from '../models/user.js'

export interface AuthClaims {
  sub: string
  role: UniLabRole
  labIds: string[]
}

declare global {
  namespace Express {
    interface Request {
      auth?: AuthClaims
    }
  }
}

export function requireAuth(request: Request, response: Response, next: NextFunction) {
  const token = (request as Request & { cookies?: Record<string, string> }).cookies?.[env.AUTH_COOKIE_NAME]
  if (!token) {
    return response.status(401).json({ error: { code: 'UNAUTHENTICATED', message: 'Sign-in required.' } })
  }

  try {
    request.auth = jwt.verify(token, env.JWT_SECRET) as AuthClaims
    return next()
  } catch {
    return response.status(401).json({ error: { code: 'INVALID_SESSION', message: 'Your session is invalid or expired.' } })
  }
}

export function requireRole(...roles: UniLabRole[]) {
  return (request: Request, response: Response, next: NextFunction) => {
    if (!request.auth || !roles.includes(request.auth.role)) {
      return response.status(403).json({ error: { code: 'FORBIDDEN', message: 'You cannot perform this action.' } })
    }
    return next()
  }
}

export function requireLabAccess(request: Request, response: Response, next: NextFunction) {
  const labId = request.params.labId
  if (request.auth?.role === 'SUPER_ADMIN') return next()
  if (typeof labId === 'string' && request.auth?.labIds.includes(labId)) return next()
  return response.status(403).json({ error: { code: 'LAB_FORBIDDEN', message: 'You cannot access this laboratory.' } })
}

export function requireSameOrigin(request: Request, response: Response, next: NextFunction) {
  if (!['POST', 'PUT', 'PATCH', 'DELETE'].includes(request.method)) return next()
  const origin = request.headers.origin
  if (!origin) return next()
  if (corsOrigins.includes(origin)) return next()
  return response.status(403).json({ error: { code: 'ORIGIN_FORBIDDEN', message: 'Cross-origin requests are not allowed.' } })
}
