# Technical Specification Document

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Approved for implementation; §6 OpenAPI is authoritative once generated |
| Owner | Shravani Vanapakula (prepared by Claude Code, technical-designer role) |
| Last updated | 2026-10-22 |
| Depends on | `docs/PRD.md`, `docs/SDD.md`, `docs/DECISIONS.md` |

## 1. Repository Layout
The exact layout is in DECISIONS §2.1. Additional file-level contracts:

| Path | Contract |
|---|---|
| `backend/app/models.py` | All ORM tables; the only place table definitions live |
| `backend/app/schemas.py` | All Pydantic request/response models; the only place API shapes live |
| `backend/app/constants.py` | Enums and reference lists: regions (code, name, country, lat, lon), categories, transport modes, statuses, bands, actions, personas |
| `backend/migrations/versions/0001_initial.py` | Initial schema |
| `backend/data/fixtures/external_events.json` | External event fixture (DR-005) |
| `backend/data/samples/*.csv` | CSV template and samples (FR-018) |
| `docs/openapi.json` | Checked API contract (ADR-011) |
| `frontend/src/api/schema.d.ts` | Generated from `docs/openapi.json`; never hand-edited |

## 2. Runtime and Toolchain (verified 2026-10-22)
| Tool | Version | Pin mechanism |
|---|---|---|
| Python | 3.14.7 | `backend/.python-version`, `requires-python = ">=3.14,<3.15"` |
| uv | 0.12.5 | documented; `uv.lock` |
| Node.js | 26.8.1 | `frontend/.nvmrc`, `engines.node >=26` |
| npm | 11.19.0 | `package-lock.json` |
| Key Python libs | FastAPI 0.159.x, SQLAlchemy 2.1.x, Alembic 1.20.x, Pydantic 2.14.x, scikit-learn 1.9.x, pandas 3.0.x, numpy 2.5.x | `uv.lock` |
| Key JS libs | React 19.3, React Router 7.18, Vite 8.3, Vitest 5.0, Playwright 1.64, axe-core 4.14 | `package-lock.json` |

Exact resolved versions are recorded in `docs/VERIFICATION_REPORT.md` after installation.

## 3. Environment Variables
All are optional and have safe defaults. **No secrets are required.** `.env` is git-ignored; `.env.example` is committed.

| Variable | Default | Purpose | Notes |
|---|---|---|---|
| `APP_ENV` | `dev` | `dev` / `test` / `demo` | `test` disables request logging noise |
| `DATABASE_URL` | `sqlite:///./data/app.db` | SQLAlchemy URL, relative to `backend/` | Tests use a temp file |
| `DEMO_AS_OF_DATE` | `2026-09-30` | Fixed "today" for all windows (ADR-012) | ISO date |
| `SEED` | `42` | RNG seed for data and models | int |
| `DELAY_THRESHOLD_DAYS` | `2` | Target definition (MLR-001) | int ≥ 0 |
| `RISK_WEIGHTS` | `ml=0.55,anomaly=0.15,external=0.15,network=0.15` | Fusion weights (ADR-009) | Must sum to 1 ± 1e-6, each ≥ 0; startup fails otherwise |
| `RISK_BAND_CUTOFFS` | `45,60,75` | Index cut-offs low/medium/high/critical | Strictly increasing within (0,100) |
| `EXTERNAL_SIGNALS_MODE` | `fixture` | `fixture` or `live` | live = Open-Meteo |
| `EXTERNAL_TIMEOUT_SECONDS` | `3` | Live provider timeout | float > 0 |
| `OPEN_METEO_BASE_URL` | `https://api.open-meteo.com/v1/forecast` | Live provider URL | Only used in live mode |
| `ARTIFACTS_DIR` | `./artifacts` | Model + reports | Relative to `backend/`; the artifact's SHA-256 and training threshold are recorded in `model_versions.metadata` and checked before loading |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Dev-server origins | Comma list; never `*` |
| `LOG_LEVEL` | `INFO` | Logging level | |
| `MAX_UPLOAD_BYTES` | `1048576` | CSV size limit | |
| `MAX_UPLOAD_ROWS` | `5000` | CSV row limit | |
| `SERVE_FRONTEND` | `true` | Serve `../frontend/dist` at `/` | If dist is missing, `/` returns a JSON hint |
| `ANOMALY_Z_THRESHOLD` | `3.5` | Robust z threshold (MLR-014) | |
| `COLD_CHAIN_MIN_C` / `COLD_CHAIN_MAX_C` | `2` / `8` | Cold-chain band | |

## 4. Domain Types and Invariants
- **Enums** (`constants.py`):
  - `Tier` 1–3.
  - `Criticality` low | medium | high.
  - `TransportMode` sea | air | road | rail.
  - `ShipmentStatus` in_transit | delivered | cancelled.
  - `EventType` weather | port_congestion | labor_action | geopolitical | infrastructure.
  - `Band` low | medium | high | critical.
  - `RecommendedAction` monitor | flag | escalate | mitigate.
  - `ReviewAction` flag | escalate | mitigate.
  - `AlertStatus` open | in_review | resolved | dismissed.
  - `EntityType` supplier | shipment.
  - `Persona` planner | analyst | risk_manager | demo_admin (plus implicit `viewer`).
  - `Source` synthetic_seed | fixture | csv_import | live_weather.
