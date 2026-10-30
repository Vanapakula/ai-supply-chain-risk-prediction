import { useMemo, useRef, useState, type KeyboardEvent } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import type { NetworkGraph, NetworkNode } from '../api/types'
import { DataState, RiskBadge, Section, SyntheticTag } from '../components/common'
import { PageTitle, RouteAnnouncer } from '../components/RouteAnnouncer'
import { score } from '../format'

const COL_X: Record<number, number> = { 3: 90, 2: 330, 1: 570, 0: 800 }
const TIERS_LEFT_TO_RIGHT = [3, 2, 1, 0]
const ROW_H = 34
const TOP = 40

function NodeShape({ node, x, y }: { node: NetworkNode; x: number; y: number }) {
  const cls = `node-shape band-${node.band ?? 'none'}`
  if (node.tier === 0) return <rect x={x - 46} y={y - 14} width={92} height={28} rx={6} className="node-shape node-company" />
  switch (node.band) {
    case 'critical':
      return <polygon points={`${x},${y - 11} ${x + 11},${y} ${x},${y + 11} ${x - 11},${y}`} className={cls} />
    case 'high':
      return <polygon points={`${x},${y - 11} ${x + 11},${y + 9} ${x - 11},${y + 9}`} className={cls} />
    case 'medium':
      return (
        <g>
          <circle cx={x} cy={y} r={9} className={`${cls} hollow`} />
          <path d={`M${x},${y - 9} A9,9 0 0,0 ${x},${y + 9} Z`} className={cls} />
        </g>
      )
    default:
      return <circle cx={x} cy={y} r={8} className={`${cls} hollow`} />
  }
}

/** Selection ring (solid) and keyboard focus ring (dashed, larger) — distinct cues (M5). */
function Rings({ node, x, y }: { node: NetworkNode; x: number; y: number }) {
  if (node.tier === 0) {
    return (
      <>
        <rect x={x - 50} y={y - 18} width={100} height={36} rx={8} className="select-ring" />
        <rect x={x - 54} y={y - 22} width={108} height={44} rx={10} className="focus-ring" />
      </>
    )
  }
  return (
    <>
      <circle cx={x} cy={y} r={14} className="select-ring" />
      <circle cx={x} cy={y} r={18} className="focus-ring" />
    </>
  )
}

function layout(graph: NetworkGraph) {
  const pos = new Map<string, { x: number; y: number }>()
  const byTier = new Map<number, NetworkNode[]>()
  graph.nodes.forEach((n) => byTier.set(n.tier, [...(byTier.get(n.tier) ?? []), n]))
  let maxRows = 1
  byTier.forEach((nodes) => (maxRows = Math.max(maxRows, nodes.length)))
  const height = TOP + maxRows * ROW_H + 10
  // Columns left → right (tier 3 … Our Company), each top → bottom: the arrow-key grid.
  const columns: string[][] = []
  TIERS_LEFT_TO_RIGHT.forEach((tier) => {
    const nodes = byTier.get(tier)
    if (!nodes) return
    const sorted = [...nodes].sort((a, b) => (b.risk_index ?? 0) - (a.risk_index ?? 0) || a.id.localeCompare(b.id))
    const offset = ((maxRows - sorted.length) * ROW_H) / 2
    sorted.forEach((n, i) => pos.set(n.id, { x: COL_X[tier] ?? 800, y: TOP + offset + i * ROW_H + ROW_H / 2 }))
    columns.push(sorted.map((n) => n.id))
  })
  return { pos, height, columns }
}

function nodeLabel(n: NetworkNode): string {
  if (n.tier === 0) return `Our Company — ${n.label}`
  const risk = n.band
    ? `${n.band} risk${n.risk_index !== null ? `, index ${n.risk_index.toFixed(1)}` : ''}`
    : 'not assessed'
  return `${n.id} — ${n.label}, tier ${n.tier}, ${risk}${n.is_synthetic ? ', synthetic' : ''}`
}

