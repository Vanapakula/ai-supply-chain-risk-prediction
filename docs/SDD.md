# System Design Document — AI Supply Chain Risk Prediction (Capstone Demo)

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Approved design (target state; nothing below is implemented yet) |
| Owner | Shravani Vanapakula; prepared by Claude Code (system-architect role) |
| Last updated | 2026-10-22 |
| Inputs | `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md` (ADR-001…ADR-014, §2 design brief), `docs/PRD.md` |

> **Status note:** the repository currently contains documentation only (`docs/REPOSITORY_AUDIT.md` §2, §5). Everything in this document describes the **target** design. Implementation status is tracked in `docs/REQUIREMENTS_TRACEABILITY.md` and `Plan.md`.

---

## 1. Context and Architectural Drivers

### 1.1 Context
The system is a local, single-user, human-in-the-loop decision-support web application. It estimates shipment delay risk, aggregates it to suppliers, explains the estimate, and routes a recommended **flag / escalate / mitigate** response to a person for review (PRD §1, §7, §12). All data is synthetic (DR-001, DR-007).

### 1.2 Architectural drivers
| Driver | Source | Architectural consequence |
|---|---|---|
| Humans decide; no autonomous action | PRD §12, FR-015, FR-023 | No outbound action adapters; "mitigate" persists only a text plan; contract test bans prohibited verbs |
| Truthful, reproducible results | NFR-009, NFR-012, MLR-011, ADR-012 | Fixed `DEMO_AS_OF_DATE`, fixed `SEED`, deterministic generator, metrics JSON artifact as the only source of displayed numbers |
| Leakage-free ML on a temporal target | MLR-002, MLR-003 | Point-in-time feature builder with a single `as_of` parameter; time-ordered split |
| Offline demo | NFR-011, ADR-010 | Fixture-first signal provider; no runtime network dependency |
| Explainability and uncertainty | FR-013, MLR-008, MLR-009, ADR-009 | Calibrated probability stored separately from composite index; factors and evidence persisted per assessment |
| Auditability | FR-016, PRD §12 | Append-only `audit_events`, written in the same DB transaction as the change it records |
| Accessibility | NFR-002 | Semantic HTML, hand-built SVG charts with table alternatives, text + shape for bands |
| Simplicity for a capstone | Master prompt §1.7, ADR-002 | Two processes at most (dev), one process in demo mode; SQLite; no message bus, no cache server |
| No Docker | REPOSITORY_AUDIT §2, ADR-002 | uv-managed venv + npm |

### 1.3 Quality attribute priorities
1. Correctness & honesty (MLR-*, NFR-012) 2. Reliability of the demo path (NFR-004, NFR-011) 3. Accessibility (NFR-002) 4. Maintainability (NFR-005) 5. Performance at demo scale (NFR-003).

---

## 2. Current-State vs Target-State Architecture

| Aspect | Current state (verified) | Target state |
|---|---|---|
| Code | None — empty repo + `docs/` | `backend/` (FastAPI) + `frontend/` (React/Vite) per DECISIONS §2.1 |
| Data | None | SQLite `backend/data/app.db`, Alembic-managed, seeded deterministically |
| ML | None | scikit-learn pipeline; artifacts in `backend/artifacts/` |
| External signals | None | `SignalProvider` adapter; fixture default, Open-Meteo optional |
| Tests / CI | None | pytest, vitest, Playwright, axe; `make verify` as the local CI gate |
| Version control | New nested repo, no commits (ADR-001) | Phase-boundary commits in the nested repo only |

The business "as-is" (manual, reactive risk visibility) and "to-be" (combined predictive signals with human review) states are described in PRD §2.

---

## 3. C4 Diagrams

### 3.1 Level 1 — System context
```mermaid
C4Context
    title System Context — AI Supply Chain Risk Prediction (demo)
    Person(planner, "Procurement Planner (planner)", "Triages supplier risk; flags or mitigates")
    Person(analyst, "Logistics Analyst (analyst)", "Reviews shipments, anomalies, imports CSV")
    Person(riskmgr, "Risk Manager (risk_manager)", "Decides on escalations; reviews audit")
    Person(admin, "Demo Administrator (demo_admin)", "Resets demo, simulates outage")
    System(srp, "Supply Chain Risk Prediction", "Scores, explains and routes delay risk for human review. Synthetic data only.")
    System_Ext(meteo, "Open-Meteo API (optional)", "Public weather forecast; used only when EXTERNAL_SIGNALS_MODE=live")
    System_Ext(fixture, "Bundled event fixture", "backend/data/fixtures/external_events.json (synthetic)")
    Rel(planner, srp, "Uses", "Browser/HTTPS-local")
    Rel(analyst, srp, "Uses")
    Rel(riskmgr, srp, "Uses")
    Rel(admin, srp, "Administers")
    Rel(srp, meteo, "GET forecast (3 s timeout)", "HTTPS, optional")
    Rel(srp, fixture, "Reads", "file")
```
Out of context by design (FR-023): ERP/procurement systems, supplier messaging, payment systems. There is no outbound integration that can act.

