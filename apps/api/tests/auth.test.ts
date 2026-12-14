import assert from 'node:assert/strict'
import test from 'node:test'
import type { NextFunction, Request, Response } from 'express'

import { requireRole } from '../src/middleware/auth.js'

test('requireRole rejects students from admin operations', () => {
  let status = 200
  const request = { auth: { sub: 'student-1', role: 'STUDENT', labIds: ['lab-1'] } } as Request
  const response = {
    status(code: number) { status = code; return this },
    json() { return this }
  } as unknown as Response
  const next: NextFunction = () => { throw new Error('next should not be called') }

  requireRole('SUPER_ADMIN')(request, response, next)
  assert.equal(status, 403)
})

test('requireRole allows an authorised super admin', () => {
  let called = false
  const request = { auth: { sub: 'admin-1', role: 'SUPER_ADMIN', labIds: [] } } as Request
  const response = {} as Response
  const next: NextFunction = () => { called = true }

  requireRole('SUPER_ADMIN')(request, response, next)
  assert.equal(called, true)
})
