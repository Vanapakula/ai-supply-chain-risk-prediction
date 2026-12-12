import { Link } from 'react-router'
import type { AlertListItem } from '../api/types'
import { personaLabel, titleCase } from '../format'
import { ActionLabel, RiskBadge, TableWrap } from './common'

export function AlertTable({ items, caption }: { items: AlertListItem[]; caption: string }) {
  return (
    <TableWrap label={caption}>
      <table>
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr>
            <th scope="col">Alert</th>
            <th scope="col">Risk</th>
            <th scope="col">Recommended</th>
            <th scope="col">Human decision</th>
            <th scope="col">Status</th>
            <th scope="col">Owner</th>
          </tr>
        </thead>
        <tbody>
          {items.map((a) => (
            <tr key={a.id}>
              <td>
                <Link to={`/alerts/${a.id}`}>{a.title}</Link>
              </td>
              <td>
                <RiskBadge band={a.band} index={a.risk_index} />
              </td>
              <td>
                <ActionLabel action={a.recommended_action} />
              </td>
              <td>
                <ActionLabel action={a.action} />
              </td>
              <td>{titleCase(a.status)}</td>
              <td>{a.owner ? personaLabel(a.owner) : <span className="muted">Unassigned</span>}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </TableWrap>
  )
}
