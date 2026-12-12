import type { ReactNode } from 'react'
import { TableWrap } from '../common'

interface TableData {
  columns: string[]
  rows: (string | number)[][]
}

interface FigureProps {
  title: string
  description: string
  table: TableData
  children: ReactNode
}

/** Every chart: <figure> + caption + "View data table" alternative (NFR-002). */
function ChartFigure({ title, description, table, children }: FigureProps) {
  return (
    <figure className="chart">
      <figcaption>
        <strong>{title}</strong>
        <span className="chart-desc">{description}</span>
      </figcaption>
      {children}
      <details className="chart-table">
        <summary>View data table</summary>
        <TableWrap label={`${title} — data table`}>
          <table>
            <caption className="sr-only">{title}</caption>
            <thead>
              <tr>
                {table.columns.map((c) => (
                  <th scope="col" key={c}>
                    {c}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {table.rows.map((r, i) => (
                <tr key={i}>
                  {r.map((cell, j) => (
                    <td key={j}>{cell}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </TableWrap>
      </details>
    </figure>
  )
}

interface BarItem {
  label: string
  value: number
  className?: string
  marker?: string
}

/** Horizontal bars; negative values extend left of a zero line (e.g. permutation importance). */
export function BarChart({
  title,
  description,
  items,
  format = (v) => String(v),
  max,
}: {
  title: string
  description: string
  items: BarItem[]
  format?: (v: number) => string
  max?: number
}) {
  const hi = max ?? Math.max(1e-9, ...items.map((i) => i.value))
  const lo = Math.min(0, ...items.map((i) => i.value))
  const rowH = 30
  // Room for the longest label (≈6.6 user units per character at 12px) so none is clipped.
  const longest = Math.max(0, ...items.map((i) => i.label.length + (i.marker ? 2 : 0)))
  const labelW = Math.min(320, Math.max(120, Math.ceil(longest * 6.6) + 16))
  const plotW = 300
  const width = labelW + plotW + 70
  const scale = plotW / (hi - lo)
  const zeroX = labelW + -lo * scale
  const height = items.length * rowH + 8
  return (
    <ChartFigure
      title={title}
      description={description}
      table={{ columns: ['Item', 'Value'], rows: items.map((i) => [i.label, format(i.value)]) }}
    >
      <svg className="chart-svg" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${title}. ${description}`}>
        {lo < 0 && <line x1={zeroX} x2={zeroX} y1={0} y2={height} className="zero-line" />}
        {items.map((item, idx) => {
          const y = idx * rowH + 4
          const w = Math.abs(item.value) * scale
          const x = item.value >= 0 ? zeroX : zeroX - w
          return (
            <g key={item.label}>
              <text x={labelW - 8} y={y + 18} textAnchor="end" className="chart-label">
                {item.marker ? `${item.marker} ` : ''}
                {item.label}
              </text>
              <rect
                x={x}
                y={y + 4}
                width={w}
                height={rowH - 10}
                rx={3}
                className={`bar ${item.value < 0 ? 'bar-negative' : ''} ${item.className ?? ''}`}
              />
              <text x={zeroX + Math.max(0, item.value) * scale + 6} y={y + 18} className="chart-value">
                {format(item.value)}
              </text>
            </g>
          )
        })}
      </svg>
    </ChartFigure>
  )
}

interface Series {
  name: string
  values: (number | null)[]
  className: string
  /** Line pattern, so series are not told apart by colour alone. */
  dash?: 'dashed' | 'dotted'
}

const DASH = { dashed: '7 4', dotted: '2 4' } as const

interface LineChartProps {
  title: string
  description: string
  labels: string[]
  series: Series[]
  band?: { name: string; lower: (number | null)[]; upper: (number | null)[] }
  refBand?: { name: string; low: number; high: number }
  markers?: { index: number; label: string }[]
  yLabel: string
  format?: (v: number) => string
  tableExtra?: { name: string; values: (string | number)[] }[]
}

const W = 640
const H = 260
const PAD = { l: 52, r: 16, t: 14, b: 42 }

function niceRange(values: number[]): [number, number] {
  if (values.length === 0) return [0, 1]
  let lo = Math.min(...values)
  let hi = Math.max(...values)
  if (lo === hi) {
    lo -= 1
    hi += 1
  }
  const pad = (hi - lo) * 0.08
  return [Math.floor((lo - pad) * 10) / 10, Math.ceil((hi + pad) * 10) / 10]
}

export function LineChart({
  title,
  description,
  labels,
  series,
  band,
  refBand,
  markers = [],
  yLabel,
  format = (v) => v.toFixed(1),
  tableExtra = [],
}: LineChartProps) {
  const all: number[] = []
  series.forEach((s) => s.values.forEach((v) => v !== null && all.push(v)))
  band?.lower.forEach((v) => v !== null && all.push(v))
  band?.upper.forEach((v) => v !== null && all.push(v))
  if (refBand) all.push(refBand.low, refBand.high)
  const [lo, hi] = niceRange(all)
  const n = Math.max(1, labels.length - 1)
  const x = (i: number) => PAD.l + (i / n) * (W - PAD.l - PAD.r)
  const y = (v: number) => PAD.t + (1 - (v - lo) / (hi - lo)) * (H - PAD.t - PAD.b)

  const path = (vals: (number | null)[]) => {
    let d = ''
    let pen = false
    vals.forEach((v, i) => {
      if (v === null) {
        pen = false
        return
      }
      d += `${pen ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)} `
      pen = true
    })
    return d.trim()
  }

  let bandPath = ''
  if (band) {
    const idx = band.lower.map((v, i) => (v !== null && band.upper[i] !== null ? i : -1)).filter((i) => i >= 0)
    if (idx.length > 0) {
      const top = idx.map((i) => `${x(i).toFixed(1)},${y(band.upper[i] as number).toFixed(1)}`)
      const bottom = [...idx].reverse().map((i) => `${x(i).toFixed(1)},${y(band.lower[i] as number).toFixed(1)}`)
      bandPath = `M${top.join(' L')} L${bottom.join(' L')} Z`
    }
  }
  const ticks = [lo, lo + (hi - lo) / 2, hi]
  const labelEvery = Math.max(1, Math.ceil(labels.length / 6))

  const columns = ['Label', ...series.map((s) => s.name), ...(band ? [`${band.name} low`, `${band.name} high`] : []), ...tableExtra.map((t) => t.name)]
  const rows = labels.map((label, i) => [
    label,
    ...series.map((s) => (s.values[i] === null ? '—' : format(s.values[i] as number))),
    ...(band
      ? [band.lower[i] === null ? '—' : format(band.lower[i] as number), band.upper[i] === null ? '—' : format(band.upper[i] as number)]
      : []),
    ...tableExtra.map((t) => t.values[i] ?? '—'),
  ])

  return (
    <ChartFigure title={title} description={description} table={{ columns, rows }}>
      <svg className="chart-svg" viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`${title}. ${description}`}>
        {refBand && (
          <rect
            x={PAD.l}
            y={y(refBand.high)}
            width={W - PAD.l - PAD.r}
            height={Math.max(0, y(refBand.low) - y(refBand.high))}
            className="ref-band"
          />
        )}
        {ticks.map((t) => (
          <g key={t}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(t)} y2={y(t)} className="grid" />
            <text x={PAD.l - 6} y={y(t) + 4} textAnchor="end" className="chart-axis">
              {format(t)}
            </text>
          </g>
        ))}
        <text x={12} y={H / 2} className="chart-axis" transform={`rotate(-90 12 ${H / 2})`} textAnchor="middle">
          {yLabel}
        </text>
        {labels.map((l, i) =>
          i % labelEvery === 0 || i === labels.length - 1 ? (
            <text key={`${l}-${i}`} x={x(i)} y={H - PAD.b + 18} textAnchor="middle" className="chart-axis">
              {l}
            </text>
          ) : null,
        )}
        {bandPath && <path d={bandPath} className="forecast-band" />}
        {series.map((s) => (
          <path
            key={s.name}
            d={path(s.values)}
            className={`line ${s.className}`}
            strokeDasharray={s.dash ? DASH[s.dash] : undefined}
            strokeLinecap={s.dash === 'dotted' ? 'round' : undefined}
            fill="none"
          />
        ))}
        {series.map((s) =>
          s.values.map((v, i) =>
            v === null ? null : <circle key={`${s.name}-${i}`} cx={x(i)} cy={y(v)} r={2.5} className={`dot ${s.className}`} />,
          ),
        )}
        {markers.map((m) => {
          const v = series[0]?.values[m.index]
          if (v === null || v === undefined) return null
          return (
            <g key={`m-${m.index}`}>
              <circle cx={x(m.index)} cy={y(v)} r={7} className="marker" />
              <title>{m.label}</title>
            </g>
          )
        })}
      </svg>
      <ul className="legend" aria-label="Legend">
        {series.map((s) => (
          <li key={s.name}>
            <span className={`swatch swatch-line ${s.className}${s.dash ? ` ${s.dash}` : ''}`} aria-hidden="true" /> {s.name}
            {s.dash ? <span className="sr-only"> ({s.dash} line)</span> : null}
          </li>
        ))}
        {band && (
          <li>
            <span className="swatch forecast-band" aria-hidden="true" /> {band.name}
          </li>
        )}
        {refBand && (
          <li>
            <span className="swatch ref-band" aria-hidden="true" /> {refBand.name}
          </li>
        )}
        {markers.length > 0 && (
          <li>
            <span className="swatch marker" aria-hidden="true" /> Detected anomaly
          </li>
        )}
      </ul>
    </ChartFigure>
  )
}
