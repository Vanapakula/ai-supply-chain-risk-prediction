# Decision Log and Architecture Decision Records

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Accepted (living document) |
| Owner | Shravani Vanapakula |
| Last updated | 2026-10-22 |

Each ADR records the context, the decision, the alternatives rejected, and the consequences. Section 2 holds the **canonical design brief**. It is the single source of truth for paths, entities, endpoints, and configuration names that the PRD, SDD, TSD, Plan, and code must all use.

## 1. ADRs

### ADR-001 — Use `~/Desktop/Captone/Web-App` as its own Git repository
- **Context:** `~/Web-App` does not exist. An empty `~/Desktop/Captone/Web-App` does. The only existing Git repository is rooted at the home directory, has no commits, and would capture personal files (`docs/REPOSITORY_AUDIT.md` §1).
- **Decision:** Run `git init -b main` inside `Web-App`. All work and any commits happen only in this nested repository. The home repository is never modified.
- **Alternatives rejected:** creating `~/Web-App` (this would ignore the folder the user prepared); committing to the home repo (privacy risk).
- **Consequences:** the home repo will show `Desktop/` as untracked, as it already did. Nothing is deleted.

### ADR-002 — Local-first stack: FastAPI + SQLite + React/Vite; no Docker
- **Context:** the repo is empty. Python 3.14.7, uv 0.12.5, Node 26.8.1, and npm 11.19.0 are installed; Docker is not. The demo must run offline and reproducibly on one Mac.
- **Decision:** the backend uses Python 3.14 with FastAPI, SQLAlchemy 2, Alembic, SQLite, Pydantic v2, and pydantic-settings, managed with `uv` and locked in `backend/uv.lock`. The frontend uses React 19, TypeScript, Vite, and React Router, managed with npm and locked in `frontend/package-lock.json`. In demo mode, FastAPI serves the built frontend from `frontend/dist`, so the demo runs on one port.
- **Alternatives rejected:** Next.js full-stack (it would put the ML in a second runtime); Django (heavier than the API needs); PostgreSQL via Docker (Docker is unavailable, and SQLite is enough for demo scale).
- **Consequences:** a single-writer database, which is fine for a single-user demo. This is not a production topology.

