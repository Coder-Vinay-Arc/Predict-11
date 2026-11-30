const fixed = (value) => Number(value).toFixed(2)

function columns(stats) {
  return [
    ['Balls', stats['Balls Faced']],
    ['Dots', stats['Dot Balls']],
    ['Runs', stats['Total Runs']],
    ['1s', stats['1s']],
    ['2s', stats['2s']],
    ['3s', stats['3s']],
    ['4s', stats['4s']],
    ['6s', stats['6s']],
    ['Out', stats.Dismissals],
    ['SR', fixed(stats['Strike Rate'])],
    ['Avg', fixed(stats.Average)],
    ['B%', `${fixed(stats['Boundary %'])}%`],
  ]
}

export default function H2HStats({ stats }) {
  return (
    <div className="card w-full">
      <h3 className="mb-4 text-center text-lg font-bold">Head-to-Head IPL Stats</h3>
      <dl className="grid grid-cols-3 gap-2 sm:grid-cols-4 lg:grid-cols-6">
        {columns(stats).map(([label, value]) => (
          <div key={label} className="rounded-lg bg-primary/70 px-2 py-3 text-center">
            <dt className="text-xs font-semibold uppercase text-muted">{label}</dt>
            <dd className="mt-1 text-lg font-bold">{value}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
