# Verification Report — Release Candidate

| Field | Value |
|---|---|
| Version | 1.0 (release candidate) |
| Date | 2026-10-29, 20:18–20:35 PDT |
| Machine | macOS (Darwin 24.5.0, Apple Silicon); Python 3.14.7; uv 0.12.5; Node 26.8.1; npm 11.19.0 |
| Repository | `~/Desktop/Captone/Web-App` (own git repository on `main`; **nothing committed** — every file is untracked pending the owner's review) |
| Data | 100 % synthetic (seed 42, as-of date 2026-09-30). No real supplier, shipment or personal data anywhere. |

Every claim below is backed by a command that was actually run on this machine and its printed result. Nothing is reported that was not executed.

## 1. Full regression gate — `make verify`
Run three times. The first two runs found defects (recorded in `docs/BLOCKERS.md` D-01…D-03); the third run passed every gate.

| Run | Started | Result |
|---|---|---|
| 1 | 20:18:57 | **fail** at `test-backend` — 12 API tests returned 500 (SQLAlchemy 2.1 deprecation raised as error). Fixed `app/views.py::supplier_names`. |
| 2 | 20:19:51 | **fail** at `scan` — 7 × `S101` (assert in application code). Replaced with explicit guards. |
| 3 | 20:20:xx–20:21:51 | **pass** — `verify: all gates passed`, exit 0 |
| 4 | 20:33–20:35:29 | **pass** after the plan audit closed two gaps (error boundary + SPA-serving tests): `133 passed` backend, `34 passed` frontend, `18 passed` E2E, scans clean, exit 0 |

Gate-by-gate evidence from run 3 (log lines quoted):

| Gate | Command (via Makefile) | Evidence |
|---|---|---|
| Format | `ruff format --check app scripts tests migrations/env.py` | `62 files already formatted` |
| Lint (backend) | `ruff check app scripts tests` | `All checks passed!` |
| Lint (frontend) | `npm run lint` (ESLint 9 + typescript-eslint + react-hooks + jsx-a11y) | exit 0 |
| Types (backend) | `mypy app` (strict) | `Success: no issues found in 40 source files` |
| Types (frontend) | `tsc --noEmit` (app + node configs) | exit 0 |
| Backend tests | `pytest --cov=app --cov-fail-under=80` | `129 passed`; total coverage **97 %** (gate 80 %) |
| Frontend unit tests | `vitest run` (jsdom, Testing Library, axe-core) | `Test Files 3 passed (3)`, `Tests 33 passed (33)` |
| Contract | `tests/contract/test_openapi.py` | included in the 129 (schema == `docs/openapi.json`; no prohibited operations; every `/api` route checks the persona header) |
| Production build | `tsc -b && vite build` | `✓ built in 468ms`; main JS bundle ≈ 122 KB gzip (budget 400 KB) |
| E2E | `playwright test` (Chromium, fresh reset on :8765) | `18 passed (18.6s)` — includes per-page axe scans (12 pages, 0 serious/critical), keyboard checks, 375 px layout |
| Secret scan | `python -m scripts.scan_secrets` | `scan_secrets: 0 finding(s) in 141 files` |
| Dependency audit (Python) | `uv export --locked --no-dev` → `uvx pip-audit --strict` | `No known vulnerabilities found` |
| Dependency audit (npm) | `npm audit --omit=dev --audit-level=high` | `found 0 vulnerabilities` |
| SAST rules | `ruff check app --select S` | `All checks passed!` |

## 1a. Plan-completeness audit (2026-10-29, after the first commit)
A script parsed all 179 tasks in `Plan.md` and checked each task's "paths allowed to create/modify" and "tests to add" against the repository. Result: 179/179 marked Done; most mismatches were naming differences (the plan named one file per endpoint and one test file per topic; the code groups them — e.g. `api/entities.py`, `tests/api/test_mutations.py`). Three real gaps were found and closed: no React error boundary (TASK-P7-04), no test that FastAPI serves the built SPA (TASK-P8-01, T-API-024), and no `docs/SECURITY_FINDINGS.md` (gate tasks `*-94`, TASK-P7-06). Every planned path and test ID in `Plan.md` was then rewritten to the file that actually holds the work (175 replacements), so the plan and the repo agree.

## 2. Clean install from lockfiles (TASK-P9-01)
Installed into a fresh, throw-away location so the running environment was not disturbed:
- `UV_PROJECT_ENVIRONMENT=<tmp>/venv uv sync --locked` → resolved and installed; `python -c "import app.main"` → `backend imports OK`.
- `npm ci` on a copy of `package.json` + `package-lock.json` → 308 packages installed, exit 0 (npm printed a non-blocking `install-scripts` advisory).

## 3. Migration from empty database and seed (TASK-P9-02)
- `tests/contract/test_openapi.py::test_migration_matches_models` runs `alembic upgrade head` on an empty SQLite file and asserts every ORM table and column exists (pass).
- `tests/api/test_mutations.py::test_t_api_022_constraints_enforced` proves CHECK constraints reject tier 4, severity 6, probability 1.2 and expected < order date (pass).
- `uv run python -m scripts.reset_demo` (20:23): 40 suppliers, 3,485 shipments, 4,645 observations, 64 events, 169 current assessments, 71 alerts, model `v20260930-557cfccd`, `duration_seconds: 1.2` (wall 4.0 s incl. interpreter start). The same model version was produced on every reset today (determinism).

## 4. Model and baseline results (copied from `backend/artifacts/evaluation_report.json`)
Measured on the **synthetic** test slice only. Prediction unit: shipment. Target: delivered > 2 days after the expected date (or still undelivered past that point). Split: time-ordered by order date, 60/20/20 with an embargo on the label-known date. Seed 42. Dataset SHA-256 prefix `557cfccd675a07b5`.

| Slice | Dates | Rows | Positives |
|---|---|---|---|
| Train | 2025-04-01 → 2026-02-06 | 1,886 | 644 |
| Validation | 2026-02-11 → 2026-05-15 | 568 | 174 |
| Test | 2026-05-20 → 2026-09-25 | 669 | 208 (base rate 0.311) |

| Model | Role | PR-AUC | ROC-AUC | Brier | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|
| baseline_dummy (prior) | baseline | 0.311 | 0.500 | 0.215 | 0.311 | 1.000 | 0.474 |
| baseline_supplier_history | baseline | 0.358 | 0.578 | 0.220 | 0.363 | 0.370 | 0.367 |
| logistic_regression | candidate | 0.431 | 0.628 | 0.246 | 0.352 | 0.769 | 0.483 |
| random_forest | candidate | 0.442 | 0.619 | 0.221 | 0.356 | 0.721 | 0.477 |
| **champion_calibrated** (logistic regression + sigmoid) | champion | **0.431** | 0.628 | **0.209** | 0.335 | 0.837 | 0.478 |

- Champion selection used **validation** PR-AUC (logistic regression won there); the test slice was used once. Random Forest's test PR-AUC is slightly higher — this is reported, not hidden, and does not change the pre-registered selection rule.
- Threshold 0.26 (max-F1 on validation). Calibration reduced Brier from 0.246 to 0.209. Confusion matrix (test): TP 174, FN 34, FP 346, TN 115 — the model is tuned towards recall, so it raises many false alarms; this is why a human reviews every alert.
- Grouped permutation importance (validation): transport_mode 0.149, planned_lead_time_days 0.050, supplier_delay_rate_90d 0.041, supplier_tier 0.011, is_cold_chain 0.009.
- Forecast backtest (40 suppliers, last 8 weeks): simple exponential smoothing MAE **7.77 days** vs naive last-value **8.29 days** in aggregate. For the demo supplier individually the naive baseline wins (8.96 vs 9.90) — shown as-is on its page.
- Libraries: scikit-learn 1.9.1, numpy 2.5.4, pandas 3.0.6.

These numbers describe the demo generator. They are not claims about real suppliers.

## 5. Performance (NFR-003, `python -m scripts.perf_check`)
| Check | Budget | Measured |
|---|---|---|
| Reset (seed + train + score) | < 60 s | 1.19 s |
| Worst p95 over 9 list/detail endpoints × 50 requests | < 300 ms | 83.2 ms (`/api/suppliers/SUP-007`) |
| Dashboard p95 | — | 60.5 ms |
| Frontend JS bundle | < 400 KB gzip | ≈ 122 KB |

## 6. Demo rehearsal from reset (TASK-P9-06; 20:23–20:34, built-in browser, single-port mode)
Server: `uvicorn app.main:app` serving the built SPA (port 8001 because 8000 was busy on this machine).

| Step | Result |
|---|---|
| 1 Reset | `scripts.reset_demo` → 71 alerts, model v20260930-557cfccd |
| 2 Dashboard | disclaimer banner, persona switcher ("not real authentication"), KPIs (71 open alerts; 3 critical/high suppliers; 19 % of 129 open shipments high/critical), band charts with shape + colour + data table |
| 3 Top supplier | Northwind Components (SUP-007), critical, index 76.9 |
| 4 Trend / anomaly / event / network | trend chart with forecast and backtest; reefer readings 9.6–11.4 °C flagged; port-congestion fixture event severity 4; upstream suppliers listed with weights |
| 5 Score & explanation | probability 82 % with "estimate, not a guarantee"; index 76.9 "not a probability"; horizon; components with weights; top 5 factors; evidence; model version + trained timestamp; limitations |
| 6 Model vs baseline | Model page values equal the report (also asserted by E2E T-E2E-002) |
| 7 Human review | as planner: escalate, owner risk manager, in review, note → saved (version 2). As risk manager: mitigate + resolved with plan note → saved. Viewer saw no form; planner's status options correctly excluded resolve/dismiss once escalated |
| 8 Audit | `alert.created` (system) → `alert.updated` + `alert.note_added` (planner) → `alert.updated` + `alert.note_added` (risk_manager), with before/after values |
| 9 Malformed CSV | exercised through the real UI by E2E T-E2E-003 (1 accepted / 6 rejected; row errors shown; error CSV escapes `=1+2`). The built-in browser has no file-picker, so this step was not repeated by hand |
| 10 Outage | demo admin toggled outage → banner "External signals degraded — using offline fixtures", status `degraded`, fallback active; all pages kept working; toggled off → banner gone |
| 11 Limitations | About page: provenance, index ≠ probability, heuristic ≠ GNN, prohibited actions, literature results ≠ this project's results |

One finding from the rehearsal (D-04): the planted upstream supplier scores *low*, so the demo script no longer promises a "high-risk" upstream supplier; it reads the evidence from the screen.

## 7. Accessibility
- Automated: axe-core in 33 unit tests (components) and in 12 page scans under Playwright — 0 serious/critical violations.
- Manual keyboard smoke (E2E T-A11Y-002): skip link focuses main; network nodes are tabbable and selectable with Enter/Space.
- Risk is never conveyed by colour alone (text label + shape ○ ◐ ▲ ◆).
- Not done: a manual screen-reader pass; colour contrast is verified only by axe in Chromium (jsdom cannot compute colours).

## 8. Security and privacy
- Secret scan: 0 findings; `.env` is git-ignored; `.env.example` holds no secrets (none are needed).
- Dependency audits: 0 known vulnerabilities (Python runtime set and npm runtime set).
- Controls tested: persona allow-list + role matrix (401/403), optimistic locking (409), upload limits (413/415/422), CSV-injection escaping, CSP/nosniff/X-Frame-Options/Referrer-Policy headers, restrictive CORS, no stack traces in error bodies, model artifact loaded only from `ARTIFACTS_DIR`.
- Not production-grade: persona header is not authentication; SQLite single-user; no TLS; no rate limiting (THREAT_MODEL out-of-scope list).

## 9. ML validity controls (tested)
Point-in-time features reproduce exactly from a "world as known on the order date" (T-ML-002); no outcome columns in features (T-ML-003); time split with embargo and no date overlap (T-ML-004); preprocessing fitted on train only (T-ML-005); threshold chosen on validation (T-ML-008); two runs give byte-identical reports apart from the timestamp (T-ML-012).

## 10. Known limitations and remaining risks
1. Synthetic data only; the generator's delay process is documented in `app/seed/generator.py` and the model partly learns it. Nothing transfers to real suppliers.
2. Precision is low by design of the threshold rule (recall-oriented); 346 false positives in the test slice. A real deployment would tune the operating point with users.
3. The live weather adapter was tested only with mocked HTTP; live events are wall-clock dated and would not change scores under the fixed as-of date.
4. No drift monitoring. No multi-user concurrency beyond optimistic locking.
5. The `.venv`, `node_modules`, `frontend/dist`, `backend/data/*.db` and `backend/artifacts*/` folders are generated and git-ignored; `backend/data/e2e.db` and `backend/artifacts-e2e/` are left by the E2E run.
6. Two one-time, documented tuning choices (seed trouble intensity; band cut-offs 45/60/75) were made after seeing the first results — recorded in `docs/DECISIONS.md` so they are not mistaken for pre-registered settings.

## 11. Git state
`git status --short` lists every top-level item as untracked (`.editorconfig`, `.env.example`, `.gitignore`, `Makefile`, `Plan.md`, `README.md`, `backend/`, `docs/`, `frontend/`). No commits have been made; the owner decides what to commit. Source size (excluding generated code and dependencies): ≈ 33,000 lines across Python, TypeScript, CSS, Markdown and JSON, of which `Plan.md` is ≈ 4,350.

## 11. Hardening pass — database verification on PostgreSQL 17 (2026-10-29, 20:5x–21:00 PDT)
- Installed `postgresql@17` with Homebrew (17.11); the server needs `LC_ALL=en_US.UTF-8` to start on this Mac (otherwise "postmaster became multithreaded during startup").
- Made the code dialect-portable (no `sqlite_insert`, partial unique index declared for both dialects in the model **and** migration 0001, dialect-aware connect args, `TRUNCATE … RESTART IDENTITY CASCADE` on reset) and added the `postgres` dependency group (`psycopg[binary] 3.3.6`).
- `make test-postgres` (template-database strategy in `backend/tests/conftest.py`): **159 passed**, exit 0 — the identical suite that passes on SQLite, including migrations from an empty database, CHECK constraints, CSV imports, dataset-pack loads, resets (now deterministic ids on PostgreSQL too), the review workflow and the optimistic-lock test.
- SQLite remains the default engine for the demo (ADR-015).

## 12. Hardening pass — reviews, fixes, E2E (2026-10-29, 20:38–21:22 PDT)
**Reviews.** Three independent read-only reviews (backend; frontend; frontend↔backend integration, which probed a throwaway server with curl). Findings: backend 2 High / 9 Medium / 7 Low; frontend 3 High / 8 Medium / 13 Low; integration 1 High / 4 Medium / 8 Low; plus dead-code lists. Every finding was fixed or, for documentation drift, the document was corrected (`docs/BLOCKERS.md` D-08…D-20, `docs/SECURITY_FINDINGS.md`).

**Dead code.** `vulture`, `ruff` (F401/F841/ARG/ERA) and `knip` were run. Backend: unused constants, handlers, fields, duplicated helpers removed. Frontend: unused exports/types/props removed, persona and band lists centralised (`src/domain.ts`), shared components moved to `components/`; `npx knip@5` exits 0.

**Final regression (`make verify`, run 5, 21:20:42–21:21:34, exit 0):**

| Gate | Evidence |
|---|---|
| Format / lint / types | `69 files already formatted`; ruff `All checks passed!`; mypy `Success: no issues found in 41 source files`; ESLint + tsc exit 0 |
| Backend tests | `159 passed` (was 133; +13 review-fix regressions, +13 dataset-pack tests), coverage 95.8 % |
| Frontend unit tests | `Test Files 6 passed (6)`, `Tests 76 passed (76)` (was 34) |
| Build | `✓ built in 587ms`; JS 126.5 KB gzip |
| E2E (Playwright, Chromium, fresh reset) | `20 passed (24.6s)` across `browse.spec.ts` (10), `a11y-responsive.spec.ts` (5), `data.spec.ts` (3), `demo-flow.spec.ts` (2): every route, list filters/sort/paging with keyboard focus retention, supplier and shipment detail sections, full review as planner then risk manager plus Add note and audit, viewer/admin read-only, network keyboard navigation, model numbers = evaluation report, CSV malformed/valid (dry run), outage on/off, audit filters, About provenance, 404 and bad-id pages, 375 px on all routes, axe on every route with details opened, deep-link reload. Mutating specs reset the DB in `afterAll`; the suite also passes in reverse order. |
| Scans | `scan_secrets: 0 finding(s) in 186 files`; pip-audit `No known vulnerabilities found`; npm audit `found 0 vulnerabilities`; ruff S rules clean |
| PostgreSQL | `make test-postgres`: `159 passed` (§11) |


### 12a. Real public data: DataCo pack (2026-10-29, 21:03 PDT)
- Downloaded `DataCoSupplyChainDataset.csv` (95,910,149 bytes, SHA-256 `fa6d022ed437155e…`) from the Mendeley record (CC BY 4.0) with the owner's approval; converted with `scripts/convert_dataco.py` in 3.3 s: 38 lanes, 180,519 shipments, 0 rows skipped; pack validated.
- `scripts.load_dataset ../datasets/dataco` (load + train + score): 22.8 s wall. Split 102,525 / 33,556 / 34,713 rows; test base rate 0.0766 (late = > 2 days beyond scheduled).
- Test metrics: champion (calibrated logistic regression) PR-AUC 0.3891, ROC-AUC 0.9356, Brier 0.0466; Random Forest PR-AUC 0.3924; dummy 0.0766; supplier-history baseline 0.0739. Permutation importance is dominated by `transport_mode` (0.3026), a known property of this dataset (shipping class largely determines lateness).
- App state after load: `data_mode=dataset_pack`, banner "Public dataset: DataCo Smart Supply Chain (co…", as-of 2018-02-06; supplier bands {'low': 38, 'medium': 0, 'high': 0, 'critical': 0}; open shipments 0; alerts 0 (every order in the file is delivered or cancelled by the as-of date, so there is nothing open to alert on — expected for a historical dataset).
- `make reset` afterwards restores the synthetic seed.

**Update (21:1x PDT) — per-pack delay threshold.** The first DataCo load used the app's default "late = > 2 days", under which DataCo's integer-day shipping classes make lateness nearly deterministic and every lane's standard-shipping reference order scored ≈ 0 (verified: mean predicted probability 0.000 for road/air rows, 0.40 for rail, matching observed rates). Dataset packs can now set `delay_threshold_days` in their manifest (migration 0003; `effective_settings` applies it; the model records and checks it). The DataCo pack uses 0 ("late = any delay", the source's own `Late_delivery_risk` definition). Reloaded: model `v20180206-7347ae20`, test base rate 0.573, champion PR-AUC 0.8367 (ROC-AUC 0.7464, Brier 0.1879), dummy 0.573, supplier-history baseline 0.5672; supplier bands {'low': 38, 'medium': 0, 'high': 0, 'critical': 0}; top lane APPAREL-AFRICA index 22.5 (low). Still no alerts: the historical file has no open orders at its as-of date.

