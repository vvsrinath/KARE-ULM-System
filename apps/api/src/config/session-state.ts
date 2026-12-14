import type { SessionStatus } from '../models/session.js'

export const validSessionTransitions: Record<SessionStatus, SessionStatus[]> = {
  ACTIVE: ['EXPIRING', 'ENDED', 'AWAITING_APPROVAL'],
  EXPIRING: ['ENDED', 'AWAITING_APPROVAL', 'ACTIVE'],
  ENDED: [],
  AWAITING_APPROVAL: ['ACTIVE', 'ENDED']
}

export function canTransitionSession(from: SessionStatus, to: SessionStatus) {
  return from === to || validSessionTransitions[from].includes(to)
}
