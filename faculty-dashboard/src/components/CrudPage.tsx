import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, listItems } from '../services/api'
import { PageHeader } from './PageHeader'
import { ErrorBanner } from './ErrorBanner'
import { DataTable } from './DataTable'
import type { Column } from './DataTable'
import { FormFields } from './FormFields'
import type { FieldDef } from './FormFields'
import { ConfirmButton } from './ConfirmButton'

type CrudConfig = {
  title: string
  subtitle: string
  resource: string
  fields: FieldDef[]
  columns: Column<Record<string, unknown>>[]
  idKey?: string
  rowActions?: (row: Record<string, unknown>, reload: () => void) => React.ReactNode
}

function initialForm(fields: FieldDef[]): Record<string, unknown> {
  const out: Record<string, unknown> = {}
  for (const field of fields) {
    out[field.name] = field.type === 'checkbox' ? true : ''
  }
  return out
}

export function CrudPage({ config }: { config: CrudConfig }) {
  const idKey = config.idKey ?? 'id'
  const [rows, setRows] = useState<Record<string, unknown>[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState<Record<string, unknown>>(() => initialForm(config.fields))
  const [editingId, setEditingId] = useState<string | number | null>(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const data = await api.get<unknown>(config.resource)
      setRows(listItems<Record<string, unknown>>(data))
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load records')
      setRows([])
    } finally {
      setLoading(false)
    }
  }, [config.resource])

  useEffect(() => { void load() }, [load])

  const cleanPayload = (raw: Record<string, unknown>) => {
    const out: Record<string, unknown> = {}
    for (const f of config.fields) {
      const v = raw[f.name]
      if (v === '' || v === undefined) {
        if (f.type !== 'checkbox') continue
      }
      out[f.name] = v
    }
    return out
  }

  const resetForm = () => {
    setForm(initialForm(config.fields))
    setEditingId(null)
  }

  const submit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError('')
    try {
      const payload = cleanPayload(form)
      if (editingId === null) {
        await api.post(config.resource, payload)
      } else {
        await api.patch(`${config.resource}/${editingId}`, payload)
      }
      resetForm()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  const startEdit = (row: Record<string, unknown>) => {
    setEditingId(row[idKey] as string | number)
    const next: Record<string, unknown> = {}
    for (const f of config.fields) {
      const value = row[f.name]
      next[f.name] = value === undefined || value === null ? (f.type === 'checkbox' ? false : '') : value
    }
    setForm(next)
  }

  const remove = async (row: Record<string, unknown>) => {
    const id = row[idKey]
    setError('')
    try {
      await api.del(`${config.resource}/${id}`)
      if (editingId === id) resetForm()
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed')
    }
  }

  const columns = useMemo<Column<Record<string, unknown>>[]>(() => [
    ...config.columns,
    {
      key: '__actions',
      header: 'Actions',
      render: (row) => (
        <div className="flex gap-2">
          {config.rowActions?.(row, () => void load())}
          <button className="px-2 py-1 rounded border border-slate-300 text-xs hover:bg-slate-50" onClick={() => startEdit(row)}>Edit</button>
          <ConfirmButton
            message="Deactivate this record? Historical data is retained."
            className="px-2 py-1 rounded border border-red-200 text-xs text-red-700 hover:bg-red-50"
            onConfirm={() => void remove(row)}
          >Delete</ConfirmButton>
        </div>
      ),
    },
  ], [config.columns, config.rowActions, editingId])

  return (
    <div className="space-y-4">
      <PageHeader title={config.title} subtitle={config.subtitle} actions={<button className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-sm" onClick={() => void load()}>Refresh</button>} />
      <ErrorBanner message={error} />

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <div className="flex items-center justify-between gap-3 mb-3">
          <h3 className="font-semibold text-slate-900">{editingId === null ? 'Create' : `Edit #${String(editingId)}`}</h3>
          {editingId !== null && (
            <button type="button" className="px-3 py-1.5 rounded border border-slate-300 text-xs" onClick={resetForm}>New record</button>
          )}
        </div>
        <form onSubmit={submit} className="space-y-3">
          <FormFields fields={config.fields} value={form} onChange={setForm} />
          <div className="flex gap-2">
            <button disabled={saving} className="px-4 py-2 rounded-lg bg-brand-900 text-white text-sm disabled:opacity-60">{saving ? 'Saving...' : (editingId === null ? 'Create' : 'Save changes')}</button>
            {editingId !== null && (
              <button type="button" className="px-4 py-2 rounded-lg border border-slate-300 text-sm" onClick={resetForm}>Cancel</button>
            )}
          </div>
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-4">
        <h3 className="font-semibold text-slate-900 mb-3">Records</h3>
        {loading ? <p className="text-sm text-slate-500">Loading...</p> : <DataTable columns={columns} rows={rows} rowKey={(r, i) => String(r[idKey] ?? i)} />}
      </div>
    </div>
  )
}
