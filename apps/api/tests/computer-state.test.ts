import assert from 'node:assert/strict'
import test from 'node:test'
import { canTransitionComputer } from '../src/config/computer-state.js'

test('allows occupied to expiring transition', () => {
  assert.equal(canTransitionComputer('OCCUPIED', 'EXPIRING'), true)
})

test('allows locked to available only through an approved release transition', () => {
  assert.equal(canTransitionComputer('LOCKED', 'AVAILABLE'), true)
  assert.equal(canTransitionComputer('AVAILABLE', 'LOCKED'), false)
})

test('offline computers can return to available', () => {
  assert.equal(canTransitionComputer('OFFLINE', 'AVAILABLE'), true)
})