/** Next node for an arrow key: Up/Down within a tier column, Left/Right to the nearest row of the next column. */
function step(columns: string[][], pos: Map<string, { y: number }>, id: string, key: string): string | null {
  const c = columns.findIndex((col) => col.includes(id))
  if (c < 0) return null
  const r = columns[c].indexOf(id)
  switch (key) {
    case 'ArrowUp':
      return columns[c][Math.max(0, r - 1)]
    case 'ArrowDown':
      return columns[c][Math.min(columns[c].length - 1, r + 1)]
    case 'ArrowLeft':
    case 'ArrowRight': {
      const target = columns[c + (key === 'ArrowRight' ? 1 : -1)]
      if (!target) return id
      const y = pos.get(id)?.y ?? 0
      return target.reduce((best, cand) => (Math.abs((pos.get(cand)?.y ?? 0) - y) < Math.abs((pos.get(best)?.y ?? 0) - y) ? cand : best))
    }
    case 'Home':
      return columns[0][0]
    case 'End':
      return columns[columns.length - 1].at(-1) ?? id
    default:
      return null
  }
}

export function Network() {
  const { data, error, loading, reload } = useApi((s) => api.network()(s), [])
  const [selected, setSelected] = useState<string | null>(null)
  const [active, setActive] = useState<string | null>(null)
  const nodeRefs = useRef(new Map<string, SVGGElement>())
  const { pos, height, columns } = useMemo(() => (data ? layout(data) : { pos: new Map(), height: 300, columns: [] }), [data])
  // Default selection: the highest-risk supplier (L9), not a hard-coded id.
  const topRisk = useMemo(
    () =>
      data?.nodes
        .filter((n) => n.tier > 0)
        .reduce<NetworkNode | null>((best, n) => (best === null || (n.risk_index ?? -1) > (best.risk_index ?? -1) ? n : best), null) ?? null,
    [data],
  )
  const selectedId = selected ?? topRisk?.id ?? null
  const focusId = active ?? selectedId ?? columns[0]?.[0] ?? null // the single Tab stop (roving tabindex)
  const node = data?.nodes.find((n) => n.id === selectedId) ?? null
  const upstream = data && selectedId ? data.edges.filter((e) => e.target === selectedId) : []
  const downstream = data && selectedId ? data.edges.filter((e) => e.source === selectedId) : []
  const name = (id: string) => data?.nodes.find((n) => n.id === id)?.label ?? id

  const onKey = (e: KeyboardEvent, id: string) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      setSelected(id)
      return
    }
    const next = step(columns, pos, id, e.key)
    if (next === null) return
    e.preventDefault()
    setActive(next)
    nodeRefs.current.get(next)?.focus()
  }

  return (
    <div className="page">
      <RouteAnnouncer title="Supplier network" />
      <PageTitle>Supplier network</PageTitle>
      <p className="lede">
        <strong>Graph propagation heuristic — not a graph neural network.</strong> A supplier's network score (0–1) is
        the strongest risk reaching it from suppliers up to two hops upstream, discounted by dependency weight and
        distance{data ? ` (decay ${data.decay})` : ''}.
      </p>
      <DataState loading={loading} error={error} onRetry={reload} label="network" empty={!!data && data.nodes.length <= 1} emptyMessage="No suppliers in the network.">
        {data && (
          <div className="grid-2 grid-wide-left">
            <Section title="Tiered network (tier 3 → tier 2 → tier 1 → Our Company)">
              <figure className="chart">
                <figcaption>
                  <span className="chart-desc" id="network-help">
                    Shapes and colours show the risk band (○ low, ◐ medium, ▲ high, ◆ critical). Tab into the graph, move
                    between suppliers with the arrow keys (up/down within a tier, left/right across tiers) and press Enter
                    or Space to select one.
                  </span>
                </figcaption>
                <div className="network-scroll">
                  <svg
                    className="network-svg"
                    viewBox={`0 0 880 ${height}`}
                    role="group"
                    aria-label="Supplier network graph"
                    aria-describedby="network-help"
                  >
                    {TIERS_LEFT_TO_RIGHT.map((t) => (
                      <text key={t} x={COL_X[t]} y={20} textAnchor="middle" className="chart-axis">
                        {t === 0 ? 'Our Company' : `Tier ${t}`}
                      </text>
                    ))}
                    {data.edges.map((e) => {
                      const a = pos.get(e.source)
                      const b = pos.get(e.target)
                      if (!a || !b) return null
                      const hot = selectedId === e.source || selectedId === e.target
                      return (
                        <line
                          key={`${e.source}-${e.target}`}
                          x1={a.x}
                          y1={a.y}
                          x2={b.x}
                          y2={b.y}
                          className={`edge${hot ? ' edge-hot' : ''}`}
                          strokeWidth={0.6 + e.weight * 2}
                        />
                      )
                    })}
                    {data.nodes.map((n) => {
                      const p = pos.get(n.id)
                      if (!p) return null
                      const label = nodeLabel(n)
                      return (
                        <g
                          key={n.id}
                          ref={(el) => {
                            if (el) nodeRefs.current.set(n.id, el)
                            else nodeRefs.current.delete(n.id)
                          }}
                          role="button"
                          tabIndex={n.id === focusId ? 0 : -1}
                          aria-label={label}
                          aria-pressed={selectedId === n.id}
                          className={`node${selectedId === n.id ? ' node-selected' : ''}`}
                          onClick={() => {
                            setActive(n.id)
                            setSelected(n.id)
                          }}
                          onFocus={() => setActive(n.id)}
                          onKeyDown={(e) => onKey(e, n.id)}
                        >
                          <title>{label}</title>
                          <Rings node={n} x={p.x} y={p.y} />
                          <NodeShape node={n} x={p.x} y={p.y} />
                          <text x={n.tier === 0 ? p.x : p.x + 15} y={p.y + 4} className="node-label" textAnchor={n.tier === 0 ? 'middle' : 'start'}>
                            {n.tier === 0 ? 'Our Company' : n.id}
                          </text>
                        </g>
                      )
                    })}
                  </svg>
                </div>
              </figure>
              <details className="chart-table">
                <summary>View network as a list</summary>
                <ul className="item-list" aria-label="Suppliers in the network">
                  {data.nodes
                    .filter((n) => n.tier > 0)
                    .map((n) => (
                      <li key={n.id}>
                        <Link to={`/suppliers/${n.id}`}>{n.label}</Link> {n.is_synthetic && <SyntheticTag />} (tier {n.tier}){' '}
                        <RiskBadge band={n.band} index={n.risk_index} /> · network score {score(n.network_score)} (score 0–1) ·
                        supplies{' '}
                        {data.edges
                          .filter((e) => e.source === n.id)
                          .map((e) => name(e.target))
                          .join(', ') || '—'}
                      </li>
                    ))}
                </ul>
              </details>
            </Section>
            <Section title="Selected supplier">
              <div aria-live="polite">
                {!node ? (
                  <p className="muted">Select a node to see its neighbours.</p>
                ) : node.tier === 0 ? (
                  <p>{node.label} — receives shipments from all tier-1 suppliers.</p>
                ) : (
                  <>
                    <h3>
                      <Link to={`/suppliers/${node.id}`}>{node.label}</Link> {node.is_synthetic && <SyntheticTag />}
                    </h3>
                    <p>
                      Tier {node.tier} · {node.region ?? 'region unknown'} · <RiskBadge band={node.band} index={node.risk_index} />
                    </p>
                    <p>
                      Network score: <strong>{score(node.network_score)}</strong> <span className="muted small">(score 0–1, not a probability)</span>
                    </p>
                    <h4>Upstream (suppliers to it)</h4>
                    {upstream.length === 0 ? (
                      <p className="muted">None recorded.</p>
                    ) : (
                      <ul className="item-list">
                        {upstream.map((e) => (
                          <li key={e.source}>
                            <button type="button" className="link-btn" onClick={() => setSelected(e.source)}>
                              {name(e.source)}
                            </button>{' '}
                            <span className="muted small">weight {e.weight.toFixed(2)}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                    <h4>Downstream (it supplies)</h4>
                    {downstream.length === 0 ? (
                      <p className="muted">None recorded.</p>
                    ) : (
                      <ul className="item-list">
                        {downstream.map((e) => (
                          <li key={e.target}>
                            <button type="button" className="link-btn" onClick={() => setSelected(e.target)}>
                              {name(e.target)}
                            </button>
                          </li>
                        ))}
                      </ul>
                    )}
                  </>
                )}
              </div>
            </Section>
          </div>
        )}
      </DataState>
    </div>
  )
}
