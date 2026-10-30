import { useMemo, useState, type KeyboardEvent } from 'react'
import { Link } from 'react-router'
import { api } from '../api/client'
import { useApi } from '../api/hooks'
import type { NetworkGraph, NetworkNode } from '../api/types'
import { DataState, RiskBadge, Section } from '../components/common'
import { RouteAnnouncer } from '../components/RouteAnnouncer'
import { pct } from '../format'

const COL_X: Record<number, number> = { 3: 90, 2: 330, 1: 570, 0: 800 }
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

function layout(graph: NetworkGraph) {
  const pos = new Map<string, { x: number; y: number }>()
  const byTier = new Map<number, NetworkNode[]>()
  graph.nodes.forEach((n) => byTier.set(n.tier, [...(byTier.get(n.tier) ?? []), n]))
  let maxRows = 1
  byTier.forEach((nodes) => (maxRows = Math.max(maxRows, nodes.length)))
  const height = TOP + maxRows * ROW_H + 10
  byTier.forEach((nodes, tier) => {
    const sorted = [...nodes].sort((a, b) => (b.risk_index ?? 0) - (a.risk_index ?? 0) || a.id.localeCompare(b.id))
    const offset = ((maxRows - sorted.length) * ROW_H) / 2
    sorted.forEach((n, i) => pos.set(n.id, { x: COL_X[tier] ?? 800, y: TOP + offset + i * ROW_H + ROW_H / 2 }))
  })
  return { pos, height }
}

export function Network() {
  const { data, error, loading, reload } = useApi((s) => api.network()(s), [])
  const [selected, setSelected] = useState<string | null>('SUP-007')
  const { pos, height } = useMemo(() => (data ? layout(data) : { pos: new Map(), height: 300 }), [data])
  const node = data?.nodes.find((n) => n.id === selected) ?? null
  const upstream = data && selected ? data.edges.filter((e) => e.target === selected) : []
  const downstream = data && selected ? data.edges.filter((e) => e.source === selected) : []
  const name = (id: string) => data?.nodes.find((n) => n.id === id)?.label ?? id
  const onKey = (e: KeyboardEvent, id: string) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      setSelected(id)
    }
  }
  return (
    <div className="page">
      <RouteAnnouncer title="Supplier network" />
      <h1>Supplier network</h1>
      <p className="lede">
        <strong>Graph propagation heuristic — not a graph neural network.</strong> A supplier's network score is the
        strongest risk reaching it from suppliers up to two hops upstream, discounted by dependency weight and distance
        (decay {data?.decay ?? 0.6}).
      </p>
      <DataState loading={loading} error={error} onRetry={reload} label="network" empty={!!data && data.nodes.length <= 1} emptyMessage="No suppliers in the network.">
        {data && (
          <div className="grid-2 grid-wide-left">
            <Section title="Tiered network (tier 3 → tier 2 → tier 1 → Our Company)">
              <figure className="chart">
                <figcaption>
                  <span className="chart-desc">
                    Shapes and colours show the risk band (○ low, ◐ medium, ▲ high, ◆ critical). Use Tab to move between
                    suppliers and Enter to select one.
                  </span>
                </figcaption>
                <div className="network-scroll">
                  <svg className="network-svg" viewBox={`0 0 880 ${height}`} role="group" aria-label="Supplier network graph">
                    {[3, 2, 1, 0].map((t) => (
                      <text key={t} x={COL_X[t]} y={20} textAnchor="middle" className="chart-axis">
                        {t === 0 ? 'Our Company' : `Tier ${t}`}
                      </text>
                    ))}
                    {data.edges.map((e) => {
                      const a = pos.get(e.source)
                      const b = pos.get(e.target)
                      if (!a || !b) return null
                      const hot = selected === e.source || selected === e.target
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
                      const label = `${n.tier === 0 ? 'Our Company' : n.id} — ${n.label}, ${n.tier === 0 ? 'our company' : `tier ${n.tier}`}, ${n.band ? `${n.band} risk, index ${n.risk_index?.toFixed(1)}` : 'not assessed'}`
                      return (
                        <g
                          key={n.id}
                          role="button"
                          tabIndex={0}
                          aria-label={label}
                          aria-pressed={selected === n.id}
                          className={`node${selected === n.id ? ' node-selected' : ''}`}
                          onClick={() => setSelected(n.id)}
                          onKeyDown={(e) => onKey(e, n.id)}
                        >
                          <title>{label}</title>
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
                <ul className="item-list">
                  {data.nodes
                    .filter((n) => n.tier > 0)
                    .map((n) => (
                      <li key={n.id}>
                        <Link to={`/suppliers/${n.id}`}>{n.label}</Link> (tier {n.tier}) <RiskBadge band={n.band} index={n.risk_index} /> · network score{' '}
                        {pct(n.network_score)} · supplies {data.edges.filter((e) => e.source === n.id).map((e) => name(e.target)).join(', ') || '—'}
                      </li>
                    ))}
                </ul>
              </details>
            </Section>
            <Section title="Selected supplier">
              {!node ? (
                <p className="muted">Select a node to see its neighbours.</p>
              ) : node.tier === 0 ? (
                <p>Our Company (synthetic) — receives shipments from all tier-1 suppliers.</p>
              ) : (
                <div aria-live="polite">
                  <h3>
                    <Link to={`/suppliers/${node.id}`}>{node.label}</Link>
                  </h3>
                  <p>
                    Tier {node.tier} · {node.region} · <RiskBadge band={node.band} index={node.risk_index} />
                  </p>
                  <p>
                    Network score: <strong>{pct(node.network_score)}</strong>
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
                  <ul className="item-list">
                    {downstream.map((e) => (
                      <li key={e.target}>
                        <button type="button" className="link-btn" onClick={() => setSelected(e.target)}>
                          {name(e.target)}
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </Section>
          </div>
        )}
      </DataState>
    </div>
  )
}
