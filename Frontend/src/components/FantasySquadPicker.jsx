const SIZE = 11

export default function FantasySquadPicker({ title, players, selected, onChange }) {
  const full = selected.length >= SIZE

  const toggle = (key) => {
    onChange(selected.includes(key) ? selected.filter((k) => k !== key) : [...selected, key])
  }

  return (
    <fieldset className="min-w-0 rounded-xl bg-white/5 p-3">
      <legend className="px-1 font-semibold">{title}</legend>
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-sm">
        <span className={selected.length === SIZE ? 'text-highlight' : 'text-muted'}>
          {selected.length}/{SIZE} selected
        </span>
        <span className="flex gap-3">
          <button
            type="button"
            className="text-highlight hover:underline"
            onClick={() => onChange(players.slice(0, SIZE).map((p) => `${p.name}(${p.role})`))}
          >
            Pick first 11
          </button>
          <button type="button" className="text-muted hover:underline" onClick={() => onChange([])}>
            Clear
          </button>
        </span>
      </div>
      <div className="max-h-64 overflow-y-auto pr-1">
        {players.map((p) => {
          const key = `${p.name}(${p.role})`
          const checked = selected.includes(key)
          return (
            <label
              key={key}
              className={`flex items-center gap-2 rounded px-1 py-1 text-sm ${
                !checked && full ? 'opacity-40' : 'cursor-pointer hover:bg-white/5'
              }`}
            >
              <input
                type="checkbox"
                checked={checked}
                disabled={!checked && full}
                onChange={() => toggle(key)}
                className="accent-yellow-400"
              />
              <span className="min-w-0 flex-1 truncate">{p.name}</span>
              <span className="text-xs text-muted">{p.role}</span>
            </label>
          )
        })}
      </div>
    </fieldset>
  )
}