### 3.2 Level 2 — Containers
```mermaid
C4Container
    title Containers — demo mode (single port 8000)
    Person(user, "Demo persona")
    System_Boundary(app, "Web-App (local machine)") {
        Container(spa, "Frontend SPA", "React 19, TypeScript, Vite", "Routes, charts, review workflow; built to frontend/dist")
        Container(api, "Backend API", "Python 3.14, FastAPI, Uvicorn", "REST /api/*, serves frontend/dist in demo mode")
        Container(ml, "ML pipeline", "scikit-learn, pandas, numpy (in-process module app/ml)", "Feature build, training, evaluation, inference, explanation")
        ContainerDb(db, "SQLite database", "backend/data/app.db", "11 tables, Alembic migrations")
        Container(art, "Model artifacts", "Files in backend/artifacts/", "model.joblib, model_metadata.json, evaluation_report.json")
        Container(cli, "CLI scripts / Makefile", "Python scripts in backend/scripts", "reset, train, export OpenAPI, secret scan")
    }
    System_Ext(meteo, "Open-Meteo (optional)")
    Rel(user, spa, "Uses", "HTTP :8000 (demo) / :5173 (dev)")
    Rel(spa, api, "JSON over HTTP, X-Demo-User header")
    Rel(api, db, "SQLAlchemy 2 ORM")
    Rel(api, ml, "Python calls")
    Rel(ml, art, "Read/write joblib + JSON")
    Rel(cli, api, "Imports app services (no HTTP)")
    Rel(api, meteo, "httpx, live mode only")
```

### 3.3 Level 3 — Backend components
```mermaid
C4Component
    title Backend components (backend/app)
    Container_Boundary(api, "FastAPI application") {
        Component(main, "main.py", "App factory", "Routers, middleware (request id, security headers, CORS), static mount, exception handlers")
        Component(sec, "security.py", "Dependency", "Persona allow-list, role matrix, require_role()")
        Component(routers, "api/*", "Routers", "health, meta, dashboard, suppliers, shipments, alerts, audit, network, anomalies, signals, model, imports, admin")
        Component(scoring, "services/scoring.py", "Service", "Orchestrates re-scoring of suppliers + open shipments")
        Component(risk, "services/risk.py", "Domain", "Composite fusion, bands, recommended action (ADR-009)")
        Component(alerts, "services/alerts.py", "Domain", "Alert upsert, review transitions, optimistic locking")
        Component(audit, "services/audit.py", "Domain", "Append-only audit writer")
        Component(csvimp, "services/csv_import.py", "Service", "Validation, row errors, injection-safe error CSV")
        Component(fc, "services/forecast.py", "Domain", "Weekly lead-time series, SES forecast, naive baseline")
        Component(an, "services/anomaly.py", "Domain", "Robust z + cold-chain rule")
        Component(net, "services/network.py", "Domain", "Graph build, upstream features, propagation score")
        Component(sig, "services/signals/*", "Adapter", "SignalProvider protocol; fixture + openmeteo providers; fallback state")
        Component(mlc, "ml/*", "ML", "features, train, evaluate, registry, explain")
        Component(seed, "seed/*", "Data", "generator.py deterministic synthetic data; loader.py")
        Component(models, "models.py / schemas.py", "Contracts", "ORM tables / Pydantic API models")
    }
    Rel(routers, sec, "Depends on")
    Rel(routers, scoring, "Calls (admin, imports)")
    Rel(scoring, mlc, "infer + explain")
    Rel(scoring, risk, "fuse")
    Rel(scoring, an, "anomaly component")
    Rel(scoring, net, "network component")
    Rel(scoring, sig, "external component (from DB events)")
    Rel(scoring, alerts, "upsert alerts")
    Rel(alerts, audit, "writes events")
    Rel(csvimp, scoring, "re-score affected")
```

