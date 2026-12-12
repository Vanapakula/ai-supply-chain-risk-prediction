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

## Hardening pass (2026-10-29, after the first release candidate)
Defects found by three read-only reviews and fixed in the same session (all have regression tests in `backend/tests/api/test_review_fixes.py` unless noted):
- D-08 (High): an analyst could escalate **and** resolve an alert in one save, and could change an escalated alert back to "flag" and then close it — bypassing the risk-manager rule. Fixed in `services/alerts.py` (effective action; closed/escalated alerts are the risk manager's).
- D-09 (High): optimistic locking was Python-only; two concurrent writers both succeeded. Fixed with SQLAlchemy `version_id_col` (database `WHERE version = …`), `StaleDataError` → 409.
- D-10 (Medium): reopening a closed alert while a newer alert was open for the same entity hit the partial unique index → 500. Now 409 `active_alert_exists`.
- D-11 (Medium): access logs had `request_id: null`; 500 responses lacked `X-Request-ID`/CSP headers and tracebacks were not logged. Middleware now logs before resetting the context and builds the 500 itself.
- D-12 (Medium): OpenAPI documented FastAPI's default 422 body; the real body is the error envelope. Declared at router level; 401 declared everywhere.
- D-13 (Medium): 404/405 from routing skipped the envelope. Handler registered for Starlette's `HTTPException`.
- D-14 (Medium): the threat model claimed the model artifact's SHA-256 was checked before loading; it was not. Hash + training threshold now recorded in `model_versions.metadata` and verified before `joblib.load`.
- D-15 (Medium, ML validity): the label-knowable date depended on the label itself. Now `expected + threshold + 1` for every shipment (model version changed accordingly).
- D-16 (Medium): the CSV import endpoint was `async` but did blocking work on the event loop; now a sync handler with an early `Content-Length` check. Rejected-row count no longer capped by the 1,000-error cap.
- D-17 (Low): malformed CSV → 500; now 422 `malformed_csv`. Corrupt evaluation report → 404. `/ready` no longer blames the database for a model failure. Artifacts written atomically.
- D-18 (Low): forecast backtest scored forward-filled gaps; now only observed weeks. Network propagation keeps the best path, not the first found.
- D-19 (Low): `/health` and `/ready` required a valid persona header; now exempt. `X-Demo-User: viewer` accepted.
- D-20 (Dead code): unused constants, handlers, fields and duplicated helpers removed (backend); frontend dead exports/types removed by the frontend pass.
- Frontend defects (H1 focus loss on sort/paging, H2 false "Saved" after persona switch, H3 off-canvas axis labels, M1–M8, L1–L13) — see the frontend section of `docs/VERIFICATION_REPORT.md` once the frontend pass is verified.

## Network page removal (2026-11-10)
- D-21 (Watch, intermittent): in three full `make e2e` runs on 2026-11-10, two untouched tests each failed once and passed in isolation (shipments cold-chain filter read an empty table before the filtered rows rendered: 0/4 failures alone; suppliers keyboard sort left the table in its default order after the URL changed to `sort=name&order=asc`: 0/5 failures alone). The shipments assertion now waits for the first row (`browse.spec.ts`). The suppliers sort race (URL updated, table data not refreshed) is **open** and predates this change; it is a candidate `useApi`/query-param ordering issue to investigate before any further frontend work. Not caused by the Network page removal.
- Environment: Playwright's Chromium cache was empty after the Mac restart; `npx playwright install chromium` restored `chromium_headless_shell-1248` (99 MiB) before the suite could run.
