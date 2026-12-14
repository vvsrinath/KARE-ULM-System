import cors from 'cors'
import cookieParser from 'cookie-parser'
import express, { NextFunction, Request, Response } from 'express'
import { corsOrigins, env } from './config/env.js'
import { databaseStatus } from './db/mongoose.js'
import { logger } from './lib/logger.js'
import { requireSameOrigin } from './middleware/auth.js'
import { requestContext } from './middleware/request-context.js'
import { authRouter } from './routes/auth.js'
import { labsRouter } from './routes/labs.js'
import { sessionsRouter } from './routes/sessions.js'
import { facultyRouter } from './routes/faculty.js'
import { eventsRouter } from './routes/events.js'
import { deviceCommandsRouter } from './routes/device-commands.js'
import { deviceEnrollmentRouter } from './routes/device-enrollment.js'
import { reportsRouter } from './routes/reports.js'
import { deviceConfigRouter } from './routes/device-config.js'
import { allocationsRouter } from './routes/allocations.js'
import { crudRouter } from './routes/crud.js'

export function createApp() {
  const app = express()
  app.disable('x-powered-by')
  app.use(requestContext)
  app.use(cors({ origin: corsOrigins, credentials: true }))
  app.use(cookieParser())
  app.use(express.json({ limit: '64kb' }))
  app.use(requireSameOrigin)

  app.get('/api/health', (_request, response) => {
    const database = databaseStatus()
    const healthy = database.connected

    response.status(healthy ? 200 : 503).json({
      status: healthy ? 'ok' : 'degraded',
      service: 'unilab-api',
      environment: env.NODE_ENV,
      labId: env.LAB_ID,
      database,
      timestamp: new Date().toISOString()
    })
  })

  app.use('/api/auth', authRouter)
  app.use('/api/labs', labsRouter)
  app.use('/api/labs', sessionsRouter)
  app.use('/api/faculty', facultyRouter)
  app.use('/api/events', eventsRouter)
  app.use('/api/labs', deviceCommandsRouter)
  app.use('/api/labs', reportsRouter)
  app.use('/api/labs', deviceConfigRouter)
  app.use('/api', allocationsRouter)
  app.use('/api', crudRouter)
  app.use('/api/device-enrollment', deviceEnrollmentRouter)

  app.use((request, response) => {
    response.status(404).json({
      error: { code: 'NOT_FOUND', message: `No route exists for ${request.method} ${request.path}` },
      requestId: response.locals.requestId,
      timestamp: new Date().toISOString()
    })
  })

  app.use((error: unknown, _request: Request, response: Response, _next: NextFunction) => {
    const message = error instanceof Error ? error.message : 'Unexpected server error'
    logger.error('request.failed', { requestId: response.locals.requestId, message })
    response.status(500).json({
      error: { code: 'INTERNAL_ERROR', message: env.NODE_ENV === 'production' ? 'Unexpected server error' : message },
      requestId: response.locals.requestId,
      timestamp: new Date().toISOString()
    })
  })

  return app
}