### 3.4 Level 3 — Frontend components
```mermaid
flowchart LR
    main[main.tsx] --> App[App.tsx + routes.tsx]
    App --> Layout[Layout: skip link, nav, DisclaimerBanner, PersonaSwitcher, SignalStatusBanner]
    Layout --> Pages
    subgraph Pages[pages/]
      Dashboard; Suppliers; SupplierDetail; Shipments; ShipmentDetail; Alerts; AlertDetail; Network; ModelEvaluation; DataImport; AuditLog; About
    end
    Pages --> Comp[components/: RiskBadge, DataState, ExplainPanel, ReviewForm, AuditTimeline, Pagination, FilterBar]
    Pages --> Charts[components/charts/: LineChart, BarChart, NetworkGraph, TemperatureChart, DataTable alt]
    Pages --> Hooks[api/hooks.ts: useApi cache]
    Hooks --> Client[api/client.ts fetch + X-Demo-User]
    Client --> Types[api/schema.d.ts generated from docs/openapi.json]
```

---

## 4. Selected Stack and Rationale

| Layer | Choice | Evidence-based rationale | ADR |
|---|---|---|---|
| Runtime (backend) | Python 3.14.7 via uv 0.12.5 venv, `uv.lock` | Installed and verified; ML set installs on 3.14 (REPOSITORY_AUDIT §2) | ADR-002 |
| Web framework | FastAPI 0.159.x + Uvicorn | Pydantic validation, auto OpenAPI enables contract-first types | ADR-002, ADR-011 |
| ORM / migrations | SQLAlchemy 2.1 + Alembic | Typed ORM, parameterised SQL (NFR-008), migrations required by DR-002 | ADR-002 |
| Database | SQLite file | Single-user demo, no Docker, zero setup | ADR-002 |
| Config | pydantic-settings | Typed env vars per DECISIONS §2.4 | ADR-002 |
| ML | scikit-learn 1.9, pandas 3.0, numpy 2.5 | Classical models + calibration + metrics built in; no native extras | ADR-004 |
| Frontend | React 19 + TypeScript + Vite + React Router 7 | Verified on npm registry; fast build; SPA served statically | ADR-002 |
| API types | openapi-typescript from `docs/openapi.json` | One source of truth; drift caught by contract test | ADR-011 |
| Charts | Hand-built SVG components | Full control of ARIA, focus and table alternatives; no chart dependency | §5.4 |
| Tests | pytest, httpx TestClient; vitest + Testing Library + axe-core; Playwright | Cover unit/API/contract/component/a11y/E2E (TEST_STRATEGY) | — |
| Lint/type | ruff, mypy; ESLint, `tsc --noEmit` | NFR-005 | — |

No existing stack is being replaced (repo was empty), so no replacement ADR is required.

---

## 5. Frontend Architecture

### 5.1 Routes
| Route | Page component | Primary API calls | Requirements |
|---|---|---|---|
| `/` | `Dashboard` | `GET /api/dashboard/summary` | FR-001 |
| `/suppliers` | `Suppliers` | `GET /api/suppliers` | FR-002 |
| `/suppliers/:id` | `SupplierDetail` | `GET /api/suppliers/{supplier_id}`, `/trend`, `/api/anomalies?supplier_id=` | FR-003, FR-009, FR-010, FR-013 |
| `/shipments` | `Shipments` | `GET /api/shipments` | FR-004 |
| `/shipments/:id` | `ShipmentDetail` | `GET /api/shipments/{shipment_id}` | FR-005, FR-010, FR-013 |
| `/alerts` | `Alerts` | `GET /api/alerts` | FR-014, FR-015 |
| `/alerts/:id` | `AlertDetail` | `GET/PATCH /api/alerts/{alert_id}`, `POST .../notes` | FR-015, FR-016 |
| `/network` | `Network` | `GET /api/network` | FR-012 |
| `/model` | `ModelEvaluation` | `GET /api/model/current`, `/api/model/evaluation` | FR-007, FR-008 |
| `/data` | `DataImport` | `POST /api/imports/shipments`, `GET /api/imports/...`, `/api/signals/*`, `/api/admin/*` | FR-011, FR-017, FR-018, FR-019 |
| `/audit` | `AuditLog` | `GET /api/audit` | FR-016, FR-024 |
| `/about` | `About` | `GET /api/meta` | FR-020, MLR-012 |
| `*` | `NotFound` | — | NFR-004 |

### 5.2 State strategy
- **Server state:** `api/hooks.ts` exposes `useApi<T>(path, params)` → `{data, error, loading, reload}`. It keeps a small in-memory `Map<key, {data, at}>` cache (key = path + sorted query string). Mutations call `invalidate(prefix)`. No Redux and no query library. This is enough for one user at demo scale.
- **App state:** `PersonaContext` (React context) holds the selected persona, stored in `localStorage` inside try/catch with a fallback to `viewer` (read-only). `api/client.ts` reads it and sets `X-Demo-User` on every request (FR-021).
- **URL state:** filters, sort and page live in the query string (`useSearchParams`), so views can be linked and survive reloads.
- **Meta:** `GET /api/meta` is loaded once in `Layout` and provides the as-of date, model version and signal status for banners.

