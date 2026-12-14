import mongoose from 'mongoose'

export async function connectDatabase(uri: string, serverSelectionTimeoutMS: number) {
  mongoose.set('strictQuery', true)
  await mongoose.connect(uri, {
    serverSelectionTimeoutMS,
    dbName: undefined
  })
}

export async function disconnectDatabase() {
  await mongoose.disconnect()
}

export function databaseStatus() {
  return {
    connected: mongoose.connection.readyState === 1,
    readyState: mongoose.connection.readyState
  }
}