### ADR-003 — Prediction unit, target, and horizon
- **Decision:** the prediction unit is a **shipment**. The target `is_delayed = (actual_date − expected_date) > DELAY_THRESHOLD_DAYS` (default 2 days). Each shipment is scored **as of its order date**, so the horizon runs from the order date to the expected delivery date (median planned lead time is about 3 weeks in the seed data). Supplier-level risk comes from scoring a **reference order** (the supplier's modal transport mode and product, with its baseline planned lead time) as of the demo as-of date. Open shipments are scored with the same model.
- **Why:** this matches the reports' focus on supplier delivery delay ([9]) and gives a binary, imbalanced, time-ordered target where leakage can be controlled.

### ADR-004 — Classical ML with honest baselines
- **Decision:** two baselines and two candidate models are trained and evaluated:
  - `baseline_dummy`: `DummyClassifier(strategy="prior")`, which gives the base rate for every shipment.
  - `baseline_supplier_history`: a non-ML heuristic. The probability is the supplier's point-in-time historical delay rate, with Laplace smoothing.
  - `logistic_regression`: `class_weight="balanced"`, with median imputation and standard scaling inside a `Pipeline`.
  - `random_forest`: `class_weight="balanced_subsample"`, `n_estimators=300`, `min_samples_leaf=5`, `random_state=SEED`.
- The champion is the candidate with the higher validation PR-AUC. It is calibrated with sigmoid scaling on the validation slice. Its decision threshold maximises validation F1. **The test slice is used only once, for the final report.**
- **Alternatives rejected:** LightGBM/XGBoost (extra native dependencies for little gain at demo scale; `HistGradientBoosting` remains available if needed); LSTM/Transformer/GNN (no data volume to justify them, and building them only to satisfy buzzwords is explicitly out of scope).

### ADR-005 — Trend/forecast via exponential smoothing with a naive baseline
- **Decision:** weekly mean observed lead time per supplier, compared with the expected baseline lead time. Simple exponential smoothing (alpha chosen on history by one-step-ahead MAE) forecasts 4 weeks ahead, with an empirical ±1.96σ residual band. It is evaluated against a naive last-value forecast, by MAE on the last 8 weeks.
- **Why:** it is transparent and quick. The reports' LSTM/Transformer forecasters are recorded as future work, not claimed.

### ADR-006 — Anomaly detection via robust z-score plus a cold-chain rule
- **Decision:** temperature readings on cold-chain shipments are flagged if outside 2–8 °C **or** if |robust z| > 3.5, where robust z = 0.6745·(x − median)/MAD for that shipment's series. Per-shipment lead time is flagged if its robust z against the supplier's trailing 90-day history exceeds 3.5. Severity = min(1, |z|/7) or the excursion size, normalised.
- **Alternatives rejected:** IsolationForest (harder to explain; not needed for the demo).

### ADR-007 — Supplier network: graph propagation heuristic, **not a GNN**
- **Decision:** the network is a directed graph (tier-3 → tier-2 → tier-1 → "Our Company"). Two outputs:
  1. An ML feature `upstream_delay_rate_90d`: the maximum point-in-time 90-day delay rate among direct upstream suppliers.
  2. A displayed `network_score`: `max over upstream u within 2 hops of (decay^(hops−1) · edge_weight · own_risk(u))`, with `decay = 0.6`.
- The UI and docs say "graph propagation heuristic". A GNN is future work.

### ADR-008 — Demo identity: persona header, not real authentication
- **Decision:** there are four fixed demo personas (`planner`, `analyst`, `risk_manager`, `demo_admin`), chosen in the UI and sent as the `X-Demo-User` header. The backend checks the value against an allow-list and enforces a role matrix. Reset and outage simulation require `demo_admin`. Review actions require `planner`, `analyst`, or `risk_manager`; closing an escalated alert requires `risk_manager`.
- **Consequences:** this is clearly labelled "not production authentication". The identity is used only for authorisation checks in the demo and for audit attribution.

### ADR-009 — Composite risk index is separate from model probability
- **Decision:** the UI shows (a) the calibrated ML **probability of delay** and (b) a **composite risk index** (0–100). The index is a configurable weighted fusion of ML probability, anomaly, external, and network components. It is labelled as an index, not a probability. Bands and recommended actions derive from the index.
- **Defaults:** weights ML 0.55, anomaly 0.15, external 0.15, network 0.15. Band cut-offs: low < 45 ≤ medium < 60 ≤ high < 75 ≤ critical (tuned 2026-10-29; see decision log). Recommended action: low → `monitor` (no alert), medium → `flag`, high → `escalate`, critical → `mitigate`.

### ADR-010 — External signals: fixture-first adapter with optional live weather
- **Decision:** a `SignalProvider` protocol. `FixtureSignalProvider` (the default) reads `backend/data/fixtures/external_events.json`; every event is labelled `fixture` and `synthetic`. `OpenMeteoSignalProvider` is used only when `EXTERNAL_SIGNALS_MODE=live` and has a 3-second timeout. If it fails, or if a demo admin turns on "simulate outage", the system reports `degraded`, keeps the last good events, and falls back to fixtures. No social-media scraping.

### ADR-011 — Contract-first API types
- **Decision:** FastAPI generates the OpenAPI schema. `make openapi` writes `docs/openapi.json` (the checked contract). `frontend/src/api/schema.d.ts` is generated from it with `openapi-typescript`. A backend contract test fails if the live schema differs from `docs/openapi.json`.

### ADR-012 — Fixed demo as-of date for reproducibility
- **Decision:** `DEMO_AS_OF_DATE=2026-09-30`. The synthetic data covers 2025-04-01 to the as-of date, plus open shipments ordered in the 30 days before it. All "current", "recent", and "trailing" windows are measured from the as-of date, not from the wall clock, so the demo gives the same output every day.

### ADR-013 — CSV import: accept valid rows, reject invalid rows with a report
- **Decision:** `POST /api/imports/shipments` validates every row. Valid rows are inserted with `source='csv_import'`; invalid rows are rejected with row-level errors. The error report is downloadable as CSV, and cells starting with `= + - @` (or tab or carriage return) are escaped to prevent CSV injection. Limits: 1 MB and 5,000 rows. `?dry_run=true` validates without writing. After a non-dry-run import with at least one accepted row, the affected suppliers and shipments are re-scored.

### ADR-014 — Subagent use
- **Decision:** subagents are used only where write scopes do not overlap: separate documentation files in Phase 1, and the frontend tree vs. the backend tree in Phase 5+. The coordinator alone owns shared contracts (`docs/openapi.json`, `backend/app/models.py`, `backend/app/schemas.py`, migrations, lockfiles, `Plan.md`).

### ADR-015 — SQLite stays the default; PostgreSQL 17 is a verified optional target
- **Context (2026-10-29):** the owner asked to "install the suitable DB" and prove that datasets store without conflicts. The demo is single-user and offline (ADR-002), for which SQLite is the right default. PostgreSQL is the production-grade engine a real deployment would use.
- **Decision:** keep `sqlite:///./data/app.db` as the default. Make the code dialect-portable (no `sqlite_insert`, partial unique index declared for both dialects, dialect-aware connect args, `TRUNCATE … RESTART IDENTITY` on PostgreSQL resets). Add the `postgres` dependency group (`psycopg[binary]`) and `make test-postgres`, which runs the whole backend suite against a local PostgreSQL using template databases. PostgreSQL 17 was installed with Homebrew on the owner's machine for this.
- **Consequences:** both engines run the identical 159-test suite (migrations from empty, constraints, imports, resets, workflow). The app does not need PostgreSQL to run the demo.

## 2. Canonical Design Brief (source of truth for names)

### 2.1 Repository layout
```
Web-App/
├── README.md  Plan.md  Makefile  .gitignore  .env.example  .editorconfig
├── docs/                      # all planning + verification documents, openapi.json
├── backend/
│   ├── pyproject.toml  uv.lock  alembic.ini
│   ├── app/
│   │   ├── main.py            # app factory, routers, static frontend, middleware
│   │   ├── config.py          # Settings (pydantic-settings)
│   │   ├── db.py              # engine, SessionLocal, get_db
│   │   ├── models.py          # SQLAlchemy ORM (single source of schema truth)
│   │   ├── schemas.py         # Pydantic API models (single source of API truth)
│   │   ├── security.py        # personas, roles, require_role dependency
│   │   ├── logging_config.py  # JSON structured logs, request id
│   │   ├── api/               # routers: health, meta, dashboard, suppliers, shipments,
│   │   │                      #   alerts, audit, network, anomalies, signals, model, imports, admin
│   │   ├── services/          # risk.py, alerts.py, audit.py, csv_import.py, forecast.py,
│   │   │                      #   anomaly.py, network.py, scoring.py, signals/{base,fixture,openmeteo}.py
│   │   ├── ml/                # features.py, train.py, evaluate.py, registry.py, explain.py
│   │   └── seed/              # generator.py (deterministic synthetic data), loader.py
│   ├── migrations/            # Alembic env + versions
│   ├── data/fixtures/         # external_events.json
│   ├── data/samples/          # shipments_template.csv, shipments_valid_sample.csv, shipments_malformed_sample.csv
│   ├── artifacts/             # generated: model.joblib, model_metadata.json, evaluation_report.json (git-ignored)
│   ├── scripts/               # export_openapi.py, reset_demo.py, train.py, scan_secrets.py
│   └── tests/                 # unit/, api/, ml/, contract/
└── frontend/
    ├── package.json  package-lock.json  vite.config.ts  tsconfig*.json  eslint.config.js  playwright.config.ts
    ├── src/
    │   ├── main.tsx  App.tsx  routes.tsx
    │   ├── api/               # client.ts, schema.d.ts (generated), hooks.ts
    │   ├── components/        # Layout, DisclaimerBanner, RiskBadge, DataState, charts/, ExplainPanel, ...
    │   ├── pages/             # Dashboard, Suppliers, SupplierDetail, Shipments, ShipmentDetail,
    │   │                      #   Alerts, AlertDetail, Network, ModelEvaluation, DataImport, About
    │   └── test/              # setup.ts, unit/component tests (*.test.tsx)
    └── e2e/                   # Playwright critical-path specs
```

### 2.2 Entities (tables)
`suppliers`, `shipments`, `observations`, `external_events`, `supplier_relationships`, `risk_assessments`, `alerts`, `alert_notes`, `audit_events`, `model_versions`, `import_batches`. Every data row carries provenance (`source` ∈ {`synthetic_seed`, `fixture`, `csv_import`, `live_weather`} and/or `is_synthetic`).

### 2.3 API endpoints (prefix `/api`)
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | liveness |
| GET | `/ready` | readiness (DB reachable, model loaded) |
| GET | `/meta` | as-of date, data mode, model version, signal mode/status, personas |
| GET | `/dashboard/summary` | exposure KPIs, band distribution, recent alerts, weekly trend |
| GET | `/suppliers` | list (search, tier, band, sort, order, page, page_size) |
| GET | `/suppliers/{supplier_id}` | detail incl. current assessment + explanation |
| GET | `/suppliers/{supplier_id}/trend` | weekly lead-time observed vs expected + forecast |
| GET | `/shipments` | list (supplier_id, status, band, search, sort, order, page, page_size) |
| GET | `/shipments/{shipment_id}` | detail incl. assessment, observations, anomalies |
| GET | `/alerts` | list (status, action, band, owner, page, page_size) |
| GET | `/alerts/{alert_id}` | detail incl. assessment, notes, audit |
| PATCH | `/alerts/{alert_id}` | review: action/status/owner, requires `version` (optimistic lock) |
| POST | `/alerts/{alert_id}/notes` | add note |
| GET | `/audit` | audit events (entity_type, entity_id, actor, page) |
| GET | `/network` | nodes + edges + scores |
| GET | `/anomalies` | detected anomalies (supplier_id, shipment_id, kind) |
| GET | `/signals/events` | external events (region, since) |
| GET | `/signals/status` | provider mode, health, last refresh, fallback flag |
| POST | `/signals/refresh` | pull from provider (fallback on failure) |
| GET | `/model/current` | active model metadata |
| GET | `/model/evaluation` | evaluation report (champion vs baselines) |
| POST | `/imports/shipments` | CSV upload (multipart; `dry_run` query) |
| GET | `/imports/{batch_id}` | batch summary |
| GET | `/imports/{batch_id}/errors.csv` | downloadable row-error report |
| GET | `/imports/template.csv` | header template |
| POST | `/admin/reset` | reseed + retrain + rescore (demo_admin) |
| POST | `/admin/signals/outage` | toggle simulated external outage (demo_admin) |

There are deliberately **no** endpoints that place orders, switch suppliers, pay, or change contracts (FR-023).

### 2.4 Configuration (env vars; see `.env.example`)
`APP_ENV` (dev), `DATABASE_URL` (sqlite:///./data/app.db), `DEMO_AS_OF_DATE` (2026-09-30), `SEED` (42), `DELAY_THRESHOLD_DAYS` (2), `RISK_WEIGHTS` (`ml=0.55,anomaly=0.15,external=0.15,network=0.15`), `RISK_BAND_CUTOFFS` (`45,60,75`), `EXTERNAL_SIGNALS_MODE` (fixture|live, default fixture), `EXTERNAL_TIMEOUT_SECONDS` (3), `ARTIFACTS_DIR` (./artifacts), `CORS_ORIGINS` (http://localhost:5173), `LOG_LEVEL` (INFO), `MAX_UPLOAD_BYTES` (1048576), `MAX_UPLOAD_ROWS` (5000), `SERVE_FRONTEND` (true). No secrets are required; the live weather provider (Open-Meteo) needs no key.

### 2.5 Make targets
`setup`, `openapi`, `types`, `lint`, `format-check`, `typecheck`, `test`, `test-backend`, `test-frontend`, `e2e`, `build`, `migrate`, `seed`, `train`, `reset`, `run` (single port 8000), `dev` (backend 8000 + Vite 5173), `scan`, `verify` (full regression).

## 3. Running Decision Log
| Date | Decision | Reason | Ref |
|---|---|---|---|
| 2026-10-22 | Target folder is `~/Desktop/Captone/Web-App` with its own repo | Folder exists; home repo unsafe | ADR-001 |
| 2026-10-22 | No Docker | Not installed; not needed | ADR-002 |
| 2026-10-22 | LSTM/Transformer/NLP/GNN deferred | Out of scope per prompt §2; no data volume | ADR-004–007 |
| 2026-10-22 | Dashboard trend = observed weekly delay rate + volume, not historical mean risk index | Historical index would require in-sample scoring of training rows (leakage-looking, misleading) | PRD FR-001 |
| 2026-10-22 | Only open shipments receive assessments; delivered ones show outcome | Same reason; avoids presenting in-sample predictions | PRD FR-005 |
| 2026-10-22 | Open shipments: ML probability uses features as of order date (as trained); anomaly/external/network components use the as-of window | Keeps the model consistent with training while letting in-transit signals update the composite index | ADR-003, ADR-009 |
| 2026-10-22 | CSV upload requires `confirm_synthetic=true` form field | Privacy control: demo accepts only synthetic/non-confidential data (DR-007) | ADR-013 |
| 2026-10-22 | The system never auto-closes alerts; re-scoring only re-links the newest assessment | Humans own decisions | FR-014/015 |
| 2026-10-29 | Seed generator: supplier "trouble" episodes made more frequent (Poisson 0.9→1.6) and stronger (logit 0.9→1.4) | First training run showed supplier delivery history carried almost no signal (permutation importance ≈ 0), so the upstream/network story could not be learned. Change is to the documented simulation, not to the model. | `backend/app/seed/generator.py` docstring |
| 2026-10-29 | Default band cut-offs changed from 25/50/70 to 45/60/75 | With 25/50/70, 32 of 40 suppliers and 112 of 129 open shipments raised alerts (162 alerts) — an unusable queue. 45/60/75 yields 1 critical, 2 high, 15 medium suppliers and 5/19/29 critical/high/medium shipments. Still configurable via `RISK_BAND_CUTOFFS`. | ADR-009, TSD §3/§11, PRD §7 |
| 2026-10-29 | Overdue in-transit shipments get ML component = 1.0 with note "observed, not predicted" and no factors | Their outcome is already known on the as-of date; showing a model probability would be in-sample and misleading | TSD §11 |
| 2026-10-29 | Demo script step 4 reworded: the upstream-supplier evidence is read from screen rather than promised as "high-risk" | Rehearsal showed Harbor Polymer Works (the planted upstream) scores low (37.6) because no external events hit its region in the window; Onyx Components carries the upstream evidence instead. The seed was not re-tuned to force the story. | DEMO_SCRIPT §step 4 |
| 2026-10-29 | Release candidate declared after `make verify` run 3 passed, clean install, and demo rehearsal | All 58 requirements Verified; 4 defects fixed in-gate (BLOCKERS D-01…D-04) | VERIFICATION_REPORT |
| 2026-10-29 | Three independent code reviews (backend, frontend, integration) run; 2 High + 9 Medium backend, 3 High + 8 Medium frontend, 1 High integration findings fixed | Hardening pass requested by the owner; see BLOCKERS D-08…D-20 | `docs/SECURITY_FINDINGS.md`, `backend/tests/api/test_review_fixes.py` |
| 2026-10-29 | Label-knowable date made label-independent (`expected + threshold + 1`) | Review M6: the previous rule let on-time rows enter training earlier than late rows (biasing base rates down) | TSD §9.1 |
| 2026-10-29 | Dataset packs + `dataset_info` provenance table; active dataset drives the as-of date | Owner asked for loadable datasets; public DataCo (CC BY 4.0) converter added, USAID source offline | TSD §17, `datasets/README.md` |
| 2026-10-29 | Model artifact SHA-256 and training threshold recorded in `model_versions.metadata` and checked before unpickling | Threat model claimed this control; it was missing (review M5/M7) | `app/ml/registry.py` |
| 2026-11-10 | The `/network` page and its nav link were removed at the owner's request; the network score remains a component of the composite index, upstream/downstream lists stay on the supplier page, and `GET /api/network` is kept (tested by T-API-014) | Owner decision for the presentation; the score and its evidence are still visible where a decision is made (supplier page, alert) | PRD FR-012, SDD §routes, TSD §UI, DEMO_SCRIPT step 4, `frontend/src/App.tsx` |