### 5.3 Data-state contract (every page)
`DataState` renders exactly one of: skeleton (`aria-busy="true"`), error (`role="alert"` + Retry button calling `reload`), empty (message + suggested action), or children. Detail pages map a 404 to a "not found" view. Mutations show inline field errors (422), a conflict notice with "Reload" (409), and a permission notice (403) (FR-015).

### 5.4 Visualisation choices
| Component | Used for | Accessibility |
|---|---|---|
| `LineChart` | 12-week delay rate/index trend (FR-001); lead-time observed vs expected + forecast band (FR-009) | `<svg role="img" aria-labelledby>` with title/desc; paired `<details>` with a `DataTable` |
| `BarChart` | Band distribution (FR-001) | Bars labelled with counts in text; table alternative |
| `TemperatureChart` | Cold-chain readings with 2–8 °C band; anomalies as ▲ markers (FR-005, FR-010) | Markers differ by shape, not only colour; table alternative |
| `NetworkGraph` | Tiered layout tier-3 → tier-2 → tier-1 → Our Company (FR-012) | Nodes are focusable `<g tabindex=0 role="button">`; Enter/Space selects; band shown by colour **and** shape + text; adjacent list view |
| `RiskBadge` | Band label everywhere | Text ("High") + icon + colour; contrast ≥ 4.5:1 |

The deterministic tiered layout (columns by tier, rows by sorted id) avoids force simulation, so it renders identically every run.

### 5.5 Accessibility architecture (NFR-002)
Skip-to-content link; landmarks (`header`, `nav`, `main`, `footer`); one `h1` per page; visible `:focus-visible` outline (≥ 2 px, ≥ 3:1 contrast); labelled form controls; `aria-live="polite"` region for save confirmations; tables with `<caption>` and `scope`; no colour-only meaning; respects `prefers-reduced-motion` and `prefers-color-scheme`. axe-core runs in component tests and E2E.

### 5.6 Truthfulness in the UI (FR-020, NFR-012)
`DisclaimerBanner` appears on every route: "Synthetic demo data · Educational decision support · No autonomous actions". Probability is labelled "Estimated probability of a > 2-day delay (calibrated on synthetic data)". The index is labelled "Composite risk index (not a probability)". The network score is labelled "graph propagation heuristic — not a GNN".

---

## 6. Backend Architecture

### 6.1 Module responsibilities (DECISIONS §2.1)
| Module | Responsibility | Depends on |
|---|---|---|
| `app/main.py` | `create_app()`: settings, logging, middleware (request id, timing, security headers, CORS from `CORS_ORIGINS`), routers under `/api`, exception handlers, `StaticFiles` mount of `frontend/dist` with SPA fallback when `SERVE_FRONTEND=true` | all routers |
| `app/config.py` | `Settings` with parsing of `RISK_WEIGHTS` (sum must equal 1.0 ± 1e-6) and `RISK_BAND_CUTOFFS` (strictly increasing, 0–100) | — |
| `app/db.py` | Engine (SQLite `check_same_thread=False`, `PRAGMA foreign_keys=ON`), `SessionLocal`, `get_db` dependency | config |
| `app/models.py` | ORM tables (single schema source of truth) | — |
| `app/schemas.py` | Pydantic request/response models (single API source of truth) | — |
| `app/security.py` | `PERSONAS`, `ROLE_MATRIX`, `current_actor`, `require_role(*roles)` | config |
| `app/logging_config.py` | JSON formatter, request-id contextvar, redaction of known sensitive keys | — |
| `app/api/*` | Thin HTTP layer: parse/validate, call services, map to schemas | services, schemas, security |
| `app/services/*` | Domain logic, transactions, audit writes | models, ml |
| `app/ml/*` | Pure-ish functions over DataFrames + artifact IO | pandas, sklearn |
| `app/seed/*` | Deterministic generator + loader | numpy RNG(`SEED`) |

Layering rule: `api → services → (ml, models)`. Routers never touch `ml/` directly. Services never import FastAPI (they raise domain exceptions instead).

