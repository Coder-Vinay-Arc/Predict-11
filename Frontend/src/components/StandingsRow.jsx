import { findTeam, logoUrl } from '../data/teams.js'

export default function StandingsRow({ row, qualified }) {
  const team = findTeam(row.team_name) || findTeam(row.team_short_name)
  const cell = 'px-3 py-3 text-center'

  return (
    <tr className={`border-t border-white/10 ${qualified ? 'bg-highlight/10' : ''}`}>
      <td className={`${cell} font-bold ${qualified ? 'text-highlight' : ''}`}>{row.position}</td>
      <td className="px-3 py-3 text-left">
        <div className="flex items-center gap-3 whitespace-nowrap">
          {team && (
            <img src={logoUrl(team)} alt={`${team.name} logo`} className="h-8 w-8 object-contain" />
          )}
          <span className="font-semibold">{row.team_name}</span>
        </div>
      </td>
      <td className={cell}>{row.played}</td>
      <td className={cell}>{row.won}</td>
      <td className={cell}>{row.lost}</td>
      <td className={cell}>{row.tied ?? 0}</td>
      <td className={cell}>{row.no_result ?? 0}</td>
      <td className={`${cell} font-bold text-highlight`}>{row.points}</td>
      <td className={cell}>{row.nrr}</td>
    </tr>
  )
}
