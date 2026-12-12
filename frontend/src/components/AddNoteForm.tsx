import { useState, type FormEvent } from 'react'
import { api, errorMessage } from '../api/client'

/** Stand-alone note on an alert (POST /api/alerts/{id}/notes) — no change to its decision. */
export function AddNoteForm({ alertId, onAdded }: { alertId: number; onAdded: () => Promise<void> }) {
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (text.trim() === '') {
      setError('Write the note first.')
      return
    }
    setBusy(true)
    try {
      await api.addNote(alertId, text.trim())
      setText('')
      await onAdded()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="note-form" onSubmit={submit} noValidate>
      <div className="form-row">
        <label htmlFor="new-note">Add a note</label>
        <textarea
          id="new-note"
          value={text}
          maxLength={2000}
          rows={3}
          onChange={(e) => setText(e.target.value)}
          aria-describedby="new-note-help"
        />
        <span id="new-note-help" className="small muted">
          Recorded with your persona and time in the audit history; it does not change the decision.
        </span>
      </div>
      {error && (
        <div className="form-error" role="alert">
          {error}
        </div>
      )}
      <button type="submit" className="btn" disabled={busy}>
        {busy ? 'Adding…' : 'Add note'}
      </button>
    </form>
  )
}
