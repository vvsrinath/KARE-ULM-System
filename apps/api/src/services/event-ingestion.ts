import { createHash } from 'node:crypto'
import { eventEnvelopeSchema, validateEventPayload } from '../schemas/events.js'
import { SyncInbox } from '../models/sync-inbox.js'

export type IngestResult =
  | { ok: true; eventId: string; status: 'PROCESSED' | 'DUPLICATE'; message: string }
  | { ok: false; status: number; code: string; message: string; details?: unknown }

function hashPayload(payload: unknown) {
  return createHash('sha256').update(JSON.stringify(payload)).digest('hex')
}

export async function ingestEvent(input: unknown): Promise<IngestResult> {
  const parsed = eventEnvelopeSchema.safeParse(input)
  if (!parsed.success) {
    return { ok: false, status: 400, code: 'INVALID_EVENT', message: 'Event envelope validation failed.', details: parsed.error.flatten() }
  }

  const event = parsed.data
  const payloadParsed = validateEventPayload(event.eventType, event.payload)
  if (!payloadParsed.success) {
    return { ok: false, status: 400, code: 'INVALID_EVENT_PAYLOAD', message: 'Event payload validation failed.', details: payloadParsed.error.flatten() }
  }

  const payloadHash = hashPayload(event.payload)
  const existing = await SyncInbox.findOne({ eventId: event.eventId }).lean()
  if (existing) {
    return { ok: true, eventId: event.eventId, status: 'DUPLICATE', message: 'Event already processed.' }
  }

  try {
    await SyncInbox.create({
      eventId: event.eventId,
      eventType: event.eventType,
      schemaVersion: event.schemaVersion,
      sourceLabId: event.sourceLabId,
      sourceDeviceId: event.sourceDeviceId,
      payloadHash,
      payload: event.payload as Record<string, unknown>,
      receivedAt: new Date(event.timestamp),
      processedAt: new Date(),
      status: 'PROCESSED'
    })
  } catch (error) {
    // Unique index race => idempotent duplicate.
    if (typeof error === 'object' && error && 'code' in error && (error as { code?: number }).code === 11000) {
      return { ok: true, eventId: event.eventId, status: 'DUPLICATE', message: 'Event already processed.' }
    }
    throw error
  }

  // Stage 5+: dispatch to domain handlers (computer status, attendance, sync, etc.)
  return { ok: true, eventId: event.eventId, status: 'PROCESSED', message: 'Event processed successfully.' }
}