### 6.2 Validation
- Request bodies and query parameters use Pydantic models with enums (`RiskBand`, `AlertAction`, `AlertStatus`, `EntityType`, `TransportMode`, `ShipmentStatus`), bounds (`page ≥ 1`, `1 ≤ page_size ≤ 100`), and allow-listed `sort` fields. Unknown sort fields → 422.
- Path ids match patterns (`^SUP-\d{3}$`, `^SHP-\d{5}$`, integer alert ids).
- Review transitions are validated in `services/alerts.py` against an explicit transition table (PRD §12).
- CSV validation lives in `services/csv_import.py` (ADR-013, DR-004).
- DB CHECK constraints are a second line of defence (DR-002).

### 6.3 Exception handling
Domain exceptions in `app/services/errors.py` map to HTTP problem responses with body `{"detail": "<human message>", "code": "<machine_code>", "request_id": "<uuid>"}` (RFC 7807-inspired):

| Exception | HTTP | `code` example |
|---|---|---|
| `NotFoundError` | 404 | `supplier_not_found` |
| `PermissionDeniedError` | 403 | `role_not_permitted` |
| `UnknownPersonaError` | 401 | `unknown_persona` |
| `ValidationProblem` / Pydantic `RequestValidationError` | 422 | `invalid_transition`, `validation_error` (with `errors[]`) |
| `ConflictError` | 409 | `stale_version` |
| `PayloadTooLargeError` | 413 | `upload_too_large` |
| `UnsupportedMediaError` | 415 | `unsupported_media_type` |
| `ModelUnavailableError` | 503 | `model_not_trained` |
| unhandled `Exception` | 500 | `internal_error` (generic message; stack trace only in logs) |

---

## 7. ML / Data Pipeline Architecture

```mermaid
flowchart LR
    A[Ingest<br/>seed/generator.py · fixture events · CSV import] --> B[Validate<br/>seed quality checks · csv_import rules · DB constraints]
    B --> C[Feature build — point in time<br/>ml/features.py build_features(shipments, as_of=order_date)]
    C --> D[Time split<br/>train 60 / val 20 / test 20 by order_date]
    D --> E[Train<br/>baseline_dummy · baseline_supplier_history · logistic_regression · random_forest]
    E --> F[Select on val PR-AUC → calibrate sigmoid on val → threshold max-F1 on val]
    F --> G[Evaluate once on test<br/>ml/evaluate.py → evaluation_report.json]
    G --> H[Registry<br/>ml/registry.py → model.joblib, model_metadata.json, model_versions row]
    H --> I[Inference<br/>services/scoring.py: open shipments + supplier reference orders as of DEMO_AS_OF_DATE]
    I --> J[Explanation<br/>ml/explain.py occlusion top-5 + evidence]
    J --> K[Fusion<br/>services/risk.py index, band, action] --> L[risk_assessments + alerts + audit_events]
```

| Stage | Design | Requirements |
|---|---|---|
| Ingest | Generator produces suppliers, relationships, shipments (~18 months to `DEMO_AS_OF_DATE`), observations (weekly lead time, cold-chain temperatures), and loads fixture events. Planted scenario: "Northwind Components (synthetic)" with a port-congestion fixture event, temperature excursion and a risky tier-2 upstream | DR-001, DR-003, FR-018 |
| Validate | Seed quality assertions (DR-003); CSV rules (DR-004) | DR-003, DR-004 |
| Features | Per shipment at `as_of = order_date`: supplier tier, criticality, baseline lead time, planned lead time, transport mode, cold-chain, quantity (log), month; supplier 90-day and all-history delay rate from shipments **delivered before** `as_of` excluding self; trailing mean lead-time deviation; max external severity in origin region within 14 days before `as_of`; `upstream_delay_rate_90d`; upstream count | MLR-002, ADR-007 |
| Split | Completed shipments only, sorted by order date; boundary dates stored | MLR-003 |
| Train/select | Per ADR-004; preprocessing inside `Pipeline` | MLR-004, MLR-005, MLR-007, MLR-008 |
| Evaluate | Metrics per MLR-006; forecast MAE vs naive per MLR-013 | MLR-006, MLR-013, FR-008 |
| Registry | Metadata per MLR-010; version `v<YYYYMMDD>-<hash8>` where hash = SHA-256 of dataset + config | MLR-010, MLR-011 |
| Inference | Same `build_features` with `as_of = DEMO_AS_OF_DATE` for supplier reference orders and with `as_of = order_date` for open shipments | FR-006, MLR-001 |
| Explain | Occlusion attribution against training medians/modes; global permutation importance on validation stored in the report | MLR-009, FR-013 |

Determinism: every random component receives `SEED`. Feature columns have a fixed order. JSON is written with sorted keys. Only `trained_at` varies between runs (MLR-011).

---

## 8. Database Design

