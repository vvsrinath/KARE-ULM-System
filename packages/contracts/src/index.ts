export type Role = 'SUPER_ADMIN' | 'FACULTY' | 'STUDENT'

export type RegistrationStatus = 'PENDING' | 'COMPLETED' | 'VERIFIED' | 'DISABLED'

export type AcademicYearStatus = 'DRAFT' | 'ACTIVE' | 'CLOSED'

export type EnrollmentStatus = 'PENDING' | 'ENROLLED' | 'RETIRED'

export type ComputerOperationalStatus =
  | 'AVAILABLE'
  | 'OCCUPIED'
  | 'RESERVED'
  | 'MAINTENANCE'
  | 'OFFLINE'
  | 'DISABLED'
  | 'LOCKED'

/** Legacy/UI state used by early prototype screens; prefer ComputerOperationalStatus for inventory. */
export type ComputerStatus =
  | 'AVAILABLE'
  | 'AUTHENTICATING'
  | 'OCCUPIED'
  | 'EXPIRING'
  | 'LOCKED'
  | 'MAINTENANCE'
  | 'OFFLINE'

export type PracticalSessionStatus = 'SCHEDULED' | 'ACTIVE' | 'COMPLETED' | 'CANCELLED'

export type AssignmentStatus = 'ACTIVE' | 'REPLACED' | 'ENDED' | 'CANCELLED'

export type TemporaryAssignmentStatus = 'ACTIVE' | 'EXPIRED' | 'CANCELLED' | 'COMPLETED'

export type MaintenanceStatus = 'OPEN' | 'IN_PROGRESS' | 'RESOLVED' | 'CANCELLED'

export type AttendanceType = 'CHECK_IN' | 'CHECK_OUT' | 'PRESENT' | 'ABSENT' | 'CORRECTION'

export type ForceModeState = 'OFF' | 'ON'

export type ForceModeStatus =
  | 'DISABLED'
  | 'ENABLE_REQUESTED'
  | 'ENABLED'
  | 'DISABLE_REQUESTED'
  | 'ERROR'
  | 'UNKNOWN'

export type DesiredAppliedState = 'PENDING' | 'APPLIED' | 'FAILED' | 'OFFLINE' | 'REQUIRES_RESTART'

export interface ApiErrorBody {
  error: { code: string; message: string; details?: unknown }
  requestId: string
  timestamp: string
}

export interface ApiSuccess<T> {
  data: T
  meta?: Record<string, unknown>
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  service: 'unilab-api'
  environment: string
  labId: string
  database: { connected: boolean; readyState: number }
  timestamp: string
}

export interface AuthUser {
  userId: string
  name: string
  role: Role
  labIds: string[]
  studentId?: string
  facultyId?: string
}

export interface LoginRequest {
  identity: string
  password: string
}

export interface LoginResponse {
  user: AuthUser
}

export interface StudentRegistrationRequest {
  registrationNumber: string
  fullName: string
  departmentId: string
  classId: string
  email?: string
  password: string
}

export interface Lab {
  labId: string
  name: string
  code: string
  active: boolean
}

export interface Computer {
  computerId: string
  labId: string
  name: string
  hostname?: string
  enrollmentStatus?: EnrollmentStatus
  operationalStatus?: ComputerOperationalStatus
  status?: ComputerStatus
  lastHeartbeatAt?: string
  active: boolean
}

export interface AcademicYear {
  academicYearId: string
  name: string
  startDate: string
  endDate: string
  status: AcademicYearStatus
}

export interface PracticalSession {
  practicalSessionId: string
  labId: string
  academicYearId: string
  departmentId: string
  classId: string
  subjectCode: string
  facultyId: string
  sessionDate: string
  startTime: string
  endTime: string
  status: PracticalSessionStatus
}

export interface PermanentAssignment {
  assignmentId: string
  studentId: string
  computerId: string
  labId: string
  academicYearId: string
  assignedBy: string
  validFrom: string
  validUntil?: string
  status: AssignmentStatus
  reason?: string
}

export interface TemporaryAssignment {
  temporaryAssignmentId: string
  studentId: string
  permanentAssignmentId: string
  originalComputerId: string
  temporaryComputerId: string
  labId: string
  practicalSessionId: string
  assignedBy: string
  reason: string
  validFrom: string
  validUntil: string
  status: TemporaryAssignmentStatus
}

export interface WindowsPolicyConfig {
  policyId: string
  labId?: string
  computerId?: string
  forceMode: ForceModeState
  desiredState: ForceModeStatus
  appliedState: ForceModeStatus
  applyResult: DesiredAppliedState
  configVersion: number
  /** Desired managed launch URL (local UniLab PWA). */
  launchUrl: string
  /** Desired browser mode. Full enforcement requires Windows/Chrome policy, not browser JS. */
  browserMode: 'KIOSK' | 'FULLSCREEN' | 'WINDOWED'
  /** Desired policy: disable DevTools via managed Chrome policy where supported. */
  disableDevTools: boolean
  /** Desired policy: block close/restart via managed Windows/Chrome policy; browser cannot guarantee. */
  preventClose: boolean
  /** When true, backend marks session ended at schedule end and device agent must lock/sign out per approved policy. */
  autoEndOnSessionEnd: boolean
  /** Only SUPER_ADMIN/FACULTY may change this policy. */
  controlledByRoles: Array<'SUPER_ADMIN' | 'FACULTY'>
  allowedApplications: string[]
  updatedBy: string
  updatedAt: string
  lastAppliedAt?: string
  lastError?: string
}

export type EventType =
  | 'STUDENT_REGISTERED'
  | 'STUDENT_LOGIN_RECORDED'
  | 'COMPUTER_REGISTERED'
  | 'COMPUTER_STATUS_CHANGED'
  | 'COMPUTER_HEARTBEAT'
  | 'ATTENDANCE_RECORDED'
  | 'PRACTICAL_SESSION_UPDATED'
  | 'PERMANENT_ASSIGNMENT_CHANGED'
  | 'TEMPORARY_ASSIGNMENT_CHANGED'
  | 'MAINTENANCE_UPDATED'
  | 'WINDOWS_POLICY_STATUS_UPDATED'
  | 'LAB_SYNC_EVENT'

export interface EventEnvelope<TPayload = Record<string, unknown>> {
  schemaVersion: 1
  eventId: string
  eventType: EventType
  sourceLabId: string
  sourceDeviceId?: string
  timestamp: string
  payload: TPayload
}
