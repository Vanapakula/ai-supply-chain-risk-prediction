import { useState, type FormEvent } from 'react'
import { api, errorMessage } from '../api/client'
import type { ImportResult } from '../api/types'
import { TableWrap } from './common'

export function CsvUploadForm({ canImport }: { canImport: boolean }) {
  const [file, setFile] = useState<File | null>(null)
  const [confirm, setConfirm] = useState(false)
  const [dryRun, setDryRun] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<ImportResult | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    if (!file) {
      setError('Choose a .csv file to upload.')
      return
    }
    if (!confirm) {
      setError('Confirm that the file contains only synthetic or non-confidential data.')
      return
    }
    setBusy(true)
    try {
      const r = await api.importShipments(file, confirm, dryRun)
      setResult(r)
    } catch (err) {
      setResult(null)
      setError(errorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      {!canImport && (
        <p className="state state-empty" role="note">
          CSV import is available to the Analyst and Demo admin personas. Switch persona in the header.
        </p>
      )}
      <form className="upload-form" onSubmit={submit} noValidate>
        <div className="form-row">
          <label htmlFor="csv-file">Shipment CSV file</label>
          <input
            id="csv-file"
            type="file"
            accept=".csv,text/csv"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            disabled={!canImport}
          />
          <span className="small muted">UTF-8, at most 1 MB and 5,000 rows. Invalid rows are rejected with reasons.</span>
        </div>
        <label className="checkbox">
          <input type="checkbox" checked={confirm} onChange={(e) => setConfirm(e.target.checked)} disabled={!canImport} />
          <span>I confirm this file contains only synthetic or non-confidential data</span>
        </label>
        <label className="checkbox">
          <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} disabled={!canImport} />
          <span>Dry run (validate only, do not save)</span>
        </label>
        {error && (
          <div className="form-error" role="alert">
            {error}
          </div>
        )}
        <button type="submit" className="btn btn-primary" disabled={!canImport || busy}>
          {busy ? 'Uploading…' : 'Upload and validate'}
        </button>
      </form>

      <div className="import-result">
        {/* Only the one-line summary is a live region; the error table is read on demand (L13). */}
        <p role="status" aria-live="polite">
          {result && (
            <>
              <strong>
                {result.dry_run ? 'Dry run' : 'Import'} {result.status}:
              </strong>{' '}
              {result.accepted_rows} accepted, {result.rejected_rows} rejected of {result.total_rows} rows
              {result.rescored ? ' · risk re-scored' : ''}.
            </>
          )}
        </p>
        {result && result.errors.length > 0 && (
          <>
            <TableWrap label="Row-level validation errors">
              <table>
                <caption>Row-level validation errors</caption>
                <thead>
                  <tr>
                    <th scope="col">Row</th>
                    <th scope="col">Column</th>
                    <th scope="col">Value</th>
                    <th scope="col">Problem</th>
                  </tr>
                </thead>
                <tbody>
                  {result.errors.map((er, i) => (
                    <tr key={`${er.row}-${er.column}-${i}`}>
                      <td>{er.row === 0 ? 'header' : er.row}</td>
                      <td>{er.column}</td>
                      <td>
                        <code>{er.value || '(empty)'}</code>
                      </td>
                      <td>{er.message}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </TableWrap>
            <a className="btn btn-small" href={`/api/imports/${result.batch_id}/errors.csv`} download>
              Download error report (CSV)
            </a>
            {result.errors_truncated && <p className="small muted">Only the first 200 errors are shown.</p>}
          </>
        )}
      </div>
    </div>
  )
}