- **Regions:** `CN-E` East China (Shanghai), `CN-S` South China (Shenzhen), `VN-N` Northern Vietnam (Hai Phong), `IN-W` Western India (Mumbai), `DE-N` Northern Germany (Hamburg), `MX-N` Northern Mexico (Monterrey), `US-W` US West Coast (Los Angeles), `US-G` US Gulf Coast (Houston). Each region has lat/lon for the live adapter.
- **Invariants:**
  - `expected_date ≥ order_date`.
  - `actual_date` is null ⇔ status ∈ {in_transit, cancelled}.
  - If `actual_date` is set, then `actual_date ≥ order_date`.
  - `probability ∈ [0,1]`, `risk_index ∈ [0,100]`.
  - Each entity has at most one `is_current` assessment.
  - Each entity has at most one alert with status ∈ {open, in_review}.
  - `alerts.version` increments on every update.
  - Audit events are append-only.
  - A supplier relationship has `source ≠ target`, and `weight ∈ (0,1]`.

## 5. Database Schema (SQLite via SQLAlchemy 2; migration `0001_initial`)
Types: `TEXT`, `INTEGER`, `REAL`, `BOOLEAN`, `DATE`, `DATETIME` (UTC, naive ISO), `JSON` (SQLite JSON text).

### suppliers
| Column | Type | Constraints |
|---|---|---|
| id | TEXT | PK, pattern `SUP-\d{3}` (seed) |
| name | TEXT | NOT NULL, ≤ 120 |
| tier | INTEGER | NOT NULL, CHECK 1–3 |
| country | TEXT | NOT NULL |
| region | TEXT | NOT NULL (region code) |
| category | TEXT | NOT NULL |
| criticality | TEXT | NOT NULL, CHECK enum |
| baseline_lead_time_days | INTEGER | NOT NULL, CHECK > 0 |
| source | TEXT | NOT NULL, CHECK enum |
| is_synthetic | BOOLEAN | NOT NULL |
| created_at | DATETIME | NOT NULL |

Indexes: `ix_suppliers_tier`, `ix_suppliers_region`.

### shipments
| Column | Type | Constraints |
|---|---|---|
| id | TEXT | PK |
| supplier_id | TEXT | FK suppliers.id, NOT NULL |
| origin_region | TEXT | NOT NULL |
| destination | TEXT | NOT NULL, ≤ 80 |
| product_category | TEXT | NOT NULL |
| transport_mode | TEXT | NOT NULL, CHECK enum |
| order_date | DATE | NOT NULL |
| expected_date | DATE | NOT NULL, CHECK ≥ order_date |
| actual_date | DATE | NULL |
| status | TEXT | NOT NULL, CHECK enum |
| quantity | INTEGER | NOT NULL, CHECK > 0 |
| is_cold_chain | BOOLEAN | NOT NULL |
| source | TEXT | NOT NULL |
| is_synthetic | BOOLEAN | NOT NULL |
| import_batch_id | TEXT | NULL, FK import_batches.id |

Indexes: `ix_shipments_supplier_id`, `ix_shipments_status`, `ix_shipments_order_date`.

### observations
`id` INTEGER PK; `shipment_id` TEXT FK NULL; `supplier_id` TEXT FK NOT NULL; `observed_at` DATETIME NOT NULL; `metric` TEXT CHECK ∈ {temperature_c}; `value` REAL NOT NULL; `source` TEXT; `is_synthetic` BOOLEAN. Index `(shipment_id, observed_at)`.

### external_events
`id` TEXT PK; `event_date` DATE NOT NULL; `end_date` DATE NULL (CHECK ≥ event_date); `region` TEXT NOT NULL; `event_type` TEXT CHECK enum; `severity` INTEGER CHECK 1–5; `title` TEXT ≤ 160; `description` TEXT ≤ 1000; `source_label` TEXT NOT NULL; `source` TEXT CHECK ∈ {fixture, live_weather}; `is_synthetic` BOOLEAN; `fetched_at` DATETIME. Index `(region, event_date)`.

### supplier_relationships
`id` INTEGER PK; `source_supplier_id` TEXT FK; `target_supplier_id` TEXT FK; `relation_type` TEXT CHECK ∈ {supplies_component, supplies_material, logistics_partner}; `weight` REAL CHECK 0 < w ≤ 1; `source` TEXT; `is_synthetic` BOOLEAN. UNIQUE(source, target); CHECK source ≠ target. Tier-1 suppliers implicitly supply the virtual node `OUR-CO` ("Our Company"), which is not stored as a supplier.

### risk_assessments
`id` INTEGER PK; `entity_type` TEXT CHECK; `entity_id` TEXT NOT NULL; `supplier_id` TEXT FK NOT NULL; `assessed_at` DATETIME; `as_of_date` DATE; `horizon_days` INTEGER; `horizon_label` TEXT; `probability` REAL CHECK 0–1; `risk_index` REAL CHECK 0–100; `band` TEXT CHECK; `recommended_action` TEXT CHECK; `model_version` TEXT NOT NULL; `components` JSON; `factors` JSON; `evidence` JSON; `is_current` BOOLEAN. Indexes `(entity_type, entity_id, is_current)`, `(band)`.

