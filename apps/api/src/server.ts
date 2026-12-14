import { createApp } from './app.js'
import { env } from './config/env.js'
import { connectDatabase, disconnectDatabase } from './db/mongoose.js'
import { startSyncWorker } from './services/sync-worker.js'

const app = createApp()

async function start() {
  try {
    await connectDatabase(env.MONGODB_URI, env.MONGODB_SERVER_SELECTION_TIMEOUT_MS)
    console.log(`UniLab database connected: ${env.MONGODB_URI.replace(/\/\/[^@]+@/, '//***@')}`)
  } catch (error) {
    console.warn('UniLab API starting in degraded mode: database unavailable')
    console.warn(error instanceof Error ? error.message : 'Unknown database connection error')
  }

  const stopSync = startSyncWorker()
  const server = app.listen(env.API_PORT, env.API_HOST, () => {
    console.log(`UniLab API listening at http://${env.API_HOST}:${env.API_PORT}`)
  })

  async function shutdown(signal: string) {
    console.log(`Received ${signal}; shutting down UniLab API`)
    if (stopSync) stopSync()
    server.close(async () => {
      await disconnectDatabase()
      process.exit(0)
    })
  }

  process.once('SIGINT', () => void shutdown('SIGINT'))
  process.once('SIGTERM', () => void shutdown('SIGTERM'))
}

void start()
