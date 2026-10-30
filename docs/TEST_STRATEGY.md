# Test Strategy

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Approved for implementation |
| Owner | Shravani Vanapakula (prepared by qa-engineer role) |
| Last updated | 2026-10-22 |
| Related | `docs/PRD.md`, `docs/DECISIONS.md`, `docs/THREAT_MODEL.md`, `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/VERIFICATION_REPORT.md` |

## 1. Objectives
1. Prove that each Must requirement in `docs/PRD.md` (FR, NFR, DR, MLR) works, using automated evidence wherever practical.
2. Prove that the ML evaluation is valid: no leakage, time-aware split, honest baselines, deterministic output.
3. Prove that the human-in-the-loop guarantees hold: every mutation is audited, and no autonomous-action surface exists.
4. Prove that the demo is reproducible from reset, works offline, and degrades gracefully.
5. Never mark a requirement Verified based only on visual inspection (master prompt §9).

## 2. Test Pyramid and Levels

```
                 ┌───────────────┐
                 │  E2E (few)    │  Playwright: 3 critical paths
               ┌─┴───────────────┴─┐
               │ Contract + A11y   │  openapi.json diff, prohibited verbs, axe
             ┌─┴───────────────────┴─┐
             │ API / integration      │  FastAPI TestClient + temp SQLite
           ┌─┴───────────────────────┴─┐
           │ Unit: backend, ML, frontend│  pytest, vitest + Testing Library
           └───────────────────────────┘
```

| Level | Tooling | Location | What it covers |
|---|---|---|---|
| Backend unit | pytest | `backend/tests/unit/` | Risk fusion, band and action mapping, anomaly rules, forecast, network propagation, CSV row validation, CSV escaping, persona/role matrix, log formatter, seed generator quality |
| ML | pytest | `backend/tests/ml/` | Determinism, point-in-time features, time-split ordering, preprocessing fit on train only, metric schema, baselines present, calibration and threshold metadata, occlusion explanations |
| API / integration | pytest + FastAPI `TestClient` against a **temporary SQLite file per test session** (`tmp_path`), migrated with Alembic and seeded with a small deterministic seed | `backend/tests/api/` | Every endpoint in DECISIONS §2.3: status codes, validation (422), auth (401/403), conflicts (409), 404s, pagination limits, audit events written, idempotent alert generation |
| Contract | pytest | `backend/tests/contract/` | The live `app.openapi()` equals `docs/openapi.json`; no path or operationId matches the prohibited verbs list; every mutating route requires the persona header |
| Data quality | pytest | `backend/tests/unit/test_seed_quality.py` | DR-003 checks on the generated seed |
| Frontend component | vitest + @testing-library/react + jsdom + axe-core | `frontend/src/**/*.test.tsx` | Each page's loading, empty, error, and success states with mocked API; RiskBadge text and non-colour cue; DisclaimerBanner; review form validation; axe on rendered components |
| E2E | @playwright/test (Chromium) against `make run` (port 8000, freshly reset DB) | `frontend/e2e/` | Critical paths (§6) |
| Accessibility | axe-core (component + E2E) + manual keyboard checklist | `frontend/src/**`, `frontend/e2e/a11y.spec.ts`, §8 | NFR-002 |
| Performance | timing script | `backend/scripts/perf_check.py` (run with `uv run python scripts/perf_check.py`) | NFR-003 |
| Security | ruff `S` (bandit) rules, `uvx pip-audit`, `npm audit --omit=dev`, `backend/scripts/scan_secrets.py` | `make scan` | NFR-008, DR-007 |

### 2.1 Backend test fixtures
- `conftest.py` sets `DATABASE_URL=sqlite:///<tmp>/test.db`, `ARTIFACTS_DIR=<tmp>/artifacts`, `EXTERNAL_SIGNALS_MODE=fixture`, `DEMO_AS_OF_DATE=2026-09-30`, and `SEED=42`.
- A session-scoped fixture runs migrations, the seed, a **fast training configuration** (same code path, `n_estimators` reduced through a test-only setting recorded in the test), and scoring. Tests that check determinism use the full configuration.
- Network access is blocked in tests. The Open-Meteo provider is tested only with `httpx.MockTransport` (success, timeout, HTTP 500, malformed JSON).

