import { Link } from 'react-router'
import type { ShipmentListItem } from '../api/types'
import { dateOnly, titleCase } from '../format'
import { RiskBadge, SortableHeader, SyntheticTag, TableWrap } from './common'

interface Props {
  items: ShipmentListItem[]
  caption: string
  sort?: { sort: string; order: 'asc' | 'desc'; onSort: (f: string, o: 'asc' | 'desc') => void }
  showSupplier?: boolean
}

export function ShipmentStatus({ s }: { s: ShipmentListItem }) {
  if (s.status === 'delivered') {
    return (
      <span>
        Delivered{' '}
        {s.is_delayed ? (
          <span className="tag tag-late">{s.delay_days} days late</span>
        ) : (
          <span className="tag tag-ok">on time</span>
        )}
      </span>
    )
  }
  if (s.status === 'in_transit') {
    return <span>In transit {s.is_overdue && <span className="tag tag-late">overdue</span>}</span>
  }
  return <span>{titleCase(s.status)}</span>
}

export function ShipmentTable({ items, caption, sort, showSupplier = true }: Props) {
  const head = (label: string, field: string) =>
    sort ? (
      <SortableHeader label={label} field={field} sort={sort.sort} order={sort.order} onSort={sort.onSort} />
    ) : (
      <th scope="col">{label}</th>
    )
  return (
    <TableWrap label={caption}>
      <table>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            {head('Shipment', 'id')}
            {showSupplier && <th scope="col">Supplier</th>}
            <th scope="col">Mode</th>
            {head('Ordered', 'order_date')}
            {head('Expected', 'expected_date')}
            <th scope="col">Status</th>
            <th scope="col">Cold chain</th>
            {head('Risk', 'risk_index')}
          </tr>
        </thead>
        <tbody>
          {items.map((s) => (
            <tr key={s.id}>
              <td>
                <Link to={`/shipments/${s.id}`}>{s.id}</Link>
                {s.source === 'csv_import' && <span className="tag">imported</span>} {s.is_synthetic && <SyntheticTag />}
              </td>
              {showSupplier && (
                <td>
                  <Link to={`/suppliers/${s.supplier_id}`}>{s.supplier_name}</Link>
                </td>
              )}
              <td>{s.transport_mode}</td>
              <td>{dateOnly(s.order_date)}</td>
              <td>{dateOnly(s.expected_date)}</td>
              <td>
                <ShipmentStatus s={s} />
              </td>
              <td>{s.is_cold_chain ? 'Yes' : 'No'}</td>
              <td>{s.band ? <RiskBadge band={s.band} index={s.risk_index} /> : <span className="muted small">not scored</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  )
}
