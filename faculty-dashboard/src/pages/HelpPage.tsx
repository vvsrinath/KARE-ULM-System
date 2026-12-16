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
            Application updates are separate from subscription renewal. Renewal does not require reinstalling
            the software.
          </p>
        </HelpCard>

        <HelpCard title="Renew Software">
          <p>
            Each laboratory installation has its own six-calendar-month subscription. When the subscription
            expires, student access is locked while administrator and faculty recovery, backups, exports and
            renewal access remain available.
          </p>
          <ol className="list-decimal pl-5 space-y-2">
            <li>Contact support to request renewal for this laboratory.</li>
            <li>Receive the signed renewal licence file through the approved offline method.</li>
            <li>An administrator imports the renewal file from the subscription settings area.</li>
            <li>Verify the new expiry date and the computer limit before distributing the renewed status to student PCs.</li>
          </ol>
          <p className="text-xs text-slate-500">
            No internet connection is required on the laboratory computers for renewal.
          </p>
        </HelpCard>
      </div>

      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h3 className="text-lg font-semibold text-slate-900">Support Contact</h3>
        <div className="mt-3 space-y-1 text-sm text-slate-600">
          <p className="font-medium text-slate-900">{BRAND.owner}</p>
          <p>KARE ULM product support, updates, maintenance and licence renewal.</p>
          <p className="text-xs text-slate-500">
            Use the support email or phone number supplied with your laboratory installation. No contact
            details are embedded in the software.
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
