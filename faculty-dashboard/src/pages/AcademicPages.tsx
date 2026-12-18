import { CrudPage } from '../components/CrudPage'
import { StatusBadge } from '../components/StatusBadge'
import { api } from '../services/api'

const boolCol = (key: string, header: string) => ({ key, header, render: (r: Record<string, unknown>) => <StatusBadge value={r[key] as boolean | string | null | undefined} /> })

export function DepartmentsPage() {
  return <CrudPage config={{
    title: 'Departments',
    subtitle: 'Manage departments used by the KARE ULM academic structure.',
    resource: '/api/academic/departments',
    fields: [
      { name: 'code', label: 'Department Code', required: true, placeholder: 'e.g. CSE' },
      { name: 'name', label: 'Department Name', required: true },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'code', header: 'Code' },
      { key: 'name', header: 'Name' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function AcademicYearsPage() {
  return <CrudPage config={{
    title: 'Academic Years',
    subtitle: 'Manage academic years for scheduling, enrollment, and sessions.',
    resource: '/api/academic/academic-years',
    fields: [
      { name: 'name', label: 'Name', required: true, placeholder: 'e.g. 2025-2026' },
      { name: 'start_year', label: 'Start Year', type: 'number', required: true },
      { name: 'end_year', label: 'End Year', type: 'number', required: true },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'name', header: 'Name' },
      { key: 'start_year', header: 'Start Year' },
      { key: 'end_year', header: 'End Year' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function SemestersPage() {
  return <CrudPage config={{
    title: 'Semesters',
    subtitle: 'Manage semesters within academic years.',
    resource: '/api/academic/semesters',
    fields: [
      { name: 'academic_year_id', label: 'Academic Year ID', type: 'number', required: true },
      { name: 'semester_number', label: 'Semester Number', type: 'number', required: true },
      { name: 'name', label: 'Semester Name', required: true, placeholder: 'e.g. Semester 5' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'academic_year_id', header: 'Academic Year ID' },
      { key: 'semester_number', header: 'Number' },
      { key: 'name', header: 'Name' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function ClassSectionsPage() {
  return <CrudPage config={{
    title: 'Classes & Sections',
    subtitle: 'Manage class sections used for student grouping and lab sessions.',
    resource: '/api/academic/class-sections',
    fields: [
      { name: 'department_id', label: 'Department ID', type: 'number', required: true },
      { name: 'semester_id', label: 'Semester ID', type: 'number', required: true },
      { name: 'name', label: 'Section Name', required: true, placeholder: 'e.g. A' },
      { name: 'year_number', label: 'Year Number', type: 'number', required: true, placeholder: '1-4' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'name', header: 'Section' },
      { key: 'department_id', header: 'Dept ID' },
      { key: 'semester_id', header: 'Semester ID' },
      { key: 'year_number', header: 'Year' },
      boolCol('is_active', 'Status'),
    ],
    rowActions: (row, reload) =>
      row.is_active ? (
        <span className="rounded border border-emerald-200 bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-800">Active</span>
      ) : (
        <button
          className="rounded border border-slate-300 px-2 py-1 text-xs hover:bg-slate-50"
          onClick={() => {
            void api.post(`/api/academic/semesters/${String(row.id)}/activate`, {}).then(reload).catch(() => reload())
          }}
        >
          Activate
        </button>
      ),
  }} />
}

export function SubjectsPage() {
  return <CrudPage config={{
    title: 'Subjects',
    subtitle: 'Manage theory subjects linked to departments.',
    resource: '/api/academic/subjects',
    fields: [
      { name: 'code', label: 'Subject Code', required: true },
      { name: 'name', label: 'Subject Name', required: true },
      { name: 'department_id', label: 'Department ID', type: 'number' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'code', header: 'Code' },
      { key: 'name', header: 'Name' },
      { key: 'department_id', header: 'Dept ID' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function PracticalsPage() {
  return <CrudPage config={{
    title: 'Practicals',
    subtitle: 'Manage practical experiments under subjects.',
    resource: '/api/academic/practicals',
    fields: [
      { name: 'subject_id', label: 'Subject ID', type: 'number', required: true },
      { name: 'code', label: 'Practical Code', required: true },
      { name: 'title', label: 'Title', required: true },
      { name: 'description', label: 'Description' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'code', header: 'Code' },
      { key: 'title', header: 'Title' },
      { key: 'subject_id', header: 'Subject ID' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function FacultyAssignmentsPage() {
  return <CrudPage config={{
    title: 'Faculty Assignments',
    subtitle: 'Map faculty users to class sections, subjects, practicals, and academic years.',
    resource: '/api/academic/faculty-assignments',
    fields: [
      { name: 'user_id', label: 'Faculty User ID', type: 'number', required: true },
      { name: 'class_section_id', label: 'Class Section ID', type: 'number', required: true },
      { name: 'academic_year_id', label: 'Academic Year ID', type: 'number', required: true },
      { name: 'subject_id', label: 'Subject ID', type: 'number' },
      { name: 'practical_id', label: 'Practical ID', type: 'number' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'user_id', header: 'User ID' },
      { key: 'class_section_id', header: 'Section ID' },
      { key: 'subject_id', header: 'Subject ID' },
      { key: 'practical_id', header: 'Practical ID' },
      { key: 'academic_year_id', header: 'Academic Year ID' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}

export function TimetablePage() {
  return <CrudPage config={{
    title: 'Timetable',
    subtitle: 'Manage timetable entries for lab/class scheduling. Day 0 = Monday ... 6 = Sunday.',
    resource: '/api/academic/timetable',
    fields: [
      { name: 'class_section_id', label: 'Class Section ID', type: 'number', required: true },
      { name: 'subject_id', label: 'Subject ID', type: 'number', required: true },
      { name: 'practical_id', label: 'Practical ID', type: 'number' },
      { name: 'faculty_user_id', label: 'Faculty User ID', type: 'number' },
      { name: 'day_of_week', label: 'Day of Week (0-6)', type: 'number', required: true },
      { name: 'start_time', label: 'Start Time', type: 'time', required: true },
      { name: 'end_time', label: 'End Time', type: 'time', required: true },
      { name: 'lab_id', label: 'Lab ID' },
      { name: 'is_active', label: 'Active', type: 'checkbox' },
    ],
    columns: [
      { key: 'id', header: 'ID' },
      { key: 'day_of_week', header: 'Day' },
      { key: 'start_time', header: 'Start' },
      { key: 'end_time', header: 'End' },
      { key: 'subject_id', header: 'Subject' },
      { key: 'class_section_id', header: 'Section' },
      { key: 'faculty_user_id', header: 'Faculty' },
      { key: 'lab_id', header: 'Lab' },
      boolCol('is_active', 'Status'),
    ],
  }} />
}
