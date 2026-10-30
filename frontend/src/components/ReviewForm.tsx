import { useState, type FormEvent } from 'react'
import { ApiError, api, errorMessage } from '../api/client'
import type { AlertDetail, AlertUpdate } from '../api/types'
import { personaLabel, titleCase } from '../format'

const ACTION_HELP: Record<string, string> = {
  flag: 'Record elevated risk for watching; no escalation yet.',
  escalate: 'Route to the risk manager for a decision.',
  mitigate: 'Record a human mitigation plan (the system does not execute it).',
}
const OWNERS = ['planner', 'analyst', 'risk_manager'] as const

interface Props {
  detail: AlertDetail
  persona: string
  onSaved: (d: AlertDetail) => void
  onReload: () => void
}

export function ReviewForm({ detail, persona, onSaved, onReload }: Props) {
  const { alert } = detail
  const [action, setAction] = useState<string>(alert.action ?? '')
  const [status, setStatus] = useState<string>(alert.status)
  const [owner, setOwner] = useState<string>(alert.owner ?? '')
  const [note, setNote] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [conflict, setConflict] = useState(false)
  const [saved, setSaved] = useState<string | null>(null)

  const canReview = detail.allowed_actions.length > 0 || detail.allowed_transitions.length > 0
  if (!canReview) {
    return (
      <div className="state state-empty" role="note">
        <p>
          <strong>Read-only for {personaLabel(persona)}.</strong> Only a planner, analyst or risk manager can review
          alerts. Choose one of those demo personas in the header to record a decision.
        </p>
      </div>
    )
  }

  const actionChanged = action !== '' && action !== (alert.action ?? '')
  const statusChanged = status !== alert.status
  const ownerChanged = owner !== (alert.owner ?? '')
  const noteRequired =
    (actionChanged && action === 'mitigate') ||
    (statusChanged && status === 'dismissed' && (alert.band === 'high' || alert.band === 'critical'))
  const statusOptions = [alert.status, ...detail.allowed_transitions.filter((s) => s !== alert.status)]

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setSaved(null)
    setConflict(false)
    if (noteRequired && note.trim() === '') {
      setError(action === 'mitigate' ? 'Describe the mitigation plan in the note.' : 'Explain why this alert is dismissed.')
      return
    }
    const body: AlertUpdate = { version: alert.version }
    if (actionChanged) body.action = action as AlertUpdate['action']
    if (statusChanged) body.status = status as AlertUpdate['status']
    if (ownerChanged) body.owner = (owner || null) as AlertUpdate['owner']
    if (note.trim()) body.note = note.trim()
    if (!actionChanged && !statusChanged && !ownerChanged && !note.trim()) {
      setError('Nothing to update — change a field or add a note.')
      return
    }
    setSaving(true)
    try {
      const updated = await api.reviewAlert(alert.id, body)
      setNote('')
      setSaved('Saved. Your decision is recorded in the audit history below.')
      onSaved(updated)
    } catch (err) {
      if (err instanceof ApiError && err.status === 409) {
        setConflict(true)
        setError('Someone else changed this alert. Reload it, then apply your change again.')
      } else {
        setError(errorMessage(err))
      }
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="review-form" onSubmit={submit} aria-describedby="review-help" noValidate>
      <p id="review-help" className="small muted">
        Recommended: <strong>{alert.recommended_action}</strong>. You decide the response; nothing is executed
        automatically.
      </p>
      <fieldset>
        <legend>Response</legend>
        {detail.allowed_actions.map((a) => (
          <label key={a} className="radio">
            <input type="radio" name="action" value={a} checked={action === a} onChange={() => setAction(a)} />
            <span>
              <strong>{titleCase(a)}</strong> — <span className="muted">{ACTION_HELP[a]}</span>
            </span>
          </label>
        ))}
      </fieldset>
      <div className="form-row">
        <label htmlFor="review-status">Status</label>
        <select id="review-status" value={status} onChange={(e) => setStatus(e.target.value)}>
          {statusOptions.map((s) => (
            <option key={s} value={s}>
              {titleCase(s)}
              {s === alert.status ? ' (current)' : ''}
            </option>
          ))}
        </select>
      </div>
      <div className="form-row">
        <label htmlFor="review-owner">Owner</label>
        <select id="review-owner" value={owner} onChange={(e) => setOwner(e.target.value)}>
          <option value="">Unassigned</option>
          {OWNERS.map((o) => (
            <option key={o} value={o}>
              {personaLabel(o)}
            </option>
          ))}
        </select>
      </div>
      <div className="form-row">
        <label htmlFor="review-note">
          Note {noteRequired ? <span className="required">(required)</span> : <span className="muted">(optional)</span>}
        </label>
        <textarea
          id="review-note"
          value={note}
          maxLength={2000}
          rows={4}
          onChange={(e) => setNote(e.target.value)}
          aria-describedby="note-count"
          aria-required={noteRequired}
        />
        <span id="note-count" className="small muted">
          {note.length}/2000 characters
        </span>
      </div>
      {error && (
        <div className="form-error" role="alert">
          {error}{' '}
          {conflict && (
            <button type="button" className="btn btn-small" onClick={onReload}>
              Reload alert
            </button>
          )}
        </div>
      )}
      {saved && (
        <div className="form-success" role="status">
          {saved}
        </div>
      )}
      <button type="submit" className="btn btn-primary" disabled={saving}>
        {saving ? 'Saving…' : 'Save review'}
      </button>
    </form>
  )
}