### 8.1 ERD
```mermaid
erDiagram
    suppliers ||--o{ shipments : "supplies"
    suppliers ||--o{ observations : "has"
    shipments ||--o{ observations : "has"
    suppliers ||--o{ supplier_relationships : "source_of"
    suppliers ||--o{ supplier_relationships : "target_of"
    risk_assessments ||--o{ alerts : "triggers"
    alerts ||--o{ alert_notes : "has"
    model_versions ||--o{ risk_assessments : "produced"

    suppliers {
        string id PK "SUP-001"
        string name
        int tier "CHECK 1..3"
        string country
        string region
        string category
        string criticality "low|medium|high"
        float baseline_lead_time_days
        float on_time_rate
        string source
        bool is_synthetic
    }
    shipments {
        string id PK "SHP-00001"
        string supplier_id FK
        string origin
        string destination
        string product_category
        string transport_mode "sea|air|road|rail"
        date order_date
        date expected_date "CHECK >= order_date"
        date actual_date "nullable"
        string status "in_transit|delivered|delayed|cancelled"
        int quantity "CHECK > 0"
        bool is_cold_chain
        string source
        bool is_synthetic
    }
    observations {
        int id PK
        string supplier_id FK
        string shipment_id FK "nullable"
        datetime observed_at
        string metric "lead_time_days|temperature_c"
        float value
        string source
        bool is_synthetic
    }
    external_events {
        int id PK
        string external_id UK
        date event_date
        string region
        string event_type "weather|port_congestion|labor_strike|geopolitical|news"
        int severity "CHECK 1..5"
        string title
        string source_label
        string source "fixture|live_weather"
        bool is_synthetic
    }
    supplier_relationships {
        int id PK
        string source_supplier_id FK
        string target_supplier_id FK "nullable = Our Company"
        string relation_type
        float weight "CHECK 0..1"
        bool is_synthetic
    }
    risk_assessments {
        int id PK
        string entity_type "supplier|shipment"
        string entity_id
        datetime assessed_at
        date as_of_date
        int horizon_days
        float probability "CHECK 0..1"
        float score "CHECK 0..100"
        string band
        string model_version FK
        json components
        json factors
        json evidence
        string recommended_action
        bool is_current
    }
    alerts {
        int id PK
        int assessment_id FK
        string entity_type
        string entity_id
        string recommended_action
        string action "nullable flag|escalate|mitigate"
        string status "open|in_review|resolved|dismissed"
        string owner "nullable persona"
        int version "optimistic lock"
        datetime created_at
        datetime updated_at
    }
    alert_notes {
        int id PK
        int alert_id FK
        string author
        text body
        datetime created_at
    }
    audit_events {
        int id PK
        string actor
        string action
        string entity_type
        string entity_id
        datetime occurred_at
        json metadata "safe, no raw payloads"
        string request_id
    }
    model_versions {
        string version PK
        string model_type
        datetime trained_at
        int seed
        json feature_set
        json split
        json metrics
        json baseline_metrics
        string artifact_path
        bool is_active
    }
    import_batches {
        int id PK
        string filename
        datetime uploaded_at
        string actor
        int row_count
        int accepted
        int rejected
        bool dry_run
        json errors
    }
```

### 8.2 Key constraints and indexes
- Indexes: `shipments(supplier_id)`, `shipments(status)`, `shipments(order_date)`, `observations(shipment_id, metric)`, `observations(supplier_id, observed_at)`, `external_events(region, event_date)`, `risk_assessments(entity_type, entity_id, is_current)`, `alerts(status)`, `alerts(entity_type, entity_id)`, `audit_events(entity_type, entity_id)`, `audit_events(occurred_at)`.
- A partial unique index on `alerts(entity_type, entity_id) WHERE status IN ('open','in_review')` enforces one active alert per entity (FR-014 idempotency).
- `audit_events` has no update or delete code path. Append-only is enforced by the service layer, and a test asserts that no route mutates it (FR-016).
- Schema changes go only through Alembic revisions in `backend/migrations/versions/` (DR-002). Reset runs `alembic downgrade base && alembic upgrade head` on the demo DB, then seeds.

---

## 9. Trust Boundaries and Authorization

