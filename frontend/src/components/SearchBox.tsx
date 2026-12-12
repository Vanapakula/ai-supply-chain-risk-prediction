import { useState } from 'react'

/**
 * Search input whose draft follows the URL (M4): when the applied value changes — Clear filters,
 * Back, a link — the box shows it, but typing is never overwritten. The <input> is never remounted,
 * so focus stays put when the search is submitted with Enter.
 */
export function useSearchDraft(applied: string) {
  const [draft, setDraft] = useState(applied)
  const [seen, setSeen] = useState(applied)
  // Adjust state while rendering when the applied value changes (React's documented pattern):
  // every change resets the draft, including back to an earlier value (''→'north'→'').
  if (seen !== applied) {
    setSeen(applied)
    setDraft(applied)
  }
  return [seen !== applied ? applied : draft, setDraft] as const
}

interface Props {
  id: string
  label: string
  value: string
  onChange: (v: string) => void
}

export function SearchBox({ id, label, value, onChange }: Props) {
  return (
    <div className="form-row">
      <label htmlFor={id}>{label}</label>
      <input id={id} type="search" name="search" value={value} maxLength={60} onChange={(e) => onChange(e.target.value)} />
    </div>
  )
}
