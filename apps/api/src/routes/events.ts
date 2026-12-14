import { Router } from 'express'
import { requireAuth } from '../middleware/auth.js'
import { ingestEvent } from '../services/event-ingestion.js'

export const eventsRouter = Router()

eventsRouter.post('/ingest', requireAuth, async (request, response, next) => {
  try {
    const result = await ingestEvent(request.body)
    if (!result.ok) {
      return response.status(result.status).json({
        success: false,
        error: { code: result.code, message: result.message, details: result.details }
      })
    }

    return response.status(result.status === 'DUPLICATE' ? 200 : 201).json({
      success: true,
      eventId: result.eventId,
      status: result.status,
      message: result.message
    })
  } catch (error) {
    return next(error)
  }
})