### 12b. Restart and browser walkthrough (21:23–21:27 PDT)
- Stopped all app servers (none were running), restarted PostgreSQL 17 (`pg_ctl restart`), `make reset` → synthetic seed, 71 alerts, model `v20260930-62abc021`, 1.58 s. Started the app fresh on port 8000 (single-port mode, serving the rebuilt frontend). `/api/health`, `/api/ready`, `/api/meta` → 200; CSP and `X-Request-ID` headers present.
- Walked every route in the built-in browser: `/` (KPIs, band charts with data tables, 12-week observed trend, top-5, recent alerts), `/suppliers?band=critical` (filter → Northwind only), `/suppliers/SUP-007` (critical 77.7, probability 83 % with caveat, components as 0–1 scores, factors in percentage points, evidence, trend, anomalies, events, upstream, alerts), `/shipments?status=in_transit&band=critical` (overdue flags), `/shipments/SHP-03331` (medium 54.4, temperature chart), `/alerts` (tabs/filters), `/network` (keyboard instructions, tiered graph, list alternative), `/model` (numbers below), `/data` (signal status, dataset card "Synthetic seed (seed 42)", samples, persona-gated import/reset), `/audit` (filters, newest first), `/about` (provenance from `meta.dataset`), `/alerts/abc` (not-found page), `/no-such-page` (404). Browser console: no errors.
- **Model after the label-knowable fix (D-15)** — synthetic seed 42, test slice 672 rows, base rate 0.3155: champion (calibrated logistic regression) PR-AUC 0.4486, ROC-AUC 0.6331, Brier 0.209, recall 0.7783, precision 0.3511; Random Forest PR-AUC 0.4542; supplier-history baseline 0.3694; dummy 0.3155. These supersede the §4 table (model `v20260930-62abc021` replaces `v20260930-557cfccd`); the selection rule is unchanged.
- The app was left running at http://localhost:8000 for the owner.

