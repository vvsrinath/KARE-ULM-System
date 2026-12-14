import type { ComputerStatus } from '../models/computer.js'

export const validComputerTransitions: Record<ComputerStatus, ComputerStatus[]> = {
  AVAILABLE: ['AUTHENTICATING', 'MAINTENANCE', 'OFFLINE'],
  AUTHENTICATING: ['AVAILABLE', 'OCCUPIED', 'OFFLINE', 'MAINTENANCE'],
  OCCUPIED: ['EXPIRING', 'LOCKED', 'AVAILABLE', 'OFFLINE', 'MAINTENANCE'],
  EXPIRING: ['LOCKED', 'AVAILABLE', 'OFFLINE', 'MAINTENANCE'],
  LOCKED: ['AVAILABLE', 'MAINTENANCE', 'OFFLINE'],
  MAINTENANCE: ['AVAILABLE', 'OFFLINE'],
  OFFLINE: ['AVAILABLE', 'MAINTENANCE']
}

export function canTransitionComputer(from: ComputerStatus, to: ComputerStatus) {
  return from === to || validComputerTransitions[from].includes(to)
}
