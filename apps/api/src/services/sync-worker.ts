import { LabPeer } from '../models/lab-peer.js'
import { SyncOutbox } from '../models/sync-outbox.js'
import { logger } from '../lib/logger.js'

const MAX_ATTEMPTS = 10

function backoffMs(attempt: number) {
  return Math.min(5 * 60_000, 1000 * 2 ** Math.max(0, attempt - 1))
}

export async function enqueueOutboxEvent(input: {
  eventId: string; eventType: string; schemaVersion: number; sourceLabId: string;
  aggregateType: string; aggregateId: string; payload: Record<string, unknown>; payloadHash: string;
}) {
  await SyncOutbox.updateOne(
    { eventId: input.eventId },
    { $setOnInsert: { ...input, status: 'PENDING', attemptCount: 0, nextAttemptAt: new Date(), createdAt: new Date() } },
    { upsert: true }
  )
}

async function postToPeer(peerBaseUrl: string, token: string, body: unknown) {
  const res = await fetch(`${peerBaseUrl.replace(/\/$/, '')}/api/events/ingest`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', ...(token ? { authorization: `Bearer ${token}` } : {}) },
    body: JSON.stringify(body)
  })
  const text = await res.text()
  let json: any = null
  try { json = JSON.parse(text) } catch {}
  return { ok: res.ok, status: res.status, json, text }
}

export async function runSyncOnce() {
  const peers = await LabPeer.find({ enabled: true }).lean()
  if (peers.length === 0) return { peers: 0, sent: 0, failed: 0 }

  const now = new Date()
  const items = await SyncOutbox.find({
    status: { $in: ['PENDING', 'FAILED'] },
    $or: [{ nextAttemptAt: { $exists: false } }, { nextAttemptAt: { $lte: now } }],
    attemptCount: { $lt: MAX_ATTEMPTS }
  }).sort({ createdAt: 1 }).limit(100).lean()

  let sent = 0; let failed = 0
  for (const item of items) {
    for (const peer of peers) {
      if (peer.labId === item.sourceLabId) continue
      try {
        const r = await postToPeer(peer.baseUrl, process.env.SYNC_PEER_TOKEN ?? '', item.payload)
        if (r.ok || r.status === 409 || r.json?.status === 'DUPLICATE') {
          await SyncOutbox.updateOne({ eventId: item.eventId }, { $set: { status: 'ACKED', ackedAt: new Date(), lastAttemptAt: new Date() }, $inc: { attemptCount: 1 } })
          await LabPeer.updateOne({ peerId: peer.peerId }, { $set: { lastSyncAt: new Date(), lastSeenAt: new Date() } })
          sent++
        } else {
          const attemptCount = (item.attemptCount ?? 0) + 1
          await SyncOutbox.updateOne({ eventId: item.eventId }, { $set: { status: attemptCount >= MAX_ATTEMPTS ? 'DEAD' : 'FAILED', lastAttemptAt: new Date(), nextAttemptAt: new Date(Date.now() + backoffMs(attemptCount)) }, $inc: { attemptCount: 1 } })
          failed++
        }
      } catch (e: any) {
        const attemptCount = (item.attemptCount ?? 0) + 1
        await SyncOutbox.updateOne({ eventId: item.eventId }, { $set: { status: attemptCount >= MAX_ATTEMPTS ? 'DEAD' : 'FAILED', lastAttemptAt: new Date(), nextAttemptAt: new Date(Date.now() + backoffMs(attemptCount)) }, $inc: { attemptCount: 1 } })
        logger.warn('sync.delivery_failed', { peer: peer.labId, eventId: item.eventId, message: e?.message })
        failed++
      }
    }
  }
  return { peers: peers.length, sent, failed }
}

export function startSyncWorker(intervalMs = Number(process.env.SYNC_INTERVAL_MS ?? 15000)) {
  if (process.env.SYNC_WORKER_ENABLED !== 'true') {
    logger.info('sync.worker.disabled')
    return
  }
  logger.info('sync.worker.started', { intervalMs })
  const timer = setInterval(() => { void runSyncOnce().catch((e) => logger.error('sync.worker.error', { message: e?.message })) }, intervalMs)
  return () => clearInterval(timer)
}
