import { describe, expect, it } from 'vitest'
import { describeChanges } from '../components/Lists'
import { dateOnly, dateTime, num, pct, personaLabel, prob, score, titleCase } from '../format'

describe('format helpers', () => {
  it('pct shows rates exactly, including 0% and 100%', () => {
    expect(pct(0.8153)).toBe('82%')
    expect(pct(0.31094, 1)).toBe('31.1%')
    expect(pct(0)).toBe('0%')
    expect(pct(1)).toBe('100%')
    expect(pct(null)).toBe('—')
    expect(pct(undefined)).toBe('—')
  })

  it('prob never claims certainty (L5)', () => {
    expect(prob(0.8153)).toBe('82%')
    expect(prob(0.004)).toBe('<1%')
    expect(prob(0)).toBe('<1%')
    expect(prob(0.996)).toBe('>99%')
    expect(prob(1)).toBe('>99%')
    expect(prob(0.0004, 1)).toBe('<0.1%')
    expect(prob(0.9996, 1)).toBe('>99.9%')
    expect(prob(0.5, 1)).toBe('50.0%')
    expect(prob(null)).toBe('—')
  })

  it('score shows heuristic 0–1 values with two decimals (M3)', () => {
    expect(score(0.33741)).toBe('0.34')
    expect(score(1)).toBe('1.00')
    expect(score(null)).toBe('—')
  })

  it('num, dates and labels', () => {
    expect(num(1.6899, 2)).toBe('1.69')
    expect(num(undefined)).toBe('—')
    expect(dateOnly('2026-09-27T08:00:00')).toBe('2026-09-27')
    expect(dateOnly(null)).toBe('—')
    expect(dateTime('2026-09-27T08:05:09')).toBe('2026-09-27 08:05 UTC')
    expect(dateTime('')).toBe('—')
    expect(titleCase('in_review')).toBe('In Review')
    expect(titleCase(undefined)).toBe('—')
    expect(personaLabel('risk_manager')).toBe('Risk manager')
    expect(personaLabel('system')).toBe('System')
    expect(personaLabel('someone_else')).toBe('someone_else')
    expect(personaLabel(null)).toBe('Unassigned')
  })
})

describe('describeChanges (audit details)', () => {
  it('summarises before → after pairs', () => {
    expect(describeChanges({ changes: { status: ['open', 'in_review'], owner: [null, 'risk_manager'] } })).toBe(
      'status: open → in_review; owner: — → risk_manager',
    )
  })
  it('returns an empty string without changes and skips malformed entries', () => {
    expect(describeChanges({})).toBe('')
    expect(describeChanges({ note_id: 4 })).toBe('')
    expect(describeChanges({ changes: 'oops' })).toBe('')
    expect(describeChanges({ changes: { action: ['flag'], status: ['open', 'resolved'] } })).toBe('status: open → resolved')
  })
  it('stringifies non-string values', () => {
    expect(describeChanges({ changes: { version: [1, 2], flags: [{ a: 1 }, ''] } })).toBe('version: 1 → 2; flags: {"a":1} → —')
  })
})
