from app.models.device import StudentDevice
from app.models.foundation import (
    ApplicationSetting,
    AuthSession,
    InstallationRecord,
    LicenceRecord,
    LoginAttempt,
)
from app.models.lab import Lab
from app.models.semester import SemesterCycle
from app.models.user import Role, User
from app.models.system import SystemSetting, AuditLog
from app.models.academic import (
    Department,
    AcademicYear,
    Semester,
    ClassSection,
    Subject,
    Practical,
    FacultyAssignment,
    TimetableEntry,
    Student,
    StudentEnrollment,
)
from app.models.operations import (
    Computer,
    PracticalSession,
    SessionStudent,
    Allocation,
    AttendanceEvent,
    ExamSession,
    ExamRoster,
    ExamAllocation,
    ExamAttendance,
    ComputerMaintenance,
    BackupRecord,
)

__all__ = [
    "Lab",
    "SemesterCycle",
    "ApplicationSetting",
    "AuthSession",
    "InstallationRecord",
    "LicenceRecord",
    "LoginAttempt",
    "Role",
    "User",
    "SystemSetting",
    "AuditLog",
    "StudentDevice",
    "Department",
    "AcademicYear",
    "Semester",
    "ClassSection",
    "Subject",
    "Practical",
    "FacultyAssignment",
    "TimetableEntry",
    "Student",
    "StudentEnrollment",
    "Computer",
    "PracticalSession",
    "SessionStudent",
    "Allocation",
    "AttendanceEvent",
    "ExamSession",
    "ExamRoster",
    "ExamAllocation",
    "ExamAttendance",
    "ComputerMaintenance",
    "BackupRecord",
]
