import assert from 'node:assert/strict'
import test from 'node:test'
import { canTransitionSession } from '../src/config/session-state.js'

test('active session can expire', () => {
  assert.equal(canTransitionSession('ACTIVE', 'EXPIRING'), true)
})

test('expired session cannot become active', () => {
  assert.equal(canTransitionSession('ENDED', 'ACTIVE'), false)
})

test('approval state can end or renew a session', () => {
  assert.equal(canTransitionSession('AWAITING_APPROVAL', 'ACTIVE'), true)
  assert.equal(canTransitionSession('AWAITING_APPROVAL', 'ENDED'), true)
})
