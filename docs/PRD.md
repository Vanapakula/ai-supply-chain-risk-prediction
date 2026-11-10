# Product Requirements Document — AI Supply Chain Risk Prediction (Capstone Demo)

## Document Control
| Field | Value |
|---|---|
| Product | AI Supply Chain Risk Prediction: Predictive Analytics for Early Detection of Supplier and Logistics Disruption |
| Version | 1.0 |
| Status | Approved for implementation (capstone demo scope) |
| Owner | Shravani Vanapakula (CS 687, City University of Seattle; advisor Sivakumar Visweswaran) |
| Last updated | 2026-10-22 |
| Sources | Week1 Proposal, Week2 Annotated Bibliography (IEEE rev 02), Week3 Related Work (CP03); `docs/REPOSITORY_AUDIT.md`; `docs/DECISIONS.md` |

## 1. Executive Summary
This demo is a human-in-the-loop decision-support web application. It estimates the likelihood that a supplier's shipments will be delayed and explains why. It combines internal operational records (suppliers, shipments, lead times, cold-chain temperatures), external event signals (fixture data by default), and supplier-network context. It ranks risk by supplier and by shipment and recommends one of three responses — **flag**, **escalate**, or **mitigate** — which a person must review. The system never places orders, switches suppliers, or takes any procurement action. All data in the demo is **synthetic** and labelled as such, and every reported metric is measured on that synthetic data only.

## 2. Problem Statement
- **As-is:** risk visibility is reactive, manual, and spread across ERP records, supplier updates, and shipment data. Teams learn about a disruption only after it affects delivery (Week1 §1).
- **To-be:** one tool that continuously combines internal, external, and network signals; flags elevated risk before the expected delivery date; explains the evidence; and routes a recommended response to a human reviewer with an audit trail (Week3 Problem Statement).
- **Gap addressed:** none of the reviewed studies tie forecasting, anomaly detection, external events, and network context to a flag/escalate/mitigate response with human review (Week3 Review Conclusions).

## 3. Product Vision and Value Proposition
"See which suppliers and shipments are most likely to be late, understand why, and record what you decided — before the delay reaches the business." For the capstone, the value is a working, honest, reproducible demonstration of the combined pipeline. It is not a claim of real-world benefit (Week3 explicitly claims no savings).

## 4. Personas
| Persona | Goals | Key needs | Demo role id |
|---|---|---|---|
| **Priya — Procurement Planner** | Keep supply flowing; act early on risky suppliers | Ranked supplier list, plain-language reasons, ability to flag/mitigate | `planner` |
| **Leo — Logistics Analyst** | Catch shipment-level problems in transit | Shipment list, anomalies, external events by region | `analyst` |
| **Morgan — Risk Manager** | Oversee escalations; ensure decisions are reviewed | Escalated queue, audit history, model limitations | `risk_manager` |
| **Dana — Demo Administrator** | Run a reliable, resettable demo | Reset/seed, CSV import, outage simulation, model evaluation | `demo_admin` |

## 5. User Journeys
- **J1 — Morning triage (primary demo scenario):** Priya opens the dashboard → sees high or critical exposure → opens the top-ranked supplier "Northwind Components (synthetic)" → reviews its lead-time trend, cold-chain temperature anomaly, port-congestion fixture event, and upstream tier-2 supplier risk → reads the top factors and the probability with its limitations → opens the linked alert → selects **escalate**, assigns Morgan, adds a note → saves. Morgan sees it in the escalated queue, reviews the audit history, and records a **mitigate** decision (a plan only).
- **J2 — Shipment check:** Leo filters shipments by band = high and opens one in transit → sees a temperature excursion and the risk explanation → flags it.
- **J3 — Data intake:** Dana uploads a malformed CSV → sees row-level errors and downloads the error report → uploads the valid sample → affected entities are re-scored.
- **J4 — Resilience:** Dana turns on the simulated external-service outage → the app shows a "degraded: using fixtures" status and keeps working.
- **J5 — Model credibility:** any persona opens Model Evaluation → compares the champion with the baselines on the held-out time slice → reads the limitations.

