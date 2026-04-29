interface UnitSelectorProps {
  label: string
  value: string
  units: { label: string; value: string }[]
  onChange: (value: string) => void
  id: string
}

export default function UnitSelector({ label, value, units, onChange, id }: UnitSelectorProps) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={id} className="text-xs text-gray-400">{label}</label>
      <select
        id={id}
        value={value}
        onChange={e => onChange(e.target.value)}
        className="input-field text-sm py-1.5"
      >
        {units.map(u => (
          <option key={u.value} value={u.value}>{u.label}</option>
        ))}
      </select>
    </div>
  )
}
