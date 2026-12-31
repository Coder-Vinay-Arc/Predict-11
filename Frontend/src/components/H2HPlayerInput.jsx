import { useId, useState } from 'react'

// Names in the data are often initials ("V Kohli"), so a full first name has to work too
function search(players, query) {
  if (!query) return []
  const direct = players.filter((p) => p.name.toLowerCase().includes(query) || p.fullName.toLowerCase().includes(query))
  const words = query.split(/\s+/)
  if (words.length < 2) return direct

  const surname = words[words.length - 1]
  const sameSurname = players.filter(
    (p) => !direct.includes(p) && p.fullName.toLowerCase().split(' ').pop().startsWith(surname),
  )
  const sameInitial = sameSurname.filter((p) => p.fullName[0].toLowerCase() === words[0][0])
  // "Lasith Malinga" is stored as "SL Malinga", so fall back to the surname alone
  return [...direct, ...(sameInitial.length || direct.length ? sameInitial : sameSurname)]
}

// Text input with a suggestion list. `value` is the typed text, `onPick` gets a player object.
export default function H2HPlayerInput({ label, placeholder, players, value, onChange, onPick }) {
  const id = useId()
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)

  const query = value.trim().toLowerCase()
  const matches = search(players, query).slice(0, 8)
  const showList = open && matches.length > 0

  function pick(player) {
    onPick(player)
    setOpen(false)
  }

  function handleKeyDown(e) {
    if (!showList) return
    if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActive((active + 1) % matches.length)
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive((active - 1 + matches.length) % matches.length)
    } else if (e.key === 'Enter') {
      e.preventDefault()
      pick(matches[active] || matches[0])
    } else if (e.key === 'Escape') {
      setOpen(false)
    }
  }

  return (
    <div className="relative">
      <label htmlFor={id} className="mb-1 block text-sm font-semibold text-muted">
        {label}
      </label>
      <input
        id={id}
        type="text"
        className="field w-full"
        placeholder={placeholder}
        autoComplete="off"
        role="combobox"
        aria-expanded={showList}
        aria-controls={`${id}-list`}
        value={value}
        onChange={(e) => {
          onChange(e.target.value)
          setActive(0)
          setOpen(true)
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={handleKeyDown}
      />
      {showList && (
        <ul
          id={`${id}-list`}
          role="listbox"
          className="absolute left-0 right-0 z-20 mt-1 max-h-64 overflow-auto rounded-lg border border-white/20 bg-primary shadow-xl"
        >
          {matches.map((p, i) => (
            <li
              key={p.fullName}
              role="option"
              aria-selected={i === active}
              // mousedown fires before the input loses focus, so the click is not lost
              onMouseDown={(e) => {
                e.preventDefault()
                pick(p)
              }}
              onMouseEnter={() => setActive(i)}
              className={`flex cursor-pointer items-center justify-between gap-3 px-3 py-2 text-sm ${
                i === active ? 'bg-white/10' : ''
              }`}
            >
              <span className="truncate">
                {p.name} {p.name !== p.fullName && <span className="text-muted">({p.fullName})</span>}
              </span>
              <span className="shrink-0 text-xs text-muted">
                {p.team.code} · {p.lastSeason}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