## 6. Goals, Non-Goals, Assumptions, Constraints, Dependencies
- **Goals:** G1 rank and explain delay risk; G2 connect risk to a human-reviewed response with an audit trail; G3 show the multi-signal design (ML, trend, anomaly, external, network) reproducibly; G4 measure honestly against baselines.
- **Non-goals:** autonomous procurement actions; production deployment; real-world accuracy, savings, or lead-time claims; live social-media scraping; production GNN/LSTM/Transformer models; real supplier or personal data.
- **Assumptions:** one local user at a time; desktop browser; a fixed as-of date of 2026-09-30 (ADR-012).
- **Constraints:** macOS; no Docker; offline-capable; only open-source dependencies, pinned by lockfiles.
- **Dependencies:** Python 3.14.7, uv 0.12.5, Node 26.8.1, npm 11.19.0 (verified in REPOSITORY_AUDIT §2). Optional network access to Open-Meteo for live mode only.

## 7. Risk Taxonomy and Response Definitions
| Risk category | Signals | Example |
|---|---|---|
| Supplier delivery performance | historical delay rate, lead-time drift | Supplier's 90-day late rate rising |
| Logistics / in-transit | transit anomalies, transport mode, port events | Lead time far above the supplier's norm |
| Cold-chain condition | temperature excursions (2–8 °C rule, robust z) | Reefer reading 11.4 °C |
| External event | weather, port congestion, labour action, geopolitical (fixture) | Port congestion severity 4 in the origin region |
| Network / upstream | upstream supplier risk, propagation | A tier-2 supplier of the tier-1 supplier is high risk |

| Response | Meaning (NIST SP 800-161r1 identify → assess → respond, used as a process structure) | Default trigger | Who can set |
|---|---|---|---|
| **monitor** | No alert; visible in rankings | index < 45 (low) | system default |
| **flag** | Record elevated risk for watching; no escalation yet | 45 ≤ index < 60 (medium) | planner, analyst, risk_manager |
| **escalate** | Route to the risk manager for a decision | 60 ≤ index < 75 (high) | planner, analyst, risk_manager |
| **mitigate** | A human documents a mitigation plan (e.g. contact supplier, consider alternates). The plan is **recorded only**; the system does not execute it | index ≥ 75 (critical) | planner, risk_manager |

The recommended action is advisory. A reviewer may choose any action, and the audit log records both the recommendation and the human choice.

## 8. Functional Requirements
Priority uses MoSCoW: M = Must, S = Should, C = Could. "Auth" is the role required (ADR-008). Every list or detail screen must handle **loading**, **empty**, **error** (with retry), and **success** states.