## 13. Network page removal (2026-11-10)
Owner request: hide the `/network` page. Removed the route, the nav link, `pages/Network.tsx`, its CSS and the `api.network` client entry; the network score stays in the composite index, the upstream/downstream lists stay on the supplier page, and `GET /api/network` is unchanged (still covered by T-API-014). Docs updated: PRD FR-012, SDD routes, TSD UI table, traceability, demo script step 4, test strategy, DECISIONS.

| Gate | Evidence |
|---|---|
| Frontend typecheck / lint | `tsc` and `eslint .` exit 0 |
| Frontend unit tests | `Test Files 6 passed (6)`, `Tests 74 passed (74)` (was 76; the two Network keyboard tests were removed with the page) |
| Build | `✓ built in 473ms`; JS 124.0 KB gzip (was 126.5), CSS 3.55 KB gzip |
| E2E (Playwright, Chromium, fresh reset on :8765) | run 1: 19 failed at browser launch (Chromium cache empty after restart) → `playwright install chromium`; run 2: 18 passed, 1 intermittent (shipments cold-chain read, D-21); run 3: 18 passed, 1 intermittent (suppliers sort, D-21); run 4: **19 passed (20.5s)**. Suite now 19 tests (was 20; the Network keyboard test was removed with the page). Served bundle contains no `/network` route or nav label; `Upstream network (heuristic)` component label still present. |
| Backend | not changed, not rerun (last recorded: 159 passed) |
| Scans | not rerun (no dependency changes) |
