import mongoose from 'mongoose'

function txUnsupported(error: unknown) {
  const msg = String((error as any)?.message ?? '')
  return msg.includes('Transaction numbers are only allowed') || msg.toLowerCase().includes('replica set')
}

/**
 * Runs work in a MongoDB transaction when supported (replica set).
 * Falls back to non-transactional execution on standalone Mongo (dev).
 * Production should use replica set; unique indexes still protect critical constraints.
 */
export async function withOptionalTransaction<T>(fn: (session: mongoose.ClientSession | null) => Promise<T>): Promise<T> {
  // Allow explicit disable for local standalone Mongo.
  if (process.env.MONGO_TRANSACTIONS === 'false') return fn(null)
  const session = await mongoose.startSession()
  try {
    session.startTransaction()
    const result = await fn(session)
    await session.commitTransaction()
    return result
  } catch (error) {
    try { await session.abortTransaction() } catch { /* ignore */ }
    // If transaction unsupported and we can safely detect it was the transaction mechanism (not our write),
    // fallback only when explicitly allowed. Default: fallback for dev convenience.
    if (txUnsupported(error) && process.env.MONGO_TRANSACTIONS !== 'true') {
      return fn(null)
    }
    throw error
  } finally {
    await session.endSession()
  }
}