| ID | Pri | Requirement | Rationale | Acceptance criteria | Error / empty / loading | Auth | Audit | Demo evidence |
|---|---|---|---|---|---|---|---|---|
| FR-001 | M | Dashboard shows overall exposure (counts by band, number of open alerts, share of open shipments at high/critical), risk-band distribution, top 5 at-risk suppliers, 5 most recent alerts, and a 12-week trend of the observed delay rate and delivered-shipment volume (a historical risk-index trend is excluded because it would require in-sample scoring of training data — DECISIONS log 2026-10-22). | Week1 to-be state | `GET /api/dashboard/summary` returns all sections; the page renders a chart **and** a data table for each; numbers match the DB in an API test | Skeleton while loading; "No data — reset the demo" empty state; error banner with Retry | any persona | none (read) | Demo step 2 |
| FR-002 | M | Supplier registry with search (name or id), filters (tier, band), sort (risk, name, on-time rate), and pagination. | Rank risk by supplier | Defaults to descending risk; filters combine; `page_size` ≤ 100 is enforced (422 above that) | Empty result says "No suppliers match these filters" with a clear-filters action | any | none | Step 3 |
| FR-003 | M | Supplier detail: profile, current assessment (index, band, probability, horizon, model version, timestamp), explanation panel, lead-time trend and forecast, anomalies, related external events, network neighbours, recent shipments, linked alerts. | Drill into one entity | 404 for an unknown id shows a "Supplier not found" page; each section loads from the detail payload | Per-section empty states (e.g. "No anomalies detected in the last 90 days") | any | none | Steps 3–5 |
| FR-004 | M | Shipment list with filters (supplier, status, band, search), sort, and pagination. | Rank risk by shipment | Same behaviour as FR-002 | Same as FR-002 | any | none | J2 |
| FR-005 | M | Shipment detail: order/expected/actual dates, status, mode, cold-chain flag, observations (temperature series), anomalies, assessment and explanation. Open (in-transit) shipments show their current assessment; delivered/cancelled shipments show the actual outcome and the message "Risk is assessed for open shipments only" (no retroactive in-sample scoring). | Shipment-level evidence | 404 handled; the temperature chart shows the 2–8 °C band | Empty observations: "No sensor readings for this shipment" | any | none | J2 |
| FR-006 | M | Risk scoring: each supplier (reference order) and each open shipment gets a `risk_assessment` with probability, composite index 0–100, band, horizon, model version, components, factors, evidence, and recommended action. | Core function | Weights and cut-offs come from config; the components sum (weighted) to the index within ±0.5; a re-score creates new current assessments and marks the old ones non-current | If the model is missing, scoring is refused with a clear 503 and the UI shows "Model not trained — run reset" | system (reset/import); read: any | `risk.rescored` event | Step 5 |
| FR-007 | M | Training pipeline trains the two baselines and two candidates (ADR-004), selects the champion on validation, calibrates it, chooses the threshold, saves the artifact and metadata, and registers a `model_versions` row. | Classical ML baseline | `make train` is deterministic: the same seed gives identical metrics JSON; the artifact and metadata exist | Training failure exits non-zero with a message; the previous model stays active | demo_admin (via reset) / CLI | `model.trained` | Step 6 |
| FR-008 | M | Model Evaluation page and `GET /api/model/evaluation`: champion vs baselines on the test slice — precision, recall, F1, PR-AUC, ROC-AUC, Brier, confusion matrix, calibration bins, base rate, split dates, seed, feature list, dataset hash; the forecast MAE vs the naive baseline; a limitations text. | Honest comparison | Numbers in the UI equal those in `artifacts/evaluation_report.json` (E2E check) | No report → "Evaluation not available — run training" | any | none | Step 6 |
| FR-009 | M | Trend/forecast: weekly observed mean lead time vs expected baseline for the supplier; 4-week exponential-smoothing forecast with an interval; naive baseline MAE shown. | Forecast module (Week3) | The chart shows observed, expected, forecast, and band; a table alternative exists | Fewer than 8 weeks of history → "Not enough history to forecast" | any | none | Step 4 |
| FR-010 | M | Anomaly detection on cold-chain temperatures and per-shipment lead times (ADR-006); the anomaly list has kind, value, expected range, score, and timestamp. | Anomaly module ([4]) | The seeded scenario produces at least one temperature anomaly for the demo supplier; unit tests cover the rule thresholds | Empty state message | any | none | Step 4 |
| FR-011 | M | External signals: event list by region and date with severity, type, source label, and a `fixture`/`live` indicator; provider status (mode, healthy/degraded, last refresh, fallback active); refresh action. | External signals ([5], [8]) | Fixture mode works offline; a failing live provider or a simulated outage gives `degraded` + fallback, and the UI banner explains it | Degraded banner; events still shown from fixtures | refresh: any; outage toggle: demo_admin | `signals.refreshed`, `signals.outage_toggled` | Steps 4, 10 |
| FR-012 | M | Supplier network context: the supplier detail page lists upstream and downstream neighbours with their bands; the network score is a component of the index and is shown in the explanation; `GET /api/network` exposes the graph. *(The dedicated tiered-graph page was removed on 2026-11-10 at the owner's request; see DECISIONS.)* | Network context ([7], [12]) | Labelled "graph propagation heuristic — not a GNN" | Empty-list message | any | none | Step 4 |
| FR-013 | M | Explanation panel: top 5 contributing factors with direction and magnitude (occlusion attribution), evidence items (events, anomalies, upstream suppliers), model version + trained timestamp, calibrated probability with an uncertainty note, composite components, limitations. | Explainability | Factors come from the stored assessment; wording never implies certainty ("estimated likelihood", "may") | If factors are missing → "Explanation unavailable" | any | none | Step 5 |
| FR-014 | M | Alert generation: an assessment with band ≥ medium creates or updates one open alert per entity with the recommended action; an existing open alert is linked to the newest assessment rather than duplicated. | Prediction → response | Re-scoring does not duplicate open alerts (idempotent) | — | system | `alert.created` / `alert.reassessed` | Step 7 |
| FR-015 | M | Review workflow: a reviewer sets the action (flag/escalate/mitigate), status (open → in_review → resolved/dismissed), owner (a persona), and adds notes. Optimistic concurrency via `version`. Mitigate requires a note describing the plan. | Human-in-the-loop | 409 on a stale version; 403 on an unauthorised role; 422 on an invalid transition; the UI shows each clearly | Inline field errors; conflict message with reload | planner/analyst/risk_manager (see §7 table); resolving an escalated alert requires risk_manager | `alert.updated`, `alert.note_added` with before/after | Step 7 |
| FR-016 | M | Audit history per alert and global: actor, action, entity, timestamp, safe metadata (no raw payloads). Append-only (no update/delete endpoints). | Prove human review | Every mutating endpoint writes exactly one audit event (API test) | Empty: "No audit events yet" | any (read) | n/a | Step 8 |
| FR-017 | M | CSV shipment import with schema validation (required columns, types, enums, date order, known supplier, duplicate ids, size and row limits); row-level errors; downloadable error CSV with injection escaping; dry-run option; re-scoring after import. | Data intake | The malformed sample returns accepted/rejected counts and errors with row number, column, and message | Too large → 413; wrong type → 415; header error → 422 with the missing columns | demo_admin, analyst | `import.completed` | Step 9 |
| FR-018 | M | Bundled synthetic sample data: the seed generator plus CSV template, valid sample, and malformed sample in `backend/data/samples/`. | Reproducible demo | Files exist, are labelled synthetic in a header comment column `source=synthetic`, and are downloadable from the UI | — | any | none | Step 9 |
| FR-019 | M | Demo reset: drop and recreate data, reseed deterministically, retrain, re-score, create alerts. Available as `make reset` and `POST /api/admin/reset`. | Resettable demo | Two resets give identical dashboard numbers | Reset failure → 500 with message; UI keeps the previous state | demo_admin | `demo.reset` (written after reset) | Step 1 |
| FR-020 | M | Persistent disclaimer and synthetic labelling: a global banner ("Synthetic demo data · Educational decision support · No autonomous actions"); an About page with limitations, data provenance, and prohibited actions; "synthetic" tags on entities. | Truthfulness | The banner is visible on every route (E2E check) | — | any | none | Steps 2, 11 |
| FR-021 | M | Persona switcher: choose the demo persona; the header is sent on every request; shows the role; explains "not real authentication". | Audit actor + RBAC | A request without the header is treated as read-only `viewer`; an unknown persona gets 401 | — | — | actor recorded | Step 7 |
| FR-022 | M | Health, readiness, and meta endpoints. | Operability | `/api/health` → 200 `{status:"ok"}`; `/api/ready` → 200 only if the DB and model are available, else 503 with reasons | — | none | none | Step 1 |
| FR-023 | M | Prohibited autonomous actions are enforced by design: no order, supplier-switching, payment, or contract endpoints; "mitigate" stores a plan text only. | Safety | A contract test asserts that no path or operation matches the prohibited verbs list | — | — | — | Step 11 |
| FR-024 | S | Global audit page listing all events with filters. | Oversight | Filter by actor and entity type | Empty state | any | none | Step 8 |
| FR-025 | C | Live weather adapter (Open-Meteo) behind `EXTERNAL_SIGNALS_MODE=live`. | Optional external data | Mocked-HTTP tests cover success, timeout, and malformed payload | Falls back to fixtures | — | `signals.refreshed` | optional |

## 9. Non-Functional Requirements
| ID | Category | Requirement | Target / verification |
|---|---|---|---|
| NFR-001 | Usability | Plain-language labels; each risk number shown with its meaning ("estimated probability of > 2-day delay"); consistent navigation | Demo rehearsal checklist; heuristic review |
| NFR-002 | Accessibility | WCAG 2.2 AA-oriented: semantic landmarks, labelled controls, full keyboard operation, visible focus, contrast ≥ 4.5:1 for text, risk never conveyed by colour alone (text label + icon/shape), charts have table alternatives | axe-core: 0 serious/critical violations on every page (component + E2E); manual keyboard smoke test |
| NFR-003 | Performance | On seed data on a laptop: API p95 < 300 ms for list/detail endpoints; dashboard interactive < 2 s from a warm start; reset (reseed + train + score) < 60 s | Timing test script recorded in VERIFICATION_REPORT |
| NFR-004 | Reliability | Graceful degradation: external provider failure never breaks pages; missing model returns 503 with guidance; the UI catches errors per section | Tests for outage, missing model, 404/409/422 paths |
| NFR-005 | Maintainability | ruff lint + format, mypy (strict on `app/`), ESLint, `tsc --noEmit`; backend line coverage ≥ 80% | CI-equivalent `make verify` |
| NFR-006 | Observability | Structured JSON logs with request id, method, path, status, and duration; domain events logged; no secrets or raw CSV rows in logs | Unit test of the log formatter; log review |
| NFR-007 | Privacy | No personal data; personas are role labels; synthetic suppliers have fictional names | Data review; secret/PII scan |
| NFR-008 | Security | Input validation on all endpoints (Pydantic); upload size/type/row limits; CSV-injection escaping; parameterised SQL (ORM); restrictive CORS; security headers (CSP, X-Content-Type-Options, Referrer-Policy, X-Frame-Options); no secrets in the repo; dependency audit | Threat model mitigations tested; `make scan` |
| NFR-009 | Reproducibility | A fixed seed and as-of date give identical data, metrics, and scores across runs | Determinism tests (seed hash, metrics equality) |
| NFR-010 | Portability | Runs on macOS (verified) and should run on Linux; no Docker; single `make setup && make reset && make run` | Clean-install run recorded |
| NFR-011 | Offline operation | Fully functional with no network after install (fixture mode default) | Offline-mode test (provider network disabled) |
| NFR-012 | Truthfulness | No unverified performance claims anywhere; uncertainty language; synthetic labels; "heuristic, not GNN" | Content review checklist in TEST_STRATEGY |

## 10. Data Requirements
| ID | Requirement | Verification |
|---|---|---|
| DR-001 | Provenance: every supplier, shipment, observation, event, and relationship row has `source` (`synthetic_seed`, `fixture`, `csv_import`, `live_weather`) and `is_synthetic`; the UI shows a synthetic tag | Schema test; UI check |
| DR-002 | Schema: entities per DECISIONS §2.2 with PK/FK constraints, NOT NULL on required fields, CHECK constraints on enums and ranges (tier 1–3, severity 1–5, probability 0–1), indexes on FK and filter columns; managed by Alembic migrations | Migration from empty DB; constraint tests |
| DR-003 | Data quality: seed validation checks unique ids, valid FKs, expected ≥ order date, actual dates present only for delivered/delayed shipments, delay base rate between 10% and 35%, at least one critical demo scenario | `tests/unit/test_seed_quality.py` |
| DR-004 | CSV import schema (TSD §CSV) with row-level validation and error report | API tests with valid/malformed samples |
| DR-005 | External events fixture is labelled `fixture` and synthetic, with a region/date/type/severity/title/source label | Fixture schema test |
| DR-006 | Retention: local SQLite file `backend/data/app.db` (git-ignored); reset wipes and rebuilds it; no backups of real data are needed; a demo snapshot can be rebuilt deterministically | Reset test |
| DR-007 | No real, confidential, or personal data in the repository or database | Scan + review |

## 11. ML Requirements
| ID | Requirement |
|---|---|
| MLR-001 | **Target/unit/horizon:** shipment-level binary `is_delayed` (delay > `DELAY_THRESHOLD_DAYS`=2); scored as of the order date; horizon = order date → expected date. Supplier risk = reference-order score (ADR-003). |
| MLR-002 | **Leakage controls:** features use only information timestamped ≤ the order date. Supplier history features exclude the current shipment and any shipment not delivered by the order date. External features use events with `event_date` ≤ the order date. No outcome-derived fields (`actual_date`, `status`) are used as features. A unit test asserts point-in-time correctness. |
| MLR-003 | **Split:** time-ordered by order date over completed shipments: train ≈ first 60%, validation next 20%, test last 20%, with the boundary dates recorded. Preprocessing is fitted only inside the train `Pipeline`. |
| MLR-004 | **Baselines:** `baseline_dummy` (prior) and `baseline_supplier_history` (smoothed point-in-time supplier delay rate). |
| MLR-005 | **Candidates:** logistic regression (balanced) and Random Forest (balanced_subsample); class imbalance handled by class weights inside the pipeline; missing values by median imputation inside the pipeline. |
| MLR-006 | **Metrics:** precision, recall, F1 at the chosen threshold; PR-AUC (average precision); ROC-AUC; Brier score; confusion matrix; 10-bin reliability table; base rate. Accuracy is reported only alongside these. |
| MLR-007 | **Threshold:** chosen on validation to maximise F1; stored in metadata; applied unchanged to test. |
| MLR-008 | **Calibration:** the champion is calibrated with a sigmoid on the validation slice; Brier score and reliability bins are reported before and after on test. |
| MLR-009 | **Explainability:** per-assessment local factors by occlusion (replace each feature with its training median/mode and record the probability change); top 5 by absolute change; global importance by permutation on validation. Labelled "approximate". |
| MLR-010 | **Registry metadata:** version (`v<YYYYMMDD>-<hash8>`), model type, trained_at, seed, feature list, split boundary dates, row counts, class balance, dataset SHA-256, threshold, metrics, library versions. |
| MLR-011 | **Determinism:** the same seed and data give byte-identical `evaluation_report.json` apart from the `trained_at` timestamp (tested). |
| MLR-012 | **Limitations/drift:** the evaluation report and About page state: synthetic data only; no drift monitoring beyond a displayed feature summary; performance does not transfer to real suppliers; the composite index is not a probability. |
| MLR-013 | **Forecast evaluation:** exponential smoothing vs naive last-value, MAE on the last 8 weeks per supplier, with the aggregate reported. |
| MLR-014 | **Anomaly thresholds:** robust z > 3.5 and the cold-chain 2–8 °C rule (ADR-006), configurable, with unit tests on the boundary values. |

## 12. Human-in-the-Loop Workflow and Prohibited Actions
1. The system scores entities → creates alerts with a **recommended** action.
2. A human reviewer opens the alert, sees the evidence and limitations, chooses an action, assigns an owner, and adds a note (required for mitigate and for dismissing a high/critical alert).
3. Status moves `open → in_review → resolved | dismissed`. A resolved or dismissed alert can be reopened by a risk_manager.
4. Every change is written to `audit_events`.

**Prohibited (not implemented, not callable):** placing or cancelling orders; switching or deactivating suppliers; payments; contract changes; sending messages to suppliers; any action triggered without a human. The "mitigate" action stores a human-written plan only.

## 13. Success Metrics (demo-scope, measured on synthetic data)
| Metric | Formula | Target |
|---|---|---|
| Champion beats the simple baseline | PR-AUC(champion, test) − PR-AUC(baseline_supplier_history, test) | > 0, reported as measured; if ≤ 0 the result is reported honestly, not hidden |
| Champion beats chance | PR-AUC(champion) / base rate | > 1.5 on the synthetic test set |
| Forecast vs naive | MAE_naive − MAE_ses (aggregate) | reported as measured |
| Requirement traceability | Verified requirements / total Must requirements | 100% of Must at the release candidate |
| Accessibility | serious+critical axe violations | 0 |
| Demo reliability | Successful rehearsals from reset / attempts | 2 of 2 consecutive |
| Review coverage | Mutating actions with an audit event / mutating actions | 100% (tested) |

These are **not** claims about real supply chains.

## 14. Scope (MoSCoW)
- **Must:** FR-001…FR-023, all NFRs, DR-001…DR-007, MLR-001…MLR-014.
- **Should:** FR-024 global audit page.
- **Could:** FR-025 live weather adapter.
- **Won't (this capstone):** LSTM/Transformer forecasters, NLP/sentiment on news or social media, a trained GNN, multi-user auth/SSO, cloud deployment, real supplier data, automatic actions.

## 15. Acceptance Test Summary and Definition of Done
A requirement is **Done** when: (1) it is implemented at the paths in `docs/REQUIREMENTS_TRACEABILITY.md`; (2) its tests exist and pass under `make verify`; (3) the traceability row is set to Verified with evidence; (4) no Critical/High defect is open in its scope. The release candidate is done when the full regression gate (master prompt §10) passes and is recorded in `docs/VERIFICATION_REPORT.md`, and the demo script runs end-to-end from reset twice.

## 16. Open Questions (resolved from evidence)
| Question | Resolution | Evidence |
|---|---|---|
| Which repository folder? | `~/Desktop/Captone/Web-App` | ADR-001 |
| Real dataset available? | No; synthetic only | REPOSITORY_AUDIT §5 |
| Which deep models to build? | None for the demo; documented as future work | ADR-004/005/007; Week3 Feature List |
| Response categories basis? | NIST SP 800-161r1 identify/assess/respond structure | Week2 Ref [3]; Week3 §2 |
| Authentication? | Demo personas only | ADR-008 |
