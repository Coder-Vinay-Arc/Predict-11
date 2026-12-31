import { getStatic } from '../api.js'
import useAsync from '../hooks/useAsync.js'
import Loading from '../components/Loading.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import StandingsRow from '../components/StandingsRow.jsx'

const HEADINGS = ['#', 'Team', 'P', 'W', 'L', 'T', 'NR', 'Pts', 'NRR']

// The file nests the teams as table[].table[].group[]
function extractRows(data) {
  const rows = []
  for (const outer of (data && data.table) || []) {
    for (const stage of outer.table || []) {
      rows.push(...(stage.group || []))
    }
  }
  return rows.sort((a, b) => Number(a.position) - Number(b.position))
}

export default function PointsTable() {
  const { data, error, loading } = useAsync(() => getStatic('points_table.json'))

  if (loading) return <Loading text="Loading points table..." />
  if (error) return <ErrorMessage error={error} />

  const rows = extractRows(data)

  return (
    <section className="space-y-6">
      <h1 className="text-center text-3xl font-bold text-highlight">Points Table</h1>
      {data.season && <p className="text-center text-sm text-muted">IPL {data.season}, final league standings</p>}

      {rows.length === 0 ? (
        <div className="card text-center text-muted">No points table available.</div>
      ) : (
        <>
          <div className="card overflow-x-auto p-0">
            <table className="w-full sm:min-w-[640px] border-collapse">
              <thead>
                <tr className="bg-secondary text-sm text-muted">
                  {HEADINGS.map((h) => (
                    <th
                      key={h}
                      scope="col"
                      className={`px-2 py-3 sm:px-3 ${h === 'Team' ? 'text-left' : 'text-center'} ${
                        h === 'T' || h === 'NR' ? 'hidden sm:table-cell' : ''
                      }`}
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, i) => (
                  <StandingsRow key={row.team_name} row={row} qualified={i < 4} />
                ))}
              </tbody>
            </table>
          </div>
          <p className="text-center text-sm text-muted">Highlighted teams are in the top four.</p>
        </>
      )}
    </section>
  )
}