### alerts
`id` INTEGER PK; `entity_type`; `entity_id`; `supplier_id` FK; `assessment_id` FK risk_assessments.id; `title` TEXT; `band`; `risk_index` REAL; `recommended_action`; `action` TEXT NULL CHECK ∈ ReviewAction; `status` TEXT CHECK; `owner` TEXT NULL CHECK ∈ {planner, analyst, risk_manager}; `created_at`; `updated_at`; `version` INTEGER NOT NULL DEFAULT 1. Partial UNIQUE index `uq_alerts_open_entity` on `(entity_type, entity_id)` WHERE status IN ('open','in_review').

### alert_notes
`id` INTEGER PK; `alert_id` FK NOT NULL; `author` TEXT NOT NULL; `body` TEXT NOT NULL (1–2000 chars); `created_at`.

### audit_events
`id` INTEGER PK; `occurred_at` DATETIME; `actor` TEXT NOT NULL (`system` for automated); `action` TEXT NOT NULL (dot-namespaced); `entity_type` TEXT; `entity_id` TEXT; `details` JSON (allow-listed keys only); `request_id` TEXT NULL. Index `(entity_type, entity_id)`. No update/delete code paths exist.

### model_versions
`version` TEXT PK; `model_type` TEXT; `trained_at` DATETIME; `seed` INTEGER; `is_active` BOOLEAN; `artifact_path` TEXT; `metadata` JSON.

### import_batches
`id` TEXT PK (uuid4 hex); `filename` TEXT (sanitised basename ≤ 120); `uploaded_at`; `actor`; `dry_run` BOOLEAN; `status` TEXT ∈ {completed, rejected}; `total_rows`; `accepted_rows`; `rejected_rows`; `errors` JSON (≤ 1000 entries kept).

**Migration and seed strategy:** `make migrate` runs `alembic upgrade head`. `make seed` runs `python -m scripts.reset_demo --no-train`. `make reset` runs the full reset (ADR-012/FR-019): delete rows in FK-safe order, insert seed, load the fixture, train, score, create alerts, and write the `demo.reset` audit event. Seeding never changes the schema.

## 6. API Contract
- **Base path:** `/api`. JSON UTF-8.
- **Auth:** the `X-Demo-User` header (ADR-008). Absent → `viewer`. Unknown value → 401 `{"code":"unknown_persona"}`.
- **Correlation:** every response carries `X-Request-ID` (echoed from the request when it matches `^[A-Za-z0-9-]{1,64}$`, otherwise generated).
- **Error envelope** (all 4xx/5xx): `{"detail": str, "code": str, "request_id": str, "errors"?: [{"loc": [..], "msg": str, "type": str}]}`.
- **Pagination:** query `page` (≥ 1, default 1) and `page_size` (1–100, default 25) → `{"items": [...], "total": int, "page": int, "page_size": int}`.
- **Sorting:** `sort` (an allow-listed field) and `order` (asc | desc). Unknown values → 422.