### 2.2 Frontend test fixtures
- API calls are mocked at the `fetch` boundary with typed fixtures derived from `src/api/schema.d.ts` (generated from `docs/openapi.json`), so mock drift breaks type checking.
- `src/test/setup.ts` registers jest-dom matchers and an `expectNoAxeViolations(container)` helper that fails on any `serious` or `critical` axe result.

## 3. Entry and Exit Criteria

### Entry (per phase)
- Phase tasks in `Plan.md` have acceptance criteria and named test IDs.
- Contracts touched by the phase (`docs/openapi.json`, `backend/app/models.py`, `backend/app/schemas.py`, migrations) are owned by exactly one agent.
- `make setup` succeeds from the lockfiles.

### Exit (per phase)
- All tests in the phase's changed scope pass, along with the full affected regression suite.
- Lint, format, type checks, and build pass (`make lint format-check typecheck build`).
- No open Critical or High defect in the changed scope.
- Traceability rows for the phase are updated with test IDs and evidence.
- `make scan` has no new High or Critical findings (or each is recorded in `docs/BLOCKERS.md` with a justification).

### Release-candidate exit (Phase 9)
- `make verify` passes from a clean install (removed `.venv`, `node_modules`, and `backend/data/app.db`).
- Backend line coverage ≥ 80% (`pytest --cov=app --cov-fail-under=80`).
- 0 serious/critical axe violations on every route.
- E2E critical paths pass twice consecutively from reset.
- Every Must requirement is Verified in `docs/REQUIREMENTS_TRACEABILITY.md`.
- `docs/VERIFICATION_REPORT.md` records exact commands, versions, timestamps, and results.

## 4. Coverage Targets
| Area | Target | Command |
|---|---|---|
| Backend `app/` lines | ≥ 80% (gate) | `cd backend && uv run pytest --cov=app --cov-report=term-missing --cov-fail-under=80` |
| Backend `app/services` + `app/ml` | ≥ 85% (goal, not gate) | same report |
| Frontend | Every page has a test for each of loading/empty/error/success; coverage reported (`vitest --coverage`), no gate | `cd frontend && npm run test -- --coverage` |
| Endpoints | 100% of DECISIONS §2.3 endpoints have ≥ 1 API test | `tests/contract/test_endpoint_coverage.py` compares routes with tested paths |

## 5. ML Validity Tests (MLR-001…MLR-014)
| Test ID | Check | Requirement |
|---|---|---|
| T-ML-001 | Target equals `(actual − expected).days > DELAY_THRESHOLD_DAYS` and only completed shipments are labelled | MLR-001 |
| T-ML-002 | **Point-in-time:** for sampled shipments, recompute supplier history features using only shipments delivered before the order date and assert equality; mutating a *future* shipment's outcome does not change an earlier shipment's features | MLR-002 |
| T-ML-003 | No outcome columns (`actual_date`, `status`, `delay_days`, `is_delayed`) in the feature list | MLR-002 |
| T-ML-004 | Split ordering: max(train order_date) ≤ min(val) and max(val) ≤ min(test); proportions ≈ 60/20/20 (±2%); boundary dates are written to metadata | MLR-003 |
| T-ML-005 | Imputer and scaler statistics equal those computed on train rows only | MLR-003, MLR-005 |
| T-ML-006 | `evaluation_report.json` contains `baseline_dummy`, `baseline_supplier_history`, `logistic_regression`, `random_forest`, and `champion` | MLR-004, MLR-005 |
| T-ML-007 | Metric schema: precision, recall, f1, pr_auc, roc_auc, brier, confusion_matrix (2×2), calibration_bins (10), base_rate, threshold; values within [0,1] | MLR-006 |
| T-ML-008 | Threshold is chosen on validation (recomputing on validation gives the same value) and not recomputed on test | MLR-007 |
| T-ML-009 | Calibration: the report contains test Brier scores before and after calibration | MLR-008 |
| T-ML-010 | Occlusion explanations: top-5 factors are sorted by |Δp|; replacing all features with reference values gives Δ = 0 for that row | MLR-009 |
| T-ML-011 | Metadata fields complete (version format, seed, features, split dates, dataset sha256, library versions) | MLR-010 |
| T-ML-012 | **Determinism:** two training runs with seed 42 give identical reports apart from `trained_at` | MLR-011, NFR-009 |
| T-ML-013 | The report and `/api/model/evaluation` contain non-empty `limitations` that mention synthetic data | MLR-012, NFR-012 |
| T-ML-014 | Forecast: SES and naive MAE are present; alpha is chosen from the grid; an interval is present; fewer than 8 weeks gives the "insufficient history" result | MLR-013, FR-009 |
| T-ML-015 | Anomaly boundaries: 1.99 °C and 8.01 °C flagged; 2.0 and 8.0 not flagged; robust z 3.49 not flagged and 3.51 flagged; MAD = 0 handled without division by zero | MLR-014, FR-010 |

