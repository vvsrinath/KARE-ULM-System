export type FieldOption = { label: string; value: string | number }
export type FieldDef = {
  name: string
  label: string
  type?: 'text' | 'number' | 'select' | 'datetime-local' | 'date' | 'time' | 'checkbox' | 'email' | 'password'
  required?: boolean
  placeholder?: string
  options?: FieldOption[]
}

export function FormFields({ fields, value, onChange }: { fields: FieldDef[]; value: Record<string, unknown>; onChange: (next: Record<string, unknown>) => void }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
      {fields.map((f) => {
        const v = value[f.name]
        if (f.type === 'checkbox') {
          return (
            <label key={f.name} className="flex items-center gap-2 text-sm text-slate-700 mt-6">
              <input
                type="checkbox"
                checked={Boolean(v)}
                onChange={(e) => onChange({ ...value, [f.name]: e.target.checked })}
              />
              {f.label}
            </label>
          )
        }
        return (
          <label key={f.name} className="block text-sm">
            <span className="text-slate-700">{f.label}{f.required ? ' *' : ''}</span>
            {f.type === 'select' ? (
              <select
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 bg-white"
                value={v === undefined || v === null ? '' : String(v)}
                onChange={(e) => {
                  const raw = e.target.value
                  const opt = f.options?.find((o) => String(o.value) === raw)
                  onChange({ ...value, [f.name]: raw === '' ? '' : (opt ? opt.value : raw) })
                }}
                required={f.required}
              >
                <option value="">Select...</option>
                {(f.options ?? []).map((o) => <option key={String(o.value)} value={String(o.value)}>{o.label}</option>)}
              </select>
            ) : (
              <input
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2"
                type={f.type ?? 'text'}
                value={v === undefined || v === null ? '' : String(v)}
                placeholder={f.placeholder}
                required={f.required}
                onChange={(e) => {
                  const raw = e.target.value
                  onChange({ ...value, [f.name]: f.type === 'number' ? (raw === '' ? '' : Number(raw)) : raw })
                }}
              />
            )}
          </label>
        )
      })}
    </div>
  )
}
