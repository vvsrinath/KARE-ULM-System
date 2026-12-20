import { useState } from 'react'
import { api } from '../services/api'
import { PageHeader } from '../components/PageHeader'
import { ErrorBanner } from '../components/ErrorBanner'
import { useAuth } from '../context/AuthContext'
import { formatDateTimeIST } from '../utils/datetime'

type SheetSummary = {
  faculty: {
    created: number
    updated: number
    unchanged: number
    deactivated: number
    errors: { row: number; username?: string | null; error: string }[]
    new_passwords: { username: string; password: string }[]
  } | null
  students: {
    created: number
    updated: number
    skipped: number
    deactivated: number
    errors: { row: number; register_no?: string | null; error: string }[]
  } | null
}

export function AdminPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [file, setFile] = useState<File | null>(null)
  const [deactivateMissing, setDeactivateMissing] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<SheetSummary | null>(null)
  const [resetBusy, setResetBusy] = useState(false)
  const [resetMessage, setResetMessage] = useState('')
  const [fromSemesterId, setFromSemesterId] = useState('')
  const [toSemesterId, setToSemesterId] = useState('')
  const [exportSemesterId, setExportSemesterId] = useState('')
  const [packageFile, setPackageFile] = useState<File | null>(null)
  const [newYearName, setNewYearName] = useState('')
  const [newStartYear, setNewStartYear] = useState('')
  const [newEndYear, setNewEndYear] = useState('')
  const [newSemesterNumber, setNewSemesterNumber] = useState('')
  const [semesterBusy, setSemesterBusy] = useState(false)
  const [semesterMessage, setSemesterMessage] = useState('')
  const [licenceFile, setLicenceFile] = useState<File | null>(null)
  const [timetableFile, setTimetableFile] = useState<File | null>(null)
  const [computerName, setComputerName] = useState('')
  const [computerMac, setComputerMac] = useState('')
  const [computerIp, setComputerIp] = useState('')
  const [computerBusy, setComputerBusy] = useState(false)
  const [computerMessage, setComputerMessage] = useState('')
  const [bulkComputerFile, setBulkComputerFile] = useState<File | null>(null)
  const [timetableBusy, setTimetableBusy] = useState(false)
  const [timetableMessage, setTimetableMessage] = useState('')
  const [licenceBusy, setLicenceBusy] = useState(false)
  const [licenceMessage, setLicenceMessage] = useState('')
  const [licenceStatus, setLicenceStatus] = useState<{ status: string; valid: boolean; expires_at: string | null; public_key_configured: boolean } | null>(null)
  const [tlsStatus, setTlsStatus] = useState<{ enabled: boolean; configured: boolean; fingerprint_display: string | null; not_valid_after: string | null } | null>(null)
  const [tlsBusy, setTlsBusy] = useState(false)

  const download = async (path: string, filename: string) => {
    setError('')
    try {
      await api.download(path, filename)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Download failed')
    }
  }

  const upload = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!file) return
    setBusy(true)
    setError('')
    setResult(null)
    try {
      const res = await api.upload<SheetSummary>(
        '/api/v1/admin/sheets/upload',
        file,
        'file',
        { deactivate_missing: String(deactivateMissing) },
      )
      setResult(res)
      setFile(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
    } finally {
      setBusy(false)
    }
  }

  const resetPwa = async () => {
    setError('')
    setResetMessage('Resetting this app on this device…')
    try {
      if ('serviceWorker' in navigator) {
        const registrations = await navigator.serviceWorker.getRegistrations()
        await Promise.all(registrations.map((r) => r.unregister()))
      }
      if ('caches' in window) {
        const keys = await caches.keys()
        await Promise.all(keys.map((k) => caches.delete(k)))
      }
    } catch {
      // Cache may already be gone; reload anyway for a fresh start.
    }
    window.location.reload()
  }

  const resetSoftware = async () => {
    if (!window.confirm('Reset the software? The current semester is archived to its local folder first, then the dashboard starts fresh. You will be signed out.')) return
    setResetBusy(true)
    setError('')
    setResetMessage('')
    try {
      const res = await api.post<{ archive_path: string }>('/api/v1/semester/archive-and-reset', {})
      setResetMessage(`Software reset complete. Previous semester saved in ${res.archive_path}. Signing you out…`)
      window.setTimeout(() => window.location.replace('/login'), 1500)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Software reset failed')
    } finally {
      setResetBusy(false)
    }
  }

  const restartServer = async () => {
    if (!window.confirm('Restart the faculty server now? The dashboard will reconnect automatically in a few seconds.')) return
    setResetBusy(true)
    setError('')
    setResetMessage('')
    try {
      const res = await api.post<{ message: string }>('/api/v1/admin/restart', {})
      setResetMessage(res.message)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Restart failed')
    } finally {
      setResetBusy(false)
    }
  }

  const rolloverSemester = async () => {
    const fromId = Number(fromSemesterId)
    const toId = Number(toSemesterId)
    if (!fromId || !toId) { setError('Enter both source and target semester numbers (IDs).'); return }
    if (!window.confirm('Copy classes, faculty assignments, student enrollments and timetable from the source semester to the target semester? The source semester is not changed.')) return
    setSemesterBusy(true); setError(''); setSemesterMessage('')
    try {
      const res = await api.post<{ sections_created: number; assignments_created: number; enrollments_created: number; timetable_created: number }>(
        '/api/academic/semesters/rollover',
        { from_semester_id: fromId, to_semester_id: toId },
      )
      setSemesterMessage(
        `Rollover done. Classes: ${res.sections_created}, Faculty assignments: ${res.assignments_created}, ` +
        `Student enrollments: ${res.enrollments_created}, Timetable entries: ${res.timetable_created}.`,
      )
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Semester rollover failed')
    } finally { setSemesterBusy(false) }
  }

  const loadLicenceStatus = async () => {
    try {
      setLicenceStatus(await api.get('/api/v1/licence'))
    } catch {
      setLicenceStatus(null)
    }
    try {
      setTlsStatus(await api.get('/api/v1/tls/status'))
    } catch {
      setTlsStatus(null)
    }
  }

  const uploadLicence = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!licenceFile) return
    setLicenceBusy(true); setError(''); setLicenceMessage('')
    try {
      const res = await api.upload<{ status: string; expires_at: string }>('/api/v1/licence/import', licenceFile, 'file')
      setLicenceMessage(`Licence imported (${res.status}). Valid until ${formatDateTimeIST(res.expires_at)}.`)
      setLicenceFile(null)
      await loadLicenceStatus()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Licence import failed')
    } finally { setLicenceBusy(false) }
  }

  const loadTlsStatus = async () => {
    try { setTlsStatus(await api.get('/api/v1/tls/status')) } catch { setTlsStatus(null) }
  }

  const enableTls = async () => {
    if (!window.confirm('Turn on HTTPS for this faculty server? After restarting the faculty server, open the dashboard at https://127.0.0.1:8000 and accept the certificate once. Student PCs can pin the downloaded certificate.')) return
    setTlsBusy(true); setError('')
    try {
      const res = await api.post<{ fingerprint_display: string | null }>('/api/v1/tls/enable', {})
      setLicenceMessage(`HTTPS certificate ready (SHA256 ${res.fingerprint_display ?? ''}). Restart the faculty server below, then reopen the dashboard over HTTPS.`)
      await loadTlsStatus()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not enable HTTPS')
    } finally { setTlsBusy(false) }
  }

  const disableTls = async () => {
    setTlsBusy(true); setError('')
    try {
      await api.post('/api/v1/tls/disable', {})
      setLicenceMessage('HTTPS turned off. Restart the faculty server to return to normal HTTP.')
      await loadTlsStatus()
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not disable HTTPS')
    } finally { setTlsBusy(false) }
  }

  const downloadCertificate = async () => {
    setError('')
    try { await api.download('/api/v1/tls/certificate', 'kare-ulm-server.crt') }
    catch (e) { setError(e instanceof Error ? e.message : 'Certificate download failed') }
  }

  const downloadPackage = async () => {
    const id = Number(exportSemesterId)
    if (!id) { setError('Enter a semester ID to export.'); return }
    setError('')
    try {
      await api.download(`/api/academic/semesters/${id}/package.xlsx`, `kare-ulm-semester-${id}.xlsx`)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Package download failed')
    }
  }

  const uploadPackage = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!packageFile) return
    setSemesterBusy(true); setError(''); setSemesterMessage('')
    try {
      const extra: Record<string, string> = {}
      if (newYearName.trim()) extra.new_academic_year_name = newYearName.trim()
      if (newStartYear.trim()) extra.new_start_year = newStartYear.trim()
      if (newEndYear.trim()) extra.new_end_year = newEndYear.trim()
      if (newSemesterNumber.trim()) extra.new_semester_number = newSemesterNumber.trim()
      const res = await api.upload<{ semester_id: number; errors: unknown[] }>('/api/academic/semesters/import-package', packageFile, 'file', extra)
      setSemesterMessage(`Semester package imported as semester ${res.semester_id}. Errors: ${res.errors.length}.`)
      setPackageFile(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Package upload failed')
    } finally { setSemesterBusy(false) }
  }

  const addComputerManually = async (e: React.FormEvent) => {
    e.preventDefault()
    setComputerBusy(true); setError(''); setComputerMessage('')
    try {
      const payload: Record<string, unknown> = { name: computerName.trim(), status: 'available' }
      if (computerMac.trim()) payload.mac_address = computerMac.trim()
      if (computerIp.trim()) payload.ip_address = computerIp.trim()
      const created = await api.post<{ name: string; mac_address?: string | null; ip_address?: string | null }>('/api/operations/computers', payload)
      setComputerMessage(`Computer added: ${created.name}${created.mac_address ? ` (${created.mac_address})` : ''}${created.ip_address ? ` · ${created.ip_address}` : ''}`)
      setComputerName(''); setComputerMac(''); setComputerIp('')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add computer')
    } finally { setComputerBusy(false) }
  }

  const uploadComputers = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!bulkComputerFile) return
    setComputerBusy(true); setError(''); setComputerMessage('')
    try {
      const res = await api.upload<{ created: number; updated: number; errors: unknown[] }>('/api/v1/admin/sheets/computers', bulkComputerFile, 'file')
      setComputerMessage(`Computers imported. Added: ${res.created} · Updated: ${res.updated} · Rows with problems: ${res.errors.length}.`)
      setBulkComputerFile(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Computer import failed')
    } finally { setComputerBusy(false) }
  }

  const uploadTimetable = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!timetableFile) return
    setTimetableBusy(true); setError(''); setTimetableMessage('')
    try {
      const res = await api.upload<{ created: number; updated: number; errors: unknown[] }>('/api/academic/timetable/import', timetableFile, 'file')
      setTimetableMessage(`Timetable imported. Added: ${res.created} · Updated: ${res.updated} · Rows with problems: ${res.errors.length}.`)
      setTimetableFile(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Timetable import failed')
    } finally { setTimetableBusy(false) }
  }

  if (!isAdmin) {
    return (
      <div className="space-y-4">
        <PageHeader title="Admin" subtitle="This page is for the administrator only." />
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          Only the administrator can do these things. Please sign in with the administrator account.
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <PageHeader
        title="Admin"
        subtitle="Send the sheet to faculty and students to fill, then upload it back here in one click. The latest sheet is followed."
      />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">1. Download the sheet</h3>
        <p className="text-sm text-slate-600 mb-3">
          Send this Excel file to faculty and students. Each person fills only their own row and sends it back to you.
        </p>
        <div className="flex flex-wrap gap-2">
          <button
            className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/template.xlsx', 'kare-ulm-faculty-students-sheet.xlsx')}
          >
            Download full sheet (faculty + students)
          </button>
          <button
            className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/faculty-template.xlsx', 'kare-ulm-faculty-sheet.xlsx')}
          >
            Faculty sheet only
          </button>
          <button
            className="px-4 py-2 rounded-lg border border-slate-300 bg-white text-sm"
            onClick={() => void download('/api/v1/admin/sheets/students-template.xlsx', 'kare-ulm-students-sheet.xlsx')}
          >
            Students sheet only
          </button>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">2. Upload the filled sheet (one click)</h3>
        <p className="text-sm text-slate-600 mb-3">
          New people are added, changed details are updated. The administrator account is never changed by a sheet.
          Delete the EXAMPLE row before uploading.
        </p>
        <form className="space-y-3" onSubmit={upload}>
          <label className="block text-sm">
            <span className="text-slate-700">Filled sheet (Excel .xlsx)</span>
            <input
              className="mt-1 block w-full text-sm"
              type="file"
              accept=".xlsx,.csv"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={deactivateMissing}
              onChange={(e) => setDeactivateMissing(e.target.checked)}
            />
            Deactivate faculty/students who are not in this latest sheet
          </label>
          <button
            disabled={!file || busy}
            className="px-4 py-2.5 rounded-lg bg-brand-900 text-white text-sm font-medium disabled:opacity-60"
          >
            {busy ? 'Uploading…' : 'Upload sheet'}
          </button>
        </form>

        {result && (
          <div className="mt-4 space-y-3">
            {result.faculty && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                <p className="font-medium text-slate-900">Faculty</p>
                <p>Added: {result.faculty.created} · Updated: {result.faculty.updated} · Unchanged: {result.faculty.unchanged} · Deactivated: {result.faculty.deactivated}</p>
                {result.faculty.errors.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 text-red-700">
                    {result.faculty.errors.map((e, i) => (
                      <li key={i}>Row {e.row}{e.username ? ` (${e.username})` : ''}: {e.error}</li>
                    ))}
                  </ul>
                )}
                {result.faculty.new_passwords.length > 0 && (
                  <div className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-3">
                    <p className="font-medium text-amber-900">Give these temporary passwords to the new faculty members once:</p>
                    <ul className="mt-1">
                      {result.faculty.new_passwords.map((n) => (
                        <li key={n.username}><span className="font-medium">{n.username}</span> — {n.password}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}
            {result.students && (
              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-700">
                <p className="font-medium text-slate-900">Students</p>
                <p>Added: {result.students.created} · Updated: {result.students.updated} · Deactivated: {result.students.deactivated}</p>
                {result.students.errors.length > 0 && (
                  <ul className="mt-2 list-disc pl-5 text-red-700">
                    {result.students.errors.map((e, i) => (
                      <li key={i}>Row {e.row}{e.register_no ? ` (${e.register_no})` : ''}: {e.error}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
            {!result.faculty && !result.students && (
              <p className="text-sm text-slate-600">Sheet uploaded.</p>
            )}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4">
        <h3 className="font-semibold text-slate-900 mb-2">4. Reset</h3>
        <p className="text-sm text-slate-600 mb-3">
          Administrator controls to refresh this app, reset the software (previous semester is archived first), or restart the faculty server.
        </p>
        {resetMessage && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{resetMessage}</div>
        )}
        <div className="flex flex-wrap gap-2">
          <button
            className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm text-slate-700"
            onClick={() => void resetPwa()}
          >
            Reset PWA on this device
          </button>
          <button
            disabled={resetBusy}
            className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900 disabled:opacity-60"
            onClick={() => void resetSoftware()}
          >
            {resetBusy ? 'Working…' : 'Reset software (archive first)'}
          </button>
          <button
            disabled={resetBusy}
            className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60"
            onClick={() => void restartServer()}
          >
            Restart faculty server
          </button>
        </div>
        <p className="mt-2 text-xs text-slate-500">
          “Reset PWA” clears the cached app on this device only and reloads it fresh. “Reset software” archives the semester to its local folder before starting fresh. Restart works on the installed faculty PC (the server restarts itself and this page reconnects).
        </p>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">Computers — add by IP/MAC, or in bulk</h3>
        <p className="mb-3 text-sm text-slate-600">
          Add one computer manually with its IP and/or MAC address, or download the computer sheet,
          open it in <strong>Google Sheets</strong> (drive.google.com → Upload, or File → Import),
          fill one computer per row, then download it as Excel (.xlsx) or CSV and upload it here.
          Existing computers are matched by MAC address, then by name — nothing is duplicated.
        </p>
        {computerMessage && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{computerMessage}</div>
        )}
        <form onSubmit={addComputerManually} className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <label className="text-sm"><span className="text-slate-700">Computer name *</span><input required className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={computerName} onChange={(e) => setComputerName(e.target.value)} placeholder="PC-01" /></label>
          <label className="text-sm"><span className="text-slate-700">MAC address</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={computerMac} onChange={(e) => setComputerMac(e.target.value)} placeholder="AA:BB:CC:DD:EE:FF" /></label>
          <label className="text-sm"><span className="text-slate-700">IP address</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={computerIp} onChange={(e) => setComputerIp(e.target.value)} placeholder="192.168.1.21" /></label>
          <div className="flex items-end"><button disabled={computerBusy} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">{computerBusy ? 'Adding…' : 'Add computer'}</button></div>
        </form>
        <div className="mt-4 flex flex-wrap gap-2">
          <button className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm" onClick={() => void download('/api/v1/admin/sheets/computers-template.xlsx', 'kare-ulm-computers-sheet.xlsx')}>Download computers sheet</button>
          <button className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm" onClick={() => void download('/api/v1/admin/sheets/template.xlsx', 'kare-ulm-faculty-students-sheet.xlsx')}>Full sheet incl. computers</button>
        </div>
        <form className="mt-4 flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={uploadComputers}>
          <label className="block flex-1 text-sm">
            <span className="text-slate-700">Filled computers sheet (.xlsx or .csv from Google Sheets)</span>
            <input className="mt-1 block w-full text-sm" type="file" accept=".xlsx,.csv" onChange={(e) => setBulkComputerFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={computerBusy || !bulkComputerFile} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">{computerBusy ? 'Uploading…' : 'Upload computers'}</button>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">3. Semesters</h3>
        <p className="text-sm text-slate-600 mb-3">
          Copy a semester forward (classes, faculty assignments, student enrollments and timetable), or
          download a semester package (.xlsx) and upload it to recreate the semester elsewhere. The source semester is never changed.
        </p>
        {semesterMessage && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{semesterMessage}</div>
        )}
        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          <label className="text-sm"><span className="text-slate-700">From semester ID</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={fromSemesterId} onChange={(e) => setFromSemesterId(e.target.value)} placeholder="e.g. 2" /></label>
          <label className="text-sm"><span className="text-slate-700">To semester ID</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={toSemesterId} onChange={(e) => setToSemesterId(e.target.value)} placeholder="e.g. 4" /></label>
          <div className="flex items-end"><button disabled={semesterBusy} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60" onClick={() => void rolloverSemester()}>{semesterBusy ? 'Working…' : 'Copy to next semester'}</button></div>
        </div>
        <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3">
          <label className="text-sm"><span className="text-slate-700">Export semester ID</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={exportSemesterId} onChange={(e) => setExportSemesterId(e.target.value)} placeholder="e.g. 2" /></label>
          <div className="flex items-end"><button className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm" onClick={() => void downloadPackage()}>Download semester package</button></div>
        </div>
        <form className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-3" onSubmit={uploadPackage}>
          <label className="text-sm md:col-span-3"><span className="text-slate-700">Import package file (.xlsx) — leave the new year fields blank to recreate the same semester, or fill them to create it as a new year/semester</span><input className="mt-1 block w-full text-sm" type="file" accept=".xlsx" onChange={(e) => setPackageFile(e.target.files?.[0] ?? null)} /></label>
          <label className="text-sm"><span className="text-slate-700">New academic year (optional)</span><input className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={newYearName} onChange={(e) => setNewYearName(e.target.value)} placeholder="e.g. 2027-2028" /></label>
          <label className="text-sm"><span className="text-slate-700">Start year</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={newStartYear} onChange={(e) => setNewStartYear(e.target.value)} /></label>
          <label className="text-sm"><span className="text-slate-700">End year</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={newEndYear} onChange={(e) => setNewEndYear(e.target.value)} /></label>
          <label className="text-sm"><span className="text-slate-700">New semester number</span><input type="number" className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2" value={newSemesterNumber} onChange={(e) => setNewSemesterNumber(e.target.value)} /></label>
          <div className="flex items-end"><button disabled={semesterBusy || !packageFile} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">{semesterBusy ? 'Uploading…' : 'Import package'}</button></div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-semibold text-slate-900">Vendor licence (.ulic)</h3>
          <button className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs" onClick={() => void loadLicenceStatus()}>Refresh licence status</button>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Import the signed licence file from the vendor to extend this installation without reinstalling.
          {licenceStatus
            ? ` Current licence: ${licenceStatus.status}${licenceStatus.expires_at ? `, ends ${formatDateTimeIST(licenceStatus.expires_at)}` : ''}${licenceStatus.public_key_configured ? '' : ' (vendor public key not configured on this server)'}`
            : ''}
        </p>
        {licenceMessage && (
          <div className="mt-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{licenceMessage}</div>
        )}
        <form className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={uploadLicence}>
          <label className="block flex-1 text-sm">
            <span className="text-slate-700">Licence file (.ulic)</span>
            <input className="mt-1 block w-full text-sm" type="file" accept=".ulic,.json" onChange={(e) => setLicenceFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={licenceBusy || !licenceFile} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">
            {licenceBusy ? 'Importing…' : 'Import licence'}
          </button>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-semibold text-slate-900">HTTPS on this faculty PC (optional)</h3>
          <button className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs" onClick={() => void loadTlsStatus()}>Refresh</button>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          {tlsStatus
            ? tlsStatus.enabled
              ? `HTTPS is ON${tlsStatus.fingerprint_display ? ` · certificate SHA256 ${tlsStatus.fingerprint_display}` : ''}${tlsStatus.not_valid_after ? ` · valid until ${formatDateTimeIST(tlsStatus.not_valid_after)}` : ''}. Restart the faculty server (below) after any change.`
              : 'HTTPS is off (normal lab HTTP). Turning it on creates a certificate on this PC; restart the faculty server afterwards and open https://127.0.0.1:8000.'
            : 'Load the HTTPS status to see details.'}
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          {!tlsStatus?.enabled ? (
            <button disabled={tlsBusy} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60" onClick={() => void enableTls()}>{tlsBusy ? 'Working…' : 'Turn on HTTPS'}</button>
          ) : (
            <button disabled={tlsBusy} className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm disabled:opacity-60" onClick={() => void disableTls()}>Turn off HTTPS</button>
          )}
          <button className="rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm" onClick={() => void downloadCertificate()}>Download certificate for student PCs</button>
        </div>
        <p className="mt-2 text-xs text-slate-500">
          Copy the downloaded certificate to student PCs and select it in the student client setup (“Certificate file”) when using HTTPS. On this PC, accept the certificate once in the browser after restarting.
        </p>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-2">Timetable import</h3>
        <p className="text-sm text-slate-600 mb-3">
          Upload a timetable CSV/XLSX (columns: day_of_week, start_time, end_time, department_code,
          year_number, semester_number, section, subject_code, and optional practical_code,
          faculty_username, lab_id). Departments, classes, subjects and faculty must already exist.
          Re-uploading the same file updates entries instead of duplicating them.
        </p>
        {timetableMessage && (
          <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{timetableMessage}</div>
        )}
        <form className="flex flex-col gap-2 sm:flex-row sm:items-end" onSubmit={uploadTimetable}>
          <label className="block flex-1 text-sm">
            <span className="text-slate-700">Timetable file (CSV/XLSX)</span>
            <input className="mt-1 block w-full text-sm" type="file" accept=".csv,.xlsx" onChange={(e) => setTimetableFile(e.target.files?.[0] ?? null)} />
          </label>
          <button disabled={timetableBusy || !timetableFile} className="rounded-lg bg-brand-900 px-4 py-2 text-sm text-white disabled:opacity-60">
            {timetableBusy ? 'Importing…' : 'Import timetable'}
          </button>
        </form>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <a href="/faculty-users" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Faculty &amp; people</h3>
          <p className="mt-1 text-sm text-slate-600">Add one person manually, or activate/deactivate people.</p>
        </a>
        <a href="/settings" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Semester &amp; backups</h3>
          <p className="mt-1 text-sm text-slate-600">Semester countdown, archive, and backups.</p>
        </a>
        <a href="/help" className="bg-white border border-slate-200 rounded-xl p-4 block">
          <h3 className="font-semibold text-slate-900">Help</h3>
          <p className="mt-1 text-sm text-slate-600">Updates, maintenance, renewal, and support contact.</p>
        </a>
      </div>
    </div>
  )
}
