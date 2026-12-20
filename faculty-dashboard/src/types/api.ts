export type Role = 'admin' | 'faculty' | 'student' | string

export type User = {
  id: number
  user_id: string
  username: string
  full_name: string
  role: Role
  is_active: boolean
}

export type AuthResponse = {
  access_token: string
  token_type: string
  user: User
  role: Role
}

export type ListResponse<T> = { items: T[] }

export type Health = {
  status: string
  service: string
  software_name?: string
  short_name?: string
  institution?: string
  former_institution?: string
  system_name?: string
  environment: string
  lab_id: string
  installation_id?: string | null
  semester_locked?: boolean
  semester_expires_at?: string | null
  semester_days_remaining?: number | null
  semester_progress_percent?: number | null
  build_id?: string
  database: { connected: boolean; engine: string }
}

export type SemesterStatus = {
  cycle_id: string
  build_id: string
  product_version: string
  status: string
  locked: boolean
  started_at: string
  expires_at: string
  seconds_remaining: number
  days_remaining: number
  progress_percent: number
  archive_path?: string | null
  archived_at?: string | null
  licence_status?: string
  licence_valid?: boolean
  licence_id?: string | null
  licence_expires_at?: string | null
  licence_grace_days?: number
  clock_rollback_detected?: boolean
}

export type SemesterArchiveInfo = {
  folder: string
  path: string
  cycle_id: string | null
  archived_at: string | null
  files: string[]
  counts: Record<string, number>
}

export type Department = { id: number; code: string; name: string; is_active: boolean }
export type AcademicYear = { id: number; name: string; start_year: number; end_year: number; is_active: boolean }
export type Semester = { id: number; academic_year_id: number; name: string; semester_number: number; is_active: boolean }
export type ClassSection = { id: number; department_id: number; semester_id: number; name: string; year_number: number; is_active: boolean }
export type Subject = { id: number; code: string; name: string; department_id: number | null; is_active: boolean }
export type Practical = { id: number; subject_id: number; code: string; title: string; description: string | null; is_active: boolean }
export type FacultyAssignment = { id: number; user_id: number; class_section_id: number; subject_id: number | null; practical_id: number | null; academic_year_id: number; is_active: boolean }
export type TimetableEntry = { id: number; class_section_id: number; subject_id: number; practical_id: number | null; faculty_user_id: number | null; day_of_week: number; start_time: string; end_time: string; lab_id: string | null; is_active: boolean }

export type Student = { id: number; register_no: string; full_name: string; email: string | null; department_id: number; is_active: boolean }

export type Device = {
  id: number
  device_id: string
  device_name: string
  os_info: string | null
  app_version: string | null
  lab_id: string
  status: string
  enrolled_at: string
  last_seen_at: string | null
}

export type Computer = {
  id: number
  lab_id: string
  name: string
  hostname: string | null
  ip_address: string | null
  mac_address?: string | null
  status: string
  specs: string | null
  is_active: boolean
}

export type Session = {
  id: number
  lab_id: string
  practical_id: number | null
  faculty_id: number | null
  title: string
  status: string
  exam_mode: boolean
  starts_at: string | null
  ends_at: string | null
  notes: string | null
}

export type SessionStudent = { id: number; session_id: number; student_id: number; status: string }

export type Allocation = {
  id: number
  session_id: number
  student_id: number
  computer_id: number
  status: string
  allocated_at: string
  released_at: string | null
}

export type AttendanceRecord = {
  id: number
  session_id: number
  student_id: number
  computer_id: number | null
  device_id: string | null
  status: string
  source: string
  marked_at: string
  notes: string | null
}

export type Exam = {
  id: number
  lab_id: string
  title: string
  course_code: string | null
  status: string
  starts_at: string | null
  ends_at: string | null
  notes: string | null
}

export type ExamRoster = { id: number; exam_session_id: number; student_id: number; seat_label: string | null }

export type ExamAllocation = {
  id: number
  exam_session_id: number
  student_id: number
  computer_id: number
  status: string
  allocated_at: string
  released_at: string | null
}

export type ExamAttendance = {
  id: number
  exam_session_id: number
  student_id: number
  computer_id: number | null
  device_id: string | null
  status: string
  source: string
  marked_at: string
  notes: string | null
}

export type MaintenanceRecord = {
  id: number
  computer_id: number
  reported_by: string | null
  issue: string
  status: string
  reported_at: string
  resolved_at: string | null
  resolution_notes: string | null
}

export type MonitoringOverview = {
  lab_id?: string
  total_devices: number
  online_devices: number
  active_sessions: number
  active_allocations: number
  active_exam_sessions: number
  computers_total: number
  computers_in_maintenance: number
  generated_at: string
  total_computers: number
  online: number
  offline: number
  pending_devices: number
}

export type BackupRecord = {
  id: number
  filename: string
  path: string
  size_bytes: number
  created_by: string | null
  status: string
  notes: string | null
  created_at: string
}

export type AuditLog = {
  id: number
  actor_id: string | null
  action: string
  entity_type: string
  entity_id: string | null
  details: string | null
  created_at: string
}

export type ClientConfig = Record<string, unknown>
