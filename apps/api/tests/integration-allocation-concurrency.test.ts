import test from 'node:test'
import assert from 'node:assert/strict'
import mongoose from 'mongoose'

// Integration/concurrency test (runs only when MONGODB_URI_TEST is provided).
// Example (replica set recommended):
//   MONGODB_URI_TEST="mongodb://127.0.0.1:27017/unilab_test?replicaSet=rs0" npm run test

const uri = process.env.MONGODB_URI_TEST

test('permanent assignment conflict is enforced (concurrency/index)', { skip: !uri }, async () => {
  await mongoose.connect(uri!, { serverSelectionTimeoutMS: 3000 })
  const db = mongoose.connection.db!
  const col = db.collection('permanent_assignments_test')
  await col.deleteMany({})
  await col.createIndex({ computerId: 1, academicYearId: 1, status: 1 }, { unique: true, partialFilterExpression: { status: 'ACTIVE' } })

  const base = { assignmentId: 'a1', studentId: 's1', computerId: 'pc-1', labId: 'lab-1', academicYearId: 'ay-1', status: 'ACTIVE', validFrom: new Date() }
  await col.insertOne({ ...base } as any)

  const results = await Promise.allSettled([
    col.insertOne({ ...base, assignmentId: 'a2', studentId: 's2' } as any),
    col.insertOne({ ...base, assignmentId: 'a3', studentId: 's3' } as any)
  ])

  const rejected = results.filter(r => r.status === 'rejected')
  assert.ok(rejected.length >= 1, 'at least one conflicting insert must fail')
  const winnerCount = await col.countDocuments({ computerId: 'pc-1', academicYearId: 'ay-1', status: 'ACTIVE' })
  assert.equal(winnerCount, 1)

  await col.deleteMany({})
  await mongoose.disconnect()
})