## 6. E2E Critical Paths (Playwright)
Run against a freshly reset database on `http://localhost:8000` (`make reset && make run`; Playwright `webServer` config).

| Test ID | Path | Assertions |
|---|---|---|
| T-E2E-001 | **Demo flow:** dashboard → top supplier (SUP-007) → explanation panel → linked alert → select persona `planner` → action `escalate`, owner `risk_manager`, note → save → audit history shows the change → switch persona to `risk_manager` → action `mitigate` with plan note → resolve | Disclaimer banner on every route visited; band text present (not colour only); the audit list contains actor `planner` then `risk_manager`; model version shown matches `/api/model/current` |
| T-E2E-002 | **Malformed CSV:** persona `demo_admin` → Data page → tick "data is synthetic / non-confidential" → upload `shipments_malformed_sample.csv` | Accepted/rejected counts shown; error table lists row, column, and message; "Download error report" link returns `text/csv` |
| T-E2E-003 | **Simulated outage:** persona `demo_admin` → turn on outage → Refresh signals | Status shows `degraded` with a "using fixtures" message; supplier detail still shows events; turn outage off → healthy |
| T-E2E-004 | **Model evaluation:** Model page values equal those in `/api/model/evaluation` | Champion PR-AUC and baseline PR-AUC match the API to the displayed precision |
| T-E2E-005 | **Accessibility sweep:** axe on every route in DECISIONS §2.1 page list | 0 serious/critical violations |

## 7. Planned Test IDs Mapped to Requirements