```mermaid
flowchart TB
    subgraph TB1[Boundary 1: Browser — untrusted input]
      UI[SPA + persona selection]
    end
    subgraph TB2[Boundary 2: Backend process — trusted]
      MW[Middleware: request id, CORS, security headers, size limits]
      AUTH[security.py persona + role check]
      SVC[Services + validation]
    end
    subgraph TB3[Boundary 3: Local storage]
      DB[(SQLite)]
      ART[(artifacts/)]
      FIX[(fixtures, samples — read-only)]
    end
    subgraph TB4[Boundary 4: Internet — optional, untrusted]
      OM[Open-Meteo]
    end
    UI -->|JSON, CSV upload, X-Demo-User| MW --> AUTH --> SVC --> DB
    SVC --> ART
    SVC --> FIX
    SVC -->|live mode only, timeout 3s, schema-validated| OM
```

**Persona authorization (ADR-008):** `X-Demo-User` ∈ {`planner`, `analyst`, `risk_manager`, `demo_admin`}. A missing header means `viewer` (read-only). An unknown value → 401.

| Capability | viewer | planner | analyst | risk_manager | demo_admin |
|---|---|---|---|---|---|
| Read all pages / GET endpoints | ✓ | ✓ | ✓ | ✓ | ✓ |
| PATCH alert (flag/escalate), add note | — | ✓ | ✓ | ✓ | — |
| Set `mitigate` | — | ✓ | — | ✓ | — |
| Resolve/dismiss an escalated alert; reopen | — | — | — | ✓ | — |
| CSV import | — | — | ✓ | — | ✓ |
| Signals refresh | ✗ | ✓ | ✓ | ✓ | ✓ |
| Reset demo, toggle outage | — | — | — | — | ✓ |

This is explicitly **not production authentication**. The header can be forged by anyone with local access. It exists to demonstrate RBAC and audit attribution (THREAT_MODEL covers this).

---

## 10. External Adapter Design and Offline Fallback (FR-011, FR-025, ADR-010)

```python
class SignalProvider(Protocol):
    name: str            # "fixture" | "live_weather"
    def fetch_events(self, regions: list[RegionRef], since: date, until: date) -> list[ExternalEventIn]: ...
```
- `FixtureSignalProvider` reads `backend/data/fixtures/external_events.json`, validates it against the `ExternalEventIn` schema and labels events `source="fixture"`, `is_synthetic=True`.
- `OpenMeteoSignalProvider` is used only when `EXTERNAL_SIGNALS_MODE=live`. It calls the forecast API per region centroid through `httpx` with `EXTERNAL_TIMEOUT_SECONDS=3`, maps threshold exceedances (precipitation, wind gust) to `weather` events with severity 1–5, labels them `source="live_weather"`, and validates the response shape before use.
- `SignalService.refresh()`: if `outage_simulated` is set **or** the live provider raises (timeout, HTTP error, schema error), it records `status="degraded"`, `fallback_active=True`, `last_error=<safe message>`, keeps the existing DB events, and loads fixtures if none exist. Otherwise it upserts events by `external_id` and sets `status="healthy"`.
- The outage flag is in-process state toggled by `POST /api/admin/signals/outage` (demo_admin). It resets on restart and on reset.
- The UI's `SignalStatusBanner` shows "External signals degraded — showing fixture data" when `fallback_active`.
- Scoring reads events **from the DB**, never from the provider directly, so an outage can never break scoring (NFR-004, NFR-011).

---

## 11. Observability and Audit Design

- **Logs (NFR-006):** one JSON line per record: `ts`, `level`, `logger`, `msg`, `request_id`, and for HTTP requests `method`, `path`, `status`, `duration_ms`. Redaction is by **allow-list**: the formatter emits only those named fields, so headers, request bodies, note text and CSV rows can never reach the log. Domain events (`risk.rescored`, `alert.*`, `import.completed`, `signals.*`, `demo.reset`) are recorded in the audit table rather than as log lines. *(As built 2026-10-29: the persona/actor is recorded on audit events, not on request log lines.)*
- **Request id:** taken from the inbound `X-Request-ID` if it matches `^[A-Za-z0-9-]{1,64}$`, otherwise a new UUID hex is generated; echoed in the response header, included in error bodies, and stored on audit events.
- **Health:** `/api/health` (liveness, no DB) and `/api/ready` (DB `SELECT 1`, active model artifact loadable, returns reasons on 503) (FR-022).
- **Audit (FR-016):** `services/audit.py.record(session, actor, action, entity_type, entity_id, details, request_id)` runs inside the same transaction as the change, so both commit or neither does. `details` is filtered through `SAFE_DETAIL_KEYS` (e.g. `changes` before/after for action/status/owner, `note_id` — never the note body —, import counts, model version, reset counts).

---

## 12. Deployment Topology and Local Operation

