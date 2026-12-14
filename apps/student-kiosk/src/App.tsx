import { useState } from 'react'
import { api } from './api'

type EnrollmentState = 'idle' | 'submitting' | 'submitted' | 'error'

export function App() {
  const [mode, setMode] = useState<'enroll' | 'status'>('enroll')
  const [labId, setLabId] = useState('')
  const [hostname, setHostname] = useState('')
  const [deviceId, setDeviceId] = useState<string>(() => crypto.randomUUID())
  const [enrollmentToken, setEnrollmentToken] = useState('')
  const [msg, setMsg] = useState('')
  const [enrollmentState, setEnrollmentState] = useState<EnrollmentState>('idle')

  async function submitEnrollment() {
    try {
      setEnrollmentState('submitting')
      setMsg('')
      const res = await api('/api/device-enrollment/request', {
        method: 'POST',
        body: JSON.stringify({
          schemaVersion: 1,
          requestId: crypto.randomUUID(),
          deviceId,
          requestedLabId: labId,
          hostname,
          platform: 'WINDOWS',
          osVersion: 'Windows',
          applicationVersion: '0.1.0',
          enrollmentToken,
          requestedAt: new Date().toISOString()
        })
      })
      setEnrollmentState('submitted')
      setMsg(res.message || 'Enrollment request submitted. Wait for Super Admin approval.')
    } catch (e: any) {
      setEnrollmentState('error')
      setMsg(e.message || 'Enrollment request failed.')
    }
  }

  return <main className="kiosk">
    <header className="top"><div>
      <p className="eyebrow">KALASALINGAM UNIVERSITY</p>
      <h1>KARE ULM Student Kiosk</h1>
      <p className="muted">Managed student PC app. Full-screen lockdown is enforced by Tauri release config and Windows/IT policy.</p>
    </div><div className="badge">STUDENT PC ONLY</div></header>

    <div className="card" style={{marginBottom:16}}>
      <button onClick={() => setMode('enroll')}>One-time Enrollment</button>{' '}
      <button onClick={() => setMode('status')}>Device Status</button>
    </div>

    {mode === 'enroll' ? <section className="card">
      <h2>Device Enrollment (one-time)</h2>
      <p className="muted">Install once, enter the lab details and admin-issued enrollment code, submit request, then wait for Super Admin approval.</p>
      <div style={{display:'grid',gap:10,maxWidth:520}}>
        <label>Lab ID<input value={labId} onChange={e=>setLabId(e.target.value)} placeholder="lab-01" /></label>
        <label>Computer Hostname<input value={hostname} onChange={e=>setHostname(e.target.value)} placeholder="PC-01" /></label>
        <label>Device ID<input value={deviceId} onChange={e=>setDeviceId(e.target.value)} /></label>
        <label>Enrollment Code (from Admin)<input value={enrollmentToken} onChange={e=>setEnrollmentToken(e.target.value)} /></label>
        <button onClick={submitEnrollment} disabled={enrollmentState==='submitting' || !labId || !hostname || !deviceId || !enrollmentToken} style={{padding:12,borderRadius:10,border:'none',background:'#123d8a',color:'#fff',fontWeight:700}}>
          {enrollmentState==='submitting' ? 'Submitting...' : 'Submit Join Request'}
        </button>
      </div>
      {msg && <p style={{marginTop:12}}>{msg}</p>}
    </section> : <section className="grid">
      <article className="card"><p className="label">This Computer</p><h2>{hostname || 'Not set'}</h2><p>{labId || 'Lab not set'}</p></article>
      <article className="card"><p className="label">Enrollment</p><h2>{enrollmentState === 'submitted' ? 'Request submitted' : 'Not enrolled / pending setup'}</h2><p>Student cannot select or change PC assignment.</p></article>
      <article className="card timer"><p className="label">Session</p><h2>No active session</h2><p>Session/assignment is controlled by faculty/admin through the local KARE ULM server.</p></article>
    </section>}

    <section className="card note"><h3>Security & Rules</h3><ul>
      <li>Student cannot select/change computer or bypass approval.</li>
      <li>Enrollment is one-time per device and requires Super Admin approval.</li>
      <li>Inspect/close prevention requires Tauri release config + Windows/IT kiosk policy (OS-level).</li>
      <li>All actions are validated by the local KARE ULM server.</li>
    </ul></section>
  </main>
}
