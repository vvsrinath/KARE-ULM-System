import type { ReactNode } from 'react'
import { PageHeader } from '../components/PageHeader'
import { BRAND } from '../branding'

function HelpCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-slate-200 bg-white p-6">
      <h3 className="text-lg font-semibold text-slate-900">{title}</h3>
      <div className="mt-3 space-y-3 text-sm text-slate-600">{children}</div>
    </section>
  )
}

export function HelpPage() {
  return (
    <div className="space-y-6">
      <PageHeader
        title="Help & Support"
        subtitle="Updates, maintenance, licence renewal and contact information for KARE ULM."
      />

      <div className="grid grid-cols-1 xl:grid-cols-2 gap-4">
        <HelpCard title="Update & Maintenance">
          <p>
            Before installing any KARE ULM update, create a verified local backup and confirm the backup
            can be read. Apply only signed updates supplied for this laboratory installation.
          </p>
          <ul className="list-disc pl-5 space-y-2">
            <li>Use the faculty computer as the local server; do not copy the SQLite database to student PCs.</li>
            <li>Database migrations run during an update and must not delete historical attendance or audit data.</li>
            <li>If an update is interrupted, restore the pre-update backup using the documented stopped-server procedure.</li>
            <li>Record computer issues in Maintenance and resolve them after the physical work is complete.</li>
          </ul>
          <p className="text-xs text-slate-500">
            A new semester uses the new semester software build. The finished semester’s data is archived
            to its local folder first, so nothing is lost when the dashboard resets.
          </p>
        </HelpCard>

        <HelpCard title="Renew Software">
          <p>
            Each semester’s KARE ULM software build runs for six calendar months. When the semester ends,
            the old build stops student work and that semester is finished — a <strong>new semester
            software build</strong> is supplied for the next semester.
          </p>
          <ol className="list-decimal pl-5 space-y-2">
            <li>Student PCs stop working automatically at semester expiry; the dashboard shows the locked semester screen.</li>
            <li>The finished semester is automatically archived to a local folder on the faculty PC (verified database backup, CSV/XLSX exports and manifest with checksums), so the old information is stored properly and never deleted.</li>
            <li>Install the new semester KARE ULM software, or an administrator clicks <em>Archive &amp; start new semester</em> in Settings &amp; Backups.</li>
            <li>The dashboard resets to a fresh semester and a new 6-month countdown begins.</li>
          </ol>
          <p className="text-xs text-slate-500">
            No internet, npm or pip commands are needed on the lab computers. The faculty PC starts
            KARE ULM automatically when switched on, and the dashboard opens as the installed local
            PWA application.
          </p>
        </HelpCard>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h3 className="text-lg font-semibold text-slate-900">Support Contact</h3>
        <div className="mt-3 space-y-1 text-sm text-slate-600">
          <p className="font-medium text-slate-900">{BRAND.owner}</p>
          <p>KARE ULM product support, updates, maintenance and licence renewal.</p>
          <p className="mt-1 space-x-3">
            <a className="text-brand-800 underline" href={`mailto:${BRAND.email}`}>{BRAND.email}</a>
            <a className="text-brand-800 underline" href={`mailto:${BRAND.kluEmail}`}>{BRAND.kluEmail}</a>
            <a className="text-brand-800 underline" href={BRAND.linkedin} target="_blank" rel="noreferrer">LinkedIn</a>
            <a className="text-brand-800 underline" href={BRAND.portfolio} target="_blank" rel="noreferrer">Portfolio</a>
          </p>
          <p className="text-xs text-slate-500">
            Developed and created by {BRAND.developer}. For day-to-day lab help, ask your lab faculty first.
          </p>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-slate-50 p-5 text-sm text-slate-600">
        <p className="font-medium text-slate-900">Installation</p>
        <p className="mt-1">
          Laboratory: {BRAND.institution} · System: {BRAND.system} · Version {BRAND.version}
        </p>
      </section>
    </div>
  )
}
