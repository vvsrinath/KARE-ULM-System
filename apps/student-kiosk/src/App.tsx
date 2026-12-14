import { useEffect, useState } from 'react'
import { api } from './api'

export function App() {
  const [mode, setMode] = useState<'enroll' | 'session'>('enroll')
  const [labId, setLabId] = useState('lab-01')
  const [hostname, setHostname] = useState('PC-01')
  const [deviceId, setDeviceId] = useState<string>(() => crypto.randomUUID())
  const [enrollmentToken, setEnrollmentToken] = useState('')
  const [msg, setMsg] = useState('')
  const [now, setNow] = useState(Date.now())
  const endsAt = new Date(Date.now() + 45 * 60 * 1000).toISOString()

  useEffect(() => { const t = window.setInterval(() => setNow(Date.now()), 1000); return () => window.clearInterval(t) }, [])
  const remainingMs = Math.max(0, new Date(endsAt).getTime() - now)
  const mm = String(Math.floor(remainingMs / 60000)).padStart(2, '0')
  const ss = String(Math.floor((remainingMs % 60000) / 1000)).padStart(2, '0')

  async function submitEnrollment() {
    try {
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
      setMsg(res.message || 'Request submitted. Wait for Super Admin approval.')
    } catch (e: any) { setMsg(e.message) }
  }

  return <main className="kiosk">
    <header className="top"><div>
      <p className="eyebrow">KALASALINGAM UNIVERSITY</p>
      <h1>KARE ULM Student Kiosk</h1>
      <p className="muted">Managed student PC app (force full screen in Tauri/Windows policy)</p>
    </div><div className="badge">STUDENT PC ONLY</div></header>

    <div className="card" style={{marginBottom:16}}>
      <button onClick={() => setMode('enroll')}>One-time Enrollment</button>{' '}
      <button onClick={() => setMode('session')}>Session View</button>
    </div>

    {mode === 'enroll' ? <section className="card">
      <h2>Device Enrollment (one-time)</h2>
      <p className="muted">Install once, select lab, submit request, wait for Super Admin approval.</p>
      <div style={{display:'grid',gap:10,maxWidth:520}}>
        <label>Lab ID<input value={labId} onChange={e=>setLabId(e.target.value)} /></label>
        <label>Computer Hostname<input value={hostname} onChange={e=>setHostname(e.target.value)} /></label>
        <label>Device ID<input value={deviceId} onChange={e=>setDeviceId(e.target.value)} /></label>
        <label>Enrollment Code (from Admin)<input value={enrollmentToken} onChange={e=>setEnrollmentToken(e.target.value)} /></label>
        <button onClick={submitEnrollment} style={{padding:12,borderRadius:10,border:'none',background:'#123d8a',color:'#fff',fontWeight:700}}>Submit Join Request</button>
      </div>
      {msg && <p style={{marginTop:12}}>{msg}</p>}
    </section> : <section className="grid">
      <article className="card"><p className="label">Assigned Computer</p><h2>{hostname}</h2><p>{labId}</p></article>
      <article className="card"><p className="label">Student</p><h2>Assigned by Faculty/Admin</h2><p>Student cannot change PC</p></article>
      <article className="card timer"><p className="label">Session Time Remaining</p><h2>{mm}:{ss}</h2><p>Auto-end controlled by backend/policy.</p></article>
    </section>}

    <section className="card note"><h3>Security</h3><ul>
      <li>Student cannot select/change computer.</li>
      <li>Inspect/close prevention requires Tauri release config + Windows/IT kiosk policy.</li>
      <li>All actions validated by local KARE ULM server.</li>
    </ul></section>
  </main>
}
