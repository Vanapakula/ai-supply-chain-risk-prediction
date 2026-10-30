# Blocker Log

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Living document |
| Owner | Shravani Vanapakula |
| Last updated | 2026-10-22 |

Policy (master prompt §1.9, `docs/TEST_STRATEGY.md` §10): a failing task gets at most three focused repair cycles. If it is still failing, it is logged here with exact evidence and a safe workaround, marked Blocked in `Plan.md`, and revisited at phase regression. Independent work continues.

## Entry Template
```markdown
### BLK-NNN: <short title>
- Status: Open | Workaround in place | Resolved
- Severity: Critical | High | Medium | Low
- Affected task IDs:
- Affected requirement IDs:
- First seen (date, phase):
- Command:
- Exit status:
- Evidence (relevant error excerpt):
- Root-cause analysis:
- Repair attempts (1–3, what was tried, result):
- Safe workaround:
- Unaffected work that continued:
- Revisit at:
- Resolution / evidence:
```

## Current Blockers
**None blocking** as of 2026-10-22.

## Watch Items (not blockers)
| ID | Item | Risk | Planned handling | Status |
|---|---|---|---|---|
| W-001 | Playwright Chromium download (`npx playwright install chromium`) needs network access to the Playwright CDN | E2E (T-E2E-*) cannot run offline or if the download fails | Install during `make setup` while online. If the download fails after 3 attempts, record BLK-NNN, run the E2E critical paths manually in the in-app browser with recorded evidence, and keep the API/component tests as automated coverage | Watching |
| W-002 | Python 3.14.7 is recent; some packages may lack wheels or have edge-case incompatibilities | Install or runtime failures | The required set was verified to install and import on 3.14.7 (REPOSITORY_AUDIT §2), pinned in `uv.lock`. Fallback: `uv python install 3.13` and pin `requires-python` (record as an ADR) | Watching |
| W-003 | Docker is not installed | None — Docker is not required (ADR-002) | Local-first stack; no action | Closed (not needed) |


## Status at release candidate (2026-10-29)
No open blockers. Watch items resolved:
- Playwright Chromium download succeeded (`npx playwright install chromium`); 18 E2E tests pass.
- Python 3.14.7: every locked dependency installs and imports; `uv sync --locked` into a fresh environment verified.
- Docker absent: not needed; the demo is local-only by design (ADR-002).

Defects found and fixed during the Phase 9 gate (bounded repair, one cycle each):
- D-01 (High): `views.supplier_names` used `Result.tuples()`, deprecated in SQLAlchemy 2.1; with `DeprecationWarning` treated as an error in tests it raised 500s on most read endpoints. Fixed by iterating rows. Root cause: an "unsafe" auto-fix applied by the linter earlier.
- D-02 (Medium): seven `assert` statements in application code tripped the bandit-style `S101` rule in `make scan`; replaced with explicit guards.
- D-03 (Low): SPA catch-all route answered `HEAD` with 405; now accepts GET and HEAD.
- D-04 (Low, docs): demo script step 4 promised a "high-risk upstream tier-2 supplier"; the rehearsal showed the planted upstream in the low band, so the script now reads the value from screen (DECISIONS 2026-10-29).
- D-05 (Medium, found by the plan audit): no React error boundary existed, so a render error in one page would blank the whole app. Added `frontend/src/components/ErrorBoundary.tsx` (per-route `errorElement` keeps the shell; app-level class boundary as last resort) with a unit test.
- D-06 (Low): nothing tested that the backend serves the built SPA, static assets, HEAD, or blocks path traversal. Added `backend/tests/api/test_static.py` (T-API-024, 4 tests).
- D-07 (Low, docs): `docs/SECURITY_FINDINGS.md` was planned for every phase gate but never written; written retrospectively from the scans and tests that did run.
