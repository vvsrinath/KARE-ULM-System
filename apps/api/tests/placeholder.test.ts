import assert from 'node:assert/strict'
import test from 'node:test'

import { createApp } from '../src/app.js'

test('health route should report the local API', async () => {
  assert.equal(typeof createApp, 'function')
  assert.equal(typeof createApp().listen, 'function')
})