| Mode | Processes | Ports | Command | Notes |
|---|---|---|---|---|
| Demo (default) | Uvicorn serving `/api` + `frontend/dist` | 8000 | `make run` | One origin, so CORS is not needed; `SERVE_FRONTEND=true` |
| Development | Uvicorn `--reload` + Vite dev server | 8000 + 5173 | `make dev` | Vite proxies `/api` → 8000; CORS allows `http://localhost:5173` |
| Test | In-process TestClient (temp SQLite); Playwright starts `make run`-equivalent | ephemeral / 8000 | `make test`, `make e2e` | E2E uses its own DB file |

Bootstrap: `make setup` (uv sync with lockfile, npm ci) → `make reset` (migrate, seed, train, score) → `make run`. No Docker, no cloud (ADR-002). Binding is to `127.0.0.1` only.

---

## 13. Reliability, Graceful Degradation, Backup/Restore

| Failure | Behaviour | Requirement |
|---|---|---|
| External provider down/slow | Degraded status, fixture fallback, UI banner, scoring unaffected | NFR-004, NFR-011 |
| Model artifact missing/corrupt | `/api/ready` 503 with reason; scoring endpoints 503 `model_not_trained`; UI says "run reset"; read-only pages still work | FR-006, FR-022 |
| Malformed CSV | Row-level rejection; batch recorded; valid rows kept (ADR-013) | FR-017 |
| Concurrent alert edit | 409 `stale_version`; UI offers reload | FR-015 |
| Training failure | Non-zero exit; previous `is_active` model stays active (new artifact is written to a temp path and swapped only on success) | FR-007 |
| Reset failure mid-way | Reset builds into a temp DB file and atomically replaces `app.db` only on success; the previous DB remains otherwise | FR-019 |
| Frontend section error | Per-section error boundary + Retry; the rest of the page stays usable | NFR-004 |

**Backup/restore:** demo data is fully reproducible from `SEED` + `DEMO_AS_OF_DATE` + fixtures. Restore = `make reset`. User-imported CSV rows are not preserved across reset, and this is documented in DEMO_SCRIPT (DR-006).

---

## 14. Architecture Decision Records Summary

| ADR | Decision | Status |
|---|---|---|
| ADR-001 | Nested repo in `~/Desktop/Captone/Web-App` | Accepted |
| ADR-002 | FastAPI + SQLite + React/Vite, no Docker | Accepted |
| ADR-003 | Shipment unit, `is_delayed` > 2 days, as-of order date; supplier via reference order | Accepted |
| ADR-004 | Dummy + supplier-history baselines vs LR + RF; select on val, calibrate, threshold | Accepted |
| ADR-005 | SES forecast vs naive baseline | Accepted |
| ADR-006 | Robust z + cold-chain rule anomalies | Accepted |
| ADR-007 | Graph propagation heuristic, not a GNN | Accepted |
| ADR-008 | Persona header RBAC, not real auth | Accepted |
| ADR-009 | Composite index separate from probability | Accepted |
| ADR-010 | Fixture-first signal adapter, optional Open-Meteo | Accepted |
| ADR-011 | Contract-first OpenAPI → TS types | Accepted |
| ADR-012 | Fixed as-of date 2026-09-30 | Accepted |
| ADR-013 | CSV accept-valid/reject-invalid with error report | Accepted |
| ADR-014 | Subagents only with non-overlapping write scopes | Accepted |

---

## 15. Alternatives Rejected

| Alternative | Why rejected |
|---|---|
| Next.js / Node backend | Splits ML into a second runtime; the Python ML stack is verified on this machine (ADR-002) |
| Django + DRF | Heavier than needed; FastAPI gives OpenAPI for free (ADR-011) |
| PostgreSQL in Docker | Docker not installed; SQLite sufficient (ADR-002) |
| Redux / TanStack Query | Single user, few endpoints; a small cache hook is simpler (§5.2) |
| Recharts / D3 | Extra dependency and harder to make fully keyboard/table accessible (§5.4) |
| LightGBM / XGBoost | Native deps; RF + LR sufficient at demo scale (ADR-004) |
| LSTM / Transformer forecasters | No data volume; prompt forbids buzzword-driven builds (ADR-005) |
| IsolationForest anomalies | Less explainable than robust z (ADR-006) |
| Real GNN | No graph-label data; heuristic labelled honestly (ADR-007) |
| OAuth / JWT auth | Out of scope for a single-user local demo; persona RBAC demonstrates the concept (ADR-008) |
| Random train/test split | Leaks future information on a temporal target (MLR-003) |
| Live social-media scraping | Out of scope (master prompt §2) and fragile offline |
| Force-directed network layout | Non-deterministic and harder to navigate by keyboard; tiered layout chosen (§5.4) |