| Test ID | Area | Description | Requirements |
|---|---|---|---|
| T-UNIT-001 | Risk | Fusion: weighted sum of components equals the index within ±0.5; weights come from config | FR-006 |
| T-UNIT-002 | Risk | Band cut-offs (defaults 45/60/75 since 2026-10-29): 44.9→low, 45→medium, 59.9→medium, 60→high, 74.9→high, 75→critical; action mapping | FR-006, FR-014 |
| T-UNIT-003 | Anomaly | Cold-chain rule and robust-z boundaries (shares cases with T-ML-015) | FR-010, MLR-014 |
| T-UNIT-004 | Forecast | SES alpha selection, interval width, naive baseline | FR-009, MLR-013 |
| T-UNIT-005 | Network | Propagation: decay^(hops−1)·weight·risk, 2-hop max, cycles handled | FR-012 |
| T-UNIT-006 | CSV | Row validation: missing column, bad date, expected < order, unknown supplier, duplicate id, bad enum, negative quantity | FR-017, DR-004 |
| T-UNIT-007 | CSV | Injection escaping for cells starting with `= + - @ \t \r` | FR-017, NFR-008 |
| T-UNIT-008 | Security | Persona allow-list and role matrix (each role × each guarded action) | FR-021, FR-015, NFR-008 |
| T-UNIT-009 | Logging | JSON log fields (request_id, method, path, status, duration_ms); redaction of header values and CSV content | NFR-006 |
| T-UNIT-010 | Seed | DR-003 quality checks; demo scenario SUP-007 present; base rate 10–35% | DR-003, FR-018 |
| T-UNIT-011 | Seed | Same seed → identical dataset SHA-256 | NFR-009 |
| T-UNIT-012 | Signals | Fixture provider loads and validates `external_events.json`; every event is `fixture` and synthetic | FR-011, DR-005 |
| T-UNIT-013 | Signals | Open-Meteo provider with MockTransport: success, timeout, 500, malformed → fallback | FR-011, FR-025, NFR-004 |
| T-UNIT-014 | Alerts | Status transition table (valid/invalid); mitigate needs a note; resolving an escalated alert needs risk_manager | FR-015 |
| T-API-001 | Health | `/health` 200; `/ready` 200 when ready, 503 with reasons when the model is missing | FR-022, NFR-004 |
| T-API-002 | Meta | `/meta` returns as-of date, data mode `synthetic`, model version, signal status | FR-020, FR-022 |
| T-API-003 | Dashboard | Summary sections present; counts equal DB queries; 12-week trend = observed weekly delay rate + volume (no in-sample historical index) | FR-001 |
| T-API-004 | Suppliers | List search/filter/sort/pagination; page_size > 100 → 422 | FR-002 |
| T-API-005 | Suppliers | Detail payload sections; 404 unknown; trend endpoint | FR-003, FR-009 |
| T-API-006 | Shipments | List + detail; 404; only open shipments have an assessment; delivered shipments show outcome and no in-sample prediction | FR-004, FR-005 |
| T-API-007 | Scoring | Every supplier and open shipment has exactly one current assessment; re-score marks old ones non-current | FR-006 |
| T-API-008 | Scoring | Missing model artifact → scoring returns 503 | FR-006, NFR-004 |
| T-API-009 | Alerts | Generation idempotent across two re-scores (no duplicate open alerts); re-scoring never auto-closes or changes human-set action/status | FR-014, FR-015 |
| T-API-010 | Alerts | PATCH happy path; 409 stale version; 403 wrong role; 401 unknown persona; 422 invalid transition / mitigate without note | FR-015, FR-021 |
| T-API-011 | Alerts | Note add; notes listed in order | FR-015 |
| T-API-012 | Audit | Each mutating endpoint writes exactly one audit event with actor; metadata contains no raw CSV rows | FR-016, NFR-006 |
| T-API-013 | Audit | No PUT/PATCH/DELETE routes on audit | FR-016 |
| T-API-014 | Network | Nodes/edges/scores; labelled heuristic | FR-012 |
| T-API-015 | Anomalies | Filter by supplier/shipment/kind; SUP-007 has ≥ 1 temperature anomaly | FR-010 |
| T-API-016 | Signals | events/status/refresh; outage toggle (demo_admin only) → degraded + fallback | FR-011, NFR-004 |
| T-API-017 | Model | `/model/current` and `/model/evaluation`; 404/503 message when untrained | FR-007, FR-008 |
| T-API-018 | Imports | Missing or false `confirm_synthetic` → 422; valid sample accepted; malformed sample → row errors; errors.csv escaped; dry_run writes nothing; 413 too large; 415 wrong type; 422 header error; re-score after import | FR-017, DR-004 |
| T-API-019 | Imports | Template and sample downloads | FR-018 |
| T-API-020 | Admin | Reset by demo_admin succeeds; others 403; two resets → identical dashboard summary | FR-019, NFR-009 |
| T-API-021 | Provenance | All rows have `source`/`is_synthetic`; API payloads expose them | DR-001, FR-020 |
| T-API-022 | Schema | Migration from empty DB; constraint violations rejected (tier 4, severity 6, probability 1.2) | DR-002 |
| T-API-023 | Offline | All read endpoints work with the network blocked in fixture mode | NFR-011 |
| T-CON-001 | Contract | `app.openapi()` == `docs/openapi.json` | ADR-011 |
| T-CON-002 | Contract | No path or operationId matches `order|purchase|buy|pay|payment|switch|contract|cancel|deactivate|send` | FR-023 |
| T-CON-003 | Contract | Every mutating route declares the persona header dependency | FR-021, NFR-008 |
| T-CON-004 | Contract | Every DECISIONS §2.3 endpoint exists and has ≥ 1 API test | FR-001…FR-022 |
| T-FE-001 | Shell | Layout landmarks; DisclaimerBanner on every route; persona switcher with "not real authentication" text | FR-020, FR-021 |
| T-FE-002 | Dashboard | loading/empty/error/success; chart + table alternative | FR-001, NFR-002 |
| T-FE-003 | Suppliers | List states; filters; detail sections; 404 page | FR-002, FR-003 |
| T-FE-004 | Shipments | List + detail states; temperature band chart with table | FR-004, FR-005 |
| T-FE-005 | Explain | Top factors, probability with uncertainty text, model version, "index is not a probability" note | FR-013, NFR-012 |
| T-FE-006 | RiskBadge | Renders band text + icon/shape; never colour-only | NFR-002 |
| T-FE-007 | Review | Form validation (mitigate needs note), 409 conflict message, 403 message | FR-015 |
| T-FE-008 | Audit | History list states | FR-016, FR-024 |
| T-FE-009 | Network | Keyboard-selectable nodes; list alternative; "not a GNN" label | FR-012 |
| T-FE-010 | Model | Metrics table; limitations; empty state | FR-008 |
| T-FE-011 | Data | Upload states; row error table; degraded banner | FR-017, FR-011 |
| T-FE-012 | About | Limitations, provenance, prohibited actions listed | FR-020, FR-023 |
| T-E2E-001…005 | E2E | See §6 | FR-001…FR-023, NFR-002 |
| T-A11Y-001 | A11y | axe on every component test (serious/critical = 0) | NFR-002 |
| T-A11Y-002 | A11y | axe on every route in E2E (T-E2E-005) | NFR-002 |
| T-A11Y-003 | A11y | Manual keyboard checklist (§8) recorded in VERIFICATION_REPORT | NFR-002 |
| T-SEC-001 | Security | `ruff check --select S` clean (or justified `# noqa: S...` with a reason) | NFR-008 |
| T-SEC-002 | Security | `uvx pip-audit` (from `uv export`) — no High/Critical unaddressed | NFR-008 |
| T-SEC-003 | Security | `npm audit --omit=dev --audit-level=high` — no High/Critical in runtime deps | NFR-008 |
| T-SEC-004 | Security | `scan_secrets.py`: no keys/tokens/private keys/.env committed; `.env` git-ignored | NFR-008, DR-007 |
| T-SEC-005 | Security | Security headers present on API and static responses (CSP, nosniff, Referrer-Policy, X-Frame-Options) | NFR-008 |
| T-SEC-006 | Security | CORS: disallowed origin gets no `Access-Control-Allow-Origin` | NFR-008 |
| T-SEC-007 | Security | Upload limits (size/rows/type) and injection escaping (shares cases with T-API-018 / T-UNIT-007) | NFR-008, FR-017 |
| T-SEC-008 | Security | Model artifact loaded only from the resolved `ARTIFACTS_DIR`; path traversal in any filename parameter rejected | NFR-008 |
| T-SEC-009 | Security | Error responses contain no stack traces in non-dev mode | NFR-008 |
| T-PERF-001 | Perf | p95 < 300 ms for list/detail endpoints over 50 requests each on seed data | NFR-003 |
| T-PERF-002 | Perf | `make reset` wall time < 60 s | NFR-003, FR-019 |
| T-PERF-003 | Perf | Dashboard interactive < 2 s (Playwright timing on a warm server) | NFR-003 |

