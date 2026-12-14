import type { NextFunction, Request, Response } from 'express'

type Bucket = { count: number; resetAt: number }
const buckets = new Map<string, Bucket>()

export function rateLimit(options: { windowMs: number; max: number; keyPrefix: string }) {
  return (request: Request, response: Response, next: NextFunction) => {
    const ip = request.ip || request.socket.remoteAddress || 'unknown'
    const key = `${options.keyPrefix}:${ip}`
    const now = Date.now()
    const bucket = buckets.get(key)
    if (!bucket || bucket.resetAt <= now) {
      buckets.set(key, { count: 1, resetAt: now + options.windowMs })
      return next()
    }
    if (bucket.count >= options.max) {
      return response.status(429).json({ error: { code: 'RATE_LIMITED', message: 'Too many requests. Please try again later.' } })
    }
    bucket.count += 1
    return next()
  }
}
