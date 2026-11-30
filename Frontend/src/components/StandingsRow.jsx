import { findTeam, logoUrl } from '../data/teams.js'

export default function StandingsRow({ row, qualified }) {
  const team = findTeam(row.team_name) || findTeam(row.team_short_name)
  const cell = 'px-2 py-3 text-center sm:px-3'
  const hideOnPhone = `${cell} hidden sm:table-cell`

  return (
    <tr className={`border-t border-white/10 ${qualified ? 'bg-highlight/10' : ''}`}>
      <td className={`${cell} font-bold ${qualified ? 'text-highlight' : ''}`}>{row.position}</td>
      <td className="px-2 py-3 text-left sm:px-3">
        <div className="flex items-center gap-2 whitespace-nowrap sm:gap-3">
          {team && (
            <img src={logoUrl(team)} alt={`${team.name} logo`} className="h-8 w-8 object-contain" />
          )}
          <span className="hidden font-semibold sm:inline">{row.team_name}</span>
          <span className="font-semibold sm:hidden">{team ? team.code : row.team_name}</span>
        </div>
      </td>
      <td className={cell}>{row.played}</td>
      <td className={cell}>{row.won}</td>
      <td className={cell}>{row.lost}</td>
      <td className={hideOnPhone}>{row.tied ?? 0}</td>
      <td className={hideOnPhone}>{row.no_result ?? 0}</td>
      <td className={`${cell} font-bold text-highlight`}>{row.points}</td>
      <td className={cell}>{row.nrr}</td>
    </tr>
  )
}