## 8. Manual Keyboard and Accessibility Checklist (T-A11Y-003)
1. Tab from the top of each page: a skip link appears first and jumps to `<main>`.
2. Every interactive element is reachable by Tab with a visible focus outline (≥ 2 px, contrast ≥ 3:1).
3. Nav, filters, sort controls, pagination, tabs, the persona switcher, and the review form all work by keyboard alone (Enter/Space; arrow keys for radio groups).
4. Network graph nodes are focusable; Enter selects one; the selection is announced in a live region; the list alternative is available.
5. Charts have an accessible name and a "View as table" alternative.
6. Risk band is conveyed by text plus an icon or shape, not colour alone.
7. Error messages are linked to fields (`aria-describedby`) and announced (`role="alert"`).
8. Zoom to 200%: no loss of content or horizontal scroll at a 1280 px viewport.

## 9. Defect Severity
| Severity | Definition | Examples | Phase gate |
|---|---|---|---|
| **Critical** | Data loss or corruption, security breach, an autonomous action surface, a fabricated or unlabelled metric, or the demo cannot run | Train/test leakage; a missing synthetic label on a metric; an endpoint that mutates without an audit event; a secret committed | Blocks phase |
| **High** | A Must requirement fails or is wrong, or an accessibility blocker | Review action not saved; 409 not handled; keyboard trap; axe serious violation; wrong band mapping | Blocks phase |
| **Medium** | A Should requirement fails, or degraded UX with a workaround | Sort order wrong on a secondary column; unclear empty-state text | Fix or record before RC |
| **Low** | Cosmetic | Alignment, typos | Backlog |