| # | Method & path | Auth | Request | 200 response (schema) | Errors |
|---|---|---|---|---|---|
| 1 | GET `/health` | none | — | `Health {status:"ok", version}` | — |
| 2 | GET `/ready` | none | — | `Readiness {ready: bool, checks: {database, model, signals}}` | 503 same body when not ready |
| 3 | GET `/meta` | any | — | `Meta {app_name, as_of_date, data_mode:"synthetic", disclaimer, model: ModelSummary\|null, signals: SignalStatus, personas: [PersonaInfo], weights, band_cutoffs, delay_threshold_days}` | — |
| 4 | GET `/dashboard/summary` | any | — | `DashboardSummary {as_of_date, supplier_bands: BandCounts, shipment_bands: BandCounts, open_alerts, open_alerts_by_action, high_exposure_share, open_shipments, top_suppliers: [SupplierListItem ≤5], recent_alerts: [AlertListItem ≤5], weekly_trend: [WeeklyTrendPoint 12], model: ModelSummary\|null}` | — |
| 5 | GET `/suppliers` | any | `search?` (≤ 60), `tier?`, `band?`, `sort` ∈ {risk_index, name, on_time_rate_90d, tier} (default risk_index), `order` (default desc), page, page_size | `Page[SupplierListItem {id, name, tier, region, region_name, country, category, criticality, is_synthetic, on_time_rate_90d, shipments_90d, open_shipments, risk_index, band, probability, recommended_action, open_alert_id}]` | 422 |
| 6 | GET `/suppliers/{supplier_id}` | any | — | `SupplierDetail {supplier: SupplierListItem fields + baseline_lead_time_days, assessment: Assessment\|null, upstream: [NetworkNeighbor], downstream: [NetworkNeighbor], recent_shipments: [ShipmentListItem ≤10], anomalies: [Anomaly], events: [ExternalEvent], alerts: [AlertListItem]}` | 404 `supplier_not_found` |
| 7 | GET `/suppliers/{supplier_id}/trend` | any | `weeks` (12–78, default 26) | `SupplierTrend {supplier_id, points: [TrendPoint {week_start, observed_mean_lead_time, expected_lead_time, delivered, delay_rate}], forecast: [ForecastPoint {week_start, forecast, lower, upper}], evaluation: ForecastEval\|null, message\|null}` | 404 |
| 8 | GET `/shipments` | any | `supplier_id?`, `status?`, `band?`, `search?`, `cold_chain?`, `sort` ∈ {risk_index, order_date, expected_date, id} (default order_date), `order`, page, page_size | `Page[ShipmentListItem {id, supplier_id, supplier_name, origin_region, destination, product_category, transport_mode, order_date, expected_date, actual_date, status, delay_days, is_delayed, is_overdue, is_cold_chain, quantity, source, is_synthetic, risk_index, band, probability}]` | 422 |
| 9 | GET `/shipments/{shipment_id}` | any | — | `ShipmentDetail {shipment: ShipmentListItem, assessment: Assessment\|null, assessment_note\|null, observations: [Observation {observed_at, metric, value}], anomalies: [Anomaly], events: [ExternalEvent], alerts: [AlertListItem]}` | 404 `shipment_not_found` |
| 10 | GET `/alerts` | any | `status?` (repeatable), `action?`, `band?`, `owner?`, `entity_type?`, `sort` ∈ {risk_index, updated_at, created_at} (default risk_index), `order`, page, page_size | `Page[AlertListItem {id, entity_type, entity_id, supplier_id, supplier_name, title, band, risk_index, recommended_action, action, status, owner, created_at, updated_at, version}]` | 422 |
| 11 | GET `/alerts/{alert_id}` | any | — | `AlertDetail {alert: AlertListItem, assessment: Assessment, notes: [Note], audit: [AuditEvent], allowed_transitions: [AlertStatus], allowed_actions: [ReviewAction]}` (allowed_* computed for the caller's persona) | 404 `alert_not_found` |
| 12 | PATCH `/alerts/{alert_id}` | planner, analyst, risk_manager | `AlertUpdate {version: int (required), action?: ReviewAction, status?: AlertStatus, owner?: Persona\|null, note?: str (1–2000)}` — at least one of action/status/owner/note | `AlertDetail` | 401/403 `forbidden`, 404, 409 `version_conflict` (body includes `current_version`), 422 `invalid_transition` / `note_required` / `no_changes` |
| 13 | POST `/alerts/{alert_id}/notes` | planner, analyst, risk_manager | `NoteCreate {body: str 1–2000}` | 201 `Note {id, author, body, created_at}` | 403, 404, 422 |
| 14 | GET `/audit` | any | `entity_type?`, `entity_id?`, `actor?`, `action_prefix?`, page, page_size | `Page[AuditEvent {id, occurred_at, actor, action, entity_type, entity_id, details, request_id}]` (newest first) | 422 |
| 15 | GET `/network` | any | — | `NetworkGraph {nodes: [NetworkNode {id, label, tier (0 = Our Company), region, band\|null, risk_index\|null, network_score\|null, is_synthetic}], edges: [NetworkEdge {source, target, relation_type, weight}], method: "graph propagation heuristic (not a GNN)", decay}` | — |
| 16 | GET `/anomalies` | any | `supplier_id?`, `shipment_id?`, `kind?` ∈ {temperature, lead_time}, `days` (1–365, default 90) | `[Anomaly {id, kind, supplier_id, shipment_id, observed_at, value, expected_low, expected_high, score, severity, rule, description}]` | 422 |
| 17 | GET `/signals/events` | any | `region?`, `since?` (date), `limit` (≤ 200) | `[ExternalEvent {id, event_date, end_date, region, region_name, event_type, severity, title, description, source_label, source, is_synthetic}]` | 422 |
| 18 | GET `/signals/status` | any | — | `SignalStatus {mode, provider, status: "healthy"\|"degraded", fallback_active, simulated_outage, last_refresh_at, last_error\|null, event_count}` | — |
| 19 | POST `/signals/refresh` | any persona except viewer | — | `SignalRefreshResult {status: SignalStatus, fetched, upserted}` | 403 |
| 20 | GET `/model/current` | any | — | `ModelSummary {version, model_type, trained_at, seed, threshold, features: [str], split: SplitInfo, calibrated: bool}` | 404 `model_not_trained` (scoring paths use 503 for the same condition) |
| 21 | GET `/model/evaluation` | any | — | `EvaluationReport` (§10.4) | 404 `evaluation_not_available` |
| 22 | POST `/imports/shipments` | analyst, demo_admin | multipart: `file` (.csv), `confirm_synthetic` = "true"; query `dry_run` (bool) | `ImportResult {batch_id, filename, dry_run, status, total_rows, accepted_rows, rejected_rows, errors: [RowError ≤ 200], errors_truncated: bool, rescored: bool}` | 403, 413 `file_too_large`, 415 `unsupported_file_type`, 422 `missing_columns` / `confirmation_required` / `empty_file` / `too_many_rows` |
| 23 | GET `/imports/{batch_id}` | any | — | `ImportResult` | 404 |
| 24 | GET `/imports/{batch_id}/errors.csv` | any | — | `text/csv` attachment, columns `row,column,value,message` (escaped) | 404 |
| 25 | GET `/imports/template.csv` | any | — | `text/csv` header + 1 synthetic example row | — |
| 26 | GET `/imports/samples/{name}` | any | name ∈ {valid, malformed} | `text/csv` | 422 (name is an enum path parameter) |
| 27 | POST `/admin/reset` | demo_admin | — | `ResetResult {as_of_date, suppliers, shipments, observations, events, assessments, alerts, model_version, duration_seconds}` | 403, 500 `reset_failed` |
| 28 | POST `/admin/signals/outage` | demo_admin | `{enabled: bool}` | `SignalStatus` | 403 |

**Shared schemas.**
- `Assessment {id, entity_type, entity_id, assessed_at, as_of_date, horizon_days, horizon_label, probability, probability_note, observed_late, risk_index, band, recommended_action, model_version, model_trained_at, components: {ml, anomaly, external, network} (0–1), weights, factors: [Factor {feature, label, display_value, contribution, direction: "increases"|"decreases"}], evidence: [Evidence {kind: event|anomaly|upstream|history, ref_id, summary, occurred_at?}], limitations: [str]}`.
- `BandCounts {low, medium, high, critical}`.
- `WeeklyTrendPoint {week_start, delivered, delayed, delay_rate}`.
- `NetworkNeighbor {id, name, tier, band, risk_index, relation_type, weight}`.

**Idempotency and concurrency.**
- PATCH is guarded by `version`: the same version applied twice → the second call gets 409.
- POST `/signals/refresh` upserts by event id, so it is idempotent.
- `/admin/reset` is idempotent by construction (deterministic).
- POST notes is not idempotent; the client disables the submit button while the request is in flight.

**Alert transitions** (`allowed_transitions`):
- open → in_review | resolved | dismissed.
- in_review → open | resolved | dismissed.
- resolved | dismissed → open (risk_manager only).
- Resolving or dismissing an alert whose `action = escalate` requires risk_manager.
- Dismissing a high/critical alert requires a `note`.
- Setting `action = mitigate` requires a `note` (the human-written plan) and persona planner or risk_manager.
- Every successful PATCH that changes a field writes exactly one `alert.updated` audit event with `details = {changes: {field: [before, after]}, recommended_action}`; a note (alone or alongside) writes `alert.note_added`. Reopening a closed alert while another alert for the same entity is open/in review → 409 `active_alert_exists`. Optimistic locking is enforced in the database (`WHERE version = …`), not only in Python.

**Prohibited operations (FR-023):** the contract test fails if any path or operationId contains: `order`, `purchase`, `switch`, `payment`, `pay`, `contract`, `deactivate`, `send`, `email`, `notify-supplier`. The words are checked as path segments and operationId tokens, so `order` inside the query parameter name `order` does not count.

**OpenAPI generation:** `make openapi` runs `uv run python -m scripts.export_openapi > ../docs/openapi.json` with sorted keys. `tests/contract/test_openapi.py` compares `app.openapi()` with the file. `make types` runs `npx openapi-typescript ../docs/openapi.json -o src/api/schema.d.ts`.

## 7. UI Routes and Component Contracts
| Route | Page | Data | Key components |
|---|---|---|---|
| `/` | Dashboard | `/dashboard/summary`, `/meta` | `KpiTile`, `BandDistributionChart` (+ table), `TrendChart` (+ table), `RiskBadge`, `AlertTable` |
| `/suppliers` | Supplier registry | `/suppliers` | `FilterBar`, `SortableTable`, `Pagination`, `RiskBadge` |
| `/suppliers/:id` | Supplier detail | `/suppliers/{id}`, `/suppliers/{id}/trend` | `ExplainPanel`, `LeadTimeChart`, `AnomalyList`, `EventList`, `NeighborList`, `ShipmentTable` |
| `/shipments` | Shipment list | `/shipments` | as registry |
| `/shipments/:id` | Shipment detail | `/shipments/{id}` | `TemperatureChart` (2–8 °C band), `ExplainPanel` |
| `/alerts` | Alert queue | `/alerts` | status tabs, `AlertTable` |
| `/alerts/:id` | Alert review | `/alerts/{id}`, PATCH, POST notes | `ReviewForm` (action radio group, status select, owner select, note textarea), `NoteList`, `AuditTimeline`, `ExplainPanel` |
| `/network` | Supplier network | `/network` | `NetworkGraph` (SVG, tiered columns, focusable nodes), `NodeDetails`, text list alternative |
| `/model` | Model evaluation | `/model/evaluation` | `MetricsTable`, `ConfusionMatrix`, `CalibrationTable`, `LimitationsList` |
| `/data` | Data & signals | `/signals/*`, `/imports/*`, `/admin/*` | `CsvUploadForm`, `ImportResultTable`, `SignalStatusCard`, `ResetCard` |
| `/audit` | Audit log | `/audit` | `AuditTable` with filters |
| `/about` | About & limitations | `/meta` | static content |
| `*` | Not found | — | link home |

**Component contracts.**
- `RiskBadge({band, index?})` renders the text label plus a distinct icon/shape per band (○ low, ◐ medium, ▲ high, ◆ critical) and a colour; it has an `aria-label`.
- `DataState({loading, error, empty, onRetry, children})` is the single loading/empty/error wrapper.
- Every chart takes `title` and `description` and renders `<figure>` with `<figcaption>` and a `<details>` "View data table".
- `PersonaContext` holds the persona and persists it to `localStorage` (try/catch). `apiFetch` adds `X-Demo-User`.
- A global `DisclaimerBanner` is shown on every route. A `SignalStatusBanner` is shown when `status = degraded`.

## 8. CSV Import Specification
- **Header** (exact names, any order, case-sensitive): `shipment_id, supplier_id, origin_region, destination, product_category, transport_mode, order_date, expected_date, actual_date, status, quantity, is_cold_chain`. An optional `data_label` column is accepted and ignored. Other unknown columns are ignored and reported once as a warning error with row 0. A file the CSV parser cannot read → 422 `malformed_csv`.
- **File-level checks:**
  - extension `.csv` (else 415);
  - size ≤ `MAX_UPLOAD_BYTES` (else 413);
  - UTF-8, BOM allowed (else 415 `invalid_encoding`);
  - at least 1 data row (else 422 `empty_file`);
  - at most `MAX_UPLOAD_ROWS` rows (else 422 `too_many_rows`);
  - all required columns present (else 422 `missing_columns` listing them);
  - `confirm_synthetic` must be `true` (else 422).
- **Row rules** (row numbers are 1-based data rows; the header is row 0):

| Column | Rule |
|---|---|
| shipment_id | required; `^[A-Z0-9][A-Z0-9-]{2,31}$`; unique within the file; not already in the DB |
| supplier_id | required; must exist |
| origin_region | required; a region code |
| destination | required; 1–80 printable chars |
| product_category | required; an allowed category |
| transport_mode | required; enum |
| order_date | required; ISO `YYYY-MM-DD`; ≤ as-of date |
| expected_date | required; ISO; ≥ order_date |
| actual_date | optional; ISO; ≥ order_date; ≤ as-of date |
| status | required; enum; `delivered` ⇒ actual_date required; `in_transit`/`cancelled` ⇒ actual_date empty |
| quantity | required; integer 1–1,000,000 |
| is_cold_chain | required; one of true/false/1/0/yes/no (case-insensitive) |

- **Error object:** `{row, column, value (truncated to 60 chars), message}`. A row with any error is rejected as a whole. Accepted rows are inserted in a single transaction with `source='csv_import'`, `is_synthetic=true` (the user attested to this via `confirm_synthetic`), and `import_batch_id`.
- **Error report CSV:** any value beginning with `=`, `+`, `-`, `@`, tab, or CR is prefixed with `'`.
- **After import:** if not a dry run and `accepted_rows > 0`, the system re-scores all suppliers and open shipments (FR-006) and upserts alerts (FR-014).

## 9. Feature Engineering (MLR-001/002)
All features for shipment *x* (supplier *s*, order date *d*) use only rows known at *d*. "Completed by *d*" means `actual_date < d`.

| Feature | Definition |
|---|---|
| `planned_lead_time_days` | expected_date − order_date |
| `lead_time_ratio` | planned_lead_time_days / supplier.baseline_lead_time_days |
| `supplier_tier` | tier (1–3) |
| `supplier_criticality` | low = 0, medium = 1, high = 2 |
| `supplier_delay_rate_90d` | (delayed + 1) / (n + 2) over *s*'s shipments completed by *d* with actual_date ≥ d − 90 (Laplace smoothing) |
| `supplier_shipments_90d` | n above |
| `supplier_mean_delay_days_90d` | mean max(0, actual − expected) over the same set (0 if n = 0) |
| `supplier_open_orders` | *s*'s shipments with order_date < d and (actual_date ≥ d or actual_date null) |
| `upstream_delay_rate_90d` | max over direct upstream suppliers of their `supplier_delay_rate_90d` at *d* (0 if there are none) |
| `upstream_count` | number of direct upstream suppliers |
| `region_event_severity_14d` | max severity of events in `origin_region` with event_date ∈ [d − 14, d] or active on *d* (event_date ≤ d ≤ end_date); 0 if none |
| `region_event_count_30d` | number of events with event_date ∈ [d − 30, d] |
| `mode_sea`, `mode_air`, `mode_road`, `mode_rail` | one-hot |
| `is_cold_chain` | 0/1 |
| `log_quantity` | ln(1 + quantity) |
| `order_month_sin`, `order_month_cos` | cyclical month |

- **Excluded:** actual_date, status, delay_days, and any observation or event after *d*.
- **Leakage test:** for a sampled shipment, recompute its features after deleting all rows dated > *d*; the features must be identical.
- **Reference order** (supplier-level score, ADR-003): order date = as-of; transport mode = *s*'s modal mode; is_cold_chain = modal; quantity = median; planned lead time = baseline_lead_time_days.

### 9.1 Label availability and split embargo (added 2026-10-29)
- **Right-censoring control:** a non-cancelled shipment is labelled only when `expected_date + DELAY_THRESHOLD_DAYS + 1 ≤ as-of`; the label is then taken from `actual_date` if delivered, else late. Open shipments still inside their window are never labelled.
- **Label-knowable date (label-independent):** `expected_date + threshold + 1` for every shipment — the first day on which either outcome is certain. A shipment is labelled only once that date has passed, and the same date drives the split embargo (changed 2026-10-29 after review: using `actual_date` for on-time shipments made on-time rows visible earlier than late ones).
- **Embargo:** a training row is used only if its label-known date is before the validation start; a validation row only if known before the test start. This prevents training on outcomes that would not yet have been visible.
- **Overdue open shipments** are not scored by the model (their outcome is already observed). Their ML component is 1.0 with the note "observed, not predicted" and no factors.

## 10. Model Training, Inference, and Reporting
### 10.1 Training contract (`app/ml/train.py::train_and_register(session, settings) -> TrainResult`)
1. Load completed shipments (status = delivered, actual_date ≤ as-of), ordered by (order_date, id).
2. Build features (§9) and the label.
3. Split by order-date quantile: train = first 60%, val = next 20%, test = last 20%. Boundaries are row indices aligned to date boundaries, so no date spans two slices.
4. Fit `baseline_dummy`, `baseline_supplier_history` (its score is `supplier_delay_rate_90d` itself), `logistic_regression` (SimpleImputer(median) → StandardScaler → LogisticRegression(class_weight="balanced", max_iter=2000, random_state=SEED)), and `random_forest` (SimpleImputer → RandomForestClassifier(n_estimators=300, min_samples_leaf=5, class_weight="balanced_subsample", random_state=SEED, n_jobs=1)).
5. Champion = argmax val PR-AUC among the candidates (ties → logistic regression, the simpler model).
6. Calibrate: `CalibratedClassifierCV(FrozenEstimator(champion), method="sigmoid")` fit on val.
7. Threshold = argmax F1 on val over the calibrated probabilities (grid 0.05–0.95, step 0.01).
8. Evaluate all models on test (baselines use the same threshold rule, applied to their own val scores).
9. Write `artifacts/model.joblib`, `artifacts/model_metadata.json`, and `artifacts/evaluation_report.json`; insert the `model_versions` row and set it active; deactivate the others.

### 10.2 Version
`v{as_of:%Y%m%d}-{sha256(dataset_csv_bytes + seed + feature_list)[:8]}`.

### 10.3 Inference contract (`app/ml/registry.py::load_active_model() -> LoadedModel`)
`LoadedModel` exposes `predict_proba(features_df) -> np.ndarray` (calibrated), `version`, `trained_at`, `threshold`, `feature_names`, and `reference_values` (train medians, for occlusion). If the artifact is missing or the version does not match the DB → `ModelNotAvailable` → HTTP 503 `model_not_trained`.

### 10.4 `evaluation_report.json` schema
```json
{
  "model_version": "...", "generated_at": "...", "seed": 42, "data_label": "synthetic",
  "target": "...", "prediction_unit": "shipment", "horizon": "...",
  "split": {"train": {"start","end","rows","positives"}, "validation": {...}, "test": {...}},
  "features": ["..."], "champion": "random_forest|logistic_regression", "threshold": 0.0,
  "models": {"<name>": {"role": "baseline|candidate|champion", "pr_auc", "roc_auc", "brier", "precision", "recall", "f1", "accuracy", "confusion_matrix": {"tn","fp","fn","tp"}, "val_pr_auc"}},
  "calibration": {"before": [{"bin_low","bin_high","mean_predicted","observed_rate","count"}], "after": [...]},
  "global_importance": [{"feature","label","importance","std"}],
  "forecast": {"method": "simple exponential smoothing", "baseline": "naive last value", "holdout_weeks": 8, "ses_mae", "naive_mae", "suppliers_evaluated"},
  "limitations": ["..."]
}
```
All floats are rounded to 4 decimals. Keys are sorted. `generated_at` is the only non-deterministic field.

### 10.5 Deterministic seeds
numpy `default_rng(SEED)` for data. `random_state=SEED` for every sklearn estimator. `n_jobs=1`.

## 11. Risk Fusion, Thresholds, Explainability
- **Components** (all 0–1):
  - `ml` = calibrated probability.
  - `anomaly` = max severity of any anomaly (temperature or lead time) attributed to the entity in the last 30 days to as-of; for shipments only anomalies from the last 14 days count (as built; earlier text described a 14-day temperature window).
  - `external` = max severity / 5 of events in the entity's region with event_date ≤ as-of and (end_date ≥ as-of − 14 or event_date ≥ as-of − 14).
  - `network` = max over upstream *u* within 2 hops of decay^(hops−1) · weight(path) · own(u), where own(u) = (0.55·ml_u + 0.15·anomaly_u + 0.15·external_u)/0.85, decay = 0.6, and weight(path) is the product of edge weights. For shipments, the supplier's network component is used.
- **Index** = round(100 · Σ wᵢ·componentᵢ, 1).
- **Band:** low < c1 ≤ medium < c2 ≤ high < c3 ≤ critical (c = 45, 60, 75).
- **Recommended action:** low → monitor, medium → flag, high → escalate, critical → mitigate.
- **Horizon:** shipment → `horizon_days = expected_date − order_date`, label "by expected delivery {expected_date}". Supplier → baseline lead time, label "next order (~N days)".
- **Factors:** occlusion on the ML features (MLR-009). Each feature (one-hot modes as one group) is replaced by its reference value; contribution = p(original) − p(occluded). Top 5 by |contribution|, with direction "increases" or "decreases". Display labels and formatted values come from `ml/explain.py::FEATURE_LABELS`.
- **Evidence:** events, anomalies, upstream suppliers with own(u) ≥ 0.4, and history ("k of n shipments late in 90 days").
- **Probability note:** "Estimated likelihood of a delay of more than N days, calibrated on synthetic validation data. Not a guarantee."
- **Limitations** (per assessment): synthetic data; the index is not a probability; occlusion attributions are approximate; the network score is a heuristic.

## 12. Caching, Performance Budgets, Logging, Health
- **Caching:** the loaded model is cached in process (reloaded after reset). Anomaly detection runs per request; `/anomalies` accepts `days` ≤ 365 (shipment detail uses 365, supplier detail 90). Network scores are computed during scoring and stored in assessment components.
- **Budgets (NFR-003):** p95 < 300 ms for list/detail endpoints on seed data; reset < 60 s; frontend JS bundle < 400 KB gzip.
- **Logging:** JSON lines `{ts, level, logger, msg, request_id, method, path, status, duration_ms}`. Domain events are logged with ids only. CSV contents and note bodies are never logged.
- **Health:** `/api/health` is always 200 while the process is up. `/api/ready` checks `SELECT 1`, the active model loadable, and the signal provider status (degraded still counts as ready).

## 13. Test Specifications
The full catalogue is in `docs/TEST_STRATEGY.md`. Mandatory suites:

| Suite | Path | Covers |
|---|---|---|
| Unit | `backend/tests/unit/` | config validation, fusion/bands, anomaly rules, forecast, network propagation, CSV row validation, CSV escaping, seed quality, audit writer, log formatter |
| ML | `backend/tests/ml/` | point-in-time features (leakage), split ordering/no overlap, determinism, report schema, champion ≥ dummy |
| API | `backend/tests/api/` | every endpoint's happy path + 401/403/404/409/422/413/415, audit-per-mutation, outage fallback, reset |
| Contract | `backend/tests/contract/test_openapi.py` | schema equals `docs/openapi.json`; prohibited verbs absent |
| Migration | `backend/tests/unit/test_migrations.py` | `alembic upgrade head` on an empty DB matches the ORM metadata |
| Frontend | `frontend/src/**/*.test.tsx` | components (RiskBadge, DataState, ReviewForm, CsvUploadForm, charts) incl. axe checks |
| E2E | `frontend/e2e/*.spec.ts` | demo critical path, malformed CSV, outage fallback, banner on all routes, axe per page |

## 14. CI Quality Gates (`make verify`)
1. `uv sync --locked`
2. `npm ci`
3. `ruff format --check`
4. `ruff check`
5. `mypy app`
6. `npm run lint`
7. `npm run typecheck`
8. `pytest --cov=app --cov-fail-under=80`
9. `npm test -- --run`
10. Contract test
11. `make build`
12. `make e2e`
13. `make scan`

Any failure fails the gate.

## 15. Commands
| Command | Effect |
|---|---|
| `make setup` | `uv sync` (backend) + `npm ci` (frontend) |
| `make migrate` | `alembic upgrade head` |
| `make reset` | migrate + full deterministic reset (seed, train, score) |
| `make train` | retrain + rescore on the current data |
| `make run` | build the frontend if needed, then `uvicorn app.main:app --port 8000` serving the SPA |
| `make dev` | backend with `--reload` + `vite` on 5173 (proxy `/api` → 8000) |
| `make test` / `test-backend` / `test-frontend` / `e2e` | test suites |
| `make lint` / `typecheck` / `format-check` | static checks |
| `make openapi` / `types` | regenerate the contract and TS types |
| `make scan` | secret scan + `pip-audit` + `npm audit` + bandit rules |
| `make verify` | full gate (§14) |

## 16. Failure Modes and Recovery
| Failure | Detection | Behaviour | Recovery |
|---|---|---|---|
| DB file missing/corrupt | `/ready` database = false | 503 on data endpoints | `make reset` |
| Model artifact missing | `/ready` model = false | scoring 503; UI shows "run reset" | `make train` or `make reset` |
| Live weather timeout/HTTP error | provider exception | status degraded, fallback to fixture, banner | automatic; switch to fixture mode |
| Simulated outage | admin toggle | same as above | toggle off |
| Malformed CSV | validation | 4xx with row errors; DB unchanged for rejected rows | fix the file |
| Stale alert edit | version mismatch | 409 with current version; UI offers reload | reload and reapply |
| Invalid config | startup validation | process exits with a clear message | fix `.env` |
| Frontend dist missing | `SERVE_FRONTEND` and no dist | `/` returns a JSON hint to run `make build` | `make build` |

## 17. Dataset Packs and Provenance (added 2026-10-29)
The synthetic seed is one *dataset*; any other dataset can be loaded as a **pack** without code changes. The active dataset is recorded in `dataset_info` (name, source label, licence, `is_synthetic`, as-of date, counts) and exposed by `GET /api/meta` as `dataset`; `data_mode` is `dataset_pack` when the active dataset is not synthetic, and the disclaimer text adapts. **The active dataset's as-of date drives every "today" calculation** (`services/dataset.py::effective_settings`, wired through `api/deps.py::SettingsDep`); `POST /api/admin/reset` always returns to the synthetic seed with the base as-of date.

| File | Columns / shape |
|---|---|
| `manifest.json` | `name`, `source_label`, `license`, `is_synthetic` (bool), `as_of_date` (YYYY-MM-DD), optional `delay_threshold_days` (0–30; overrides `DELAY_THRESHOLD_DAYS` while the pack is active — the model records the threshold it was trained with and refuses a mismatch), `attribution`, `notes` |
| `suppliers.csv` | `id,name,tier,country,region,category,criticality,baseline_lead_time_days` |
| `shipments.csv` | same header as the CSV import (§8); `product_category` and region codes are free short codes |
| `relationships.csv` (optional) | `source_supplier_id,target_supplier_id,relation_type,weight` |
| `observations.csv` (optional) | `shipment_id,supplier_id,observed_at,metric,value` |
| `events.json` (optional) | `{"events": [{id, event_date, end_date, region, event_type, severity, title, description, source_label}]}` |

Validation is row-level and all-or-nothing (`services/dataset.py::validate_pack`); loading writes rows with `source = 'dataset_pack'` and the manifest's `is_synthetic`. Commands (from `backend/`): `uv run python -m scripts.load_dataset <pack> [--check|--no-train]`, `uv run python -m scripts.export_dataset <out> --seed N` (synthetic packs), `uv run python -m scripts.convert_dataco <DataCoSupplyChainDataset.csv> <out>` (public DataCo dataset, CC BY 4.0 — see `datasets/README.md`). Shipped packs live in `datasets/`.