## 10. Bounded Repair Policy (master prompt §1.9 and §9)
For any failing test or check:
1. Capture the exact command, exit status, and the relevant error excerpt.
2. Diagnose the root cause before editing.
3. Apply the smallest focused fix; rerun the smallest failing test, then the affected suite.
4. At most **three** repair cycles per failure.
5. If it is still failing: mark the task Blocked in `Plan.md`, add a `docs/BLOCKERS.md` entry (evidence, attempts, workaround, affected task IDs), continue with independent work, and revisit at phase regression.
6. **Forbidden:** weakening or deleting assertions, blanket `skip`/`xfail`/`# type: ignore`/`eslint-disable` without a recorded reason, raising tolerances to make tests pass, or claiming a pass without command output.

## 11. Test Data Policy
- **Synthetic only.** All test data comes from the deterministic generator (`backend/app/seed/generator.py`, seed 42), `backend/data/fixtures/external_events.json`, or `backend/data/samples/*.csv`. All of it is labelled `synthetic`/`fixture`.
- No real supplier names, real people, emails, phone numbers, or confidential data. Supplier names are fictional and suffixed "(synthetic)".
- Tests never call external networks; live providers are tested with mock transports only.
- Test databases and artifacts live in pytest `tmp_path` and are never committed.

## 12. Truthfulness and Content Review Checklist (NFR-012)
Run at every UI-affecting phase gate and before the release candidate. Record the result in VERIFICATION_REPORT.
- [ ] No claim of real-world accuracy, savings, warning lead time, or business impact appears in the UI, README, docs, or demo script.
- [ ] Every metric shown is read from `artifacts/evaluation_report.json` (or generated by `make train`) and is labelled "measured on synthetic data".
- [ ] A global disclaimer banner is visible on every route; the About page lists limitations, provenance, and prohibited actions.
- [ ] Synthetic tags appear on supplier, shipment, and event records; external events show `fixture` vs `live`.
- [ ] The network page and docs say "graph propagation heuristic — not a GNN"; no LSTM/Transformer/NLP claims are made beyond "future work".
- [ ] The composite risk index is labelled as an index (0–100), not a probability; the probability is labelled "estimated probability of > 2-day delay".
- [ ] Uncertainty language is used ("estimated", "may", "likelihood"); never "will be delayed".
- [ ] Recommended actions are labelled "recommended — requires human review"; "mitigate" is described as a recorded plan only.
- [ ] If the champion does not beat the baseline, the UI and report say so plainly.
- [ ] Literature results (e.g. Kumar & Sharma ~99%) are never presented as this project's results.

## 13. Commands (target state; verified commands recorded in VERIFICATION_REPORT)
| Purpose | Command |
|---|---|
| Full regression | `make verify` |
| Backend tests | `make test-backend` (`cd backend && uv run pytest --cov=app --cov-fail-under=80`) |
| Frontend tests | `make test-frontend` (`cd frontend && npm run test`) |
| E2E | `make e2e` (`cd frontend && npx playwright test`) |
| Lint/format/types | `make lint format-check typecheck` |
| Contract | `make openapi` then `uv run pytest tests/contract` (must show no diff) |
| Security | `make scan` |
| Performance | `cd backend && uv run python scripts/perf_check.py` |
