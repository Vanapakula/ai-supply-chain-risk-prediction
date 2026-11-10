# Requirements Traceability Matrix

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Living document — statuses reflect command evidence in `docs/VERIFICATION_REPORT.md` |
| Owner | Shravani Vanapakula (maintained by Claude Code, integration-lead role) |
| Last updated | 2026-10-29 (release candidate + hardening pass) |

**Status values:** Planned · In Progress · Verified (tests pass + evidence recorded) · Blocked · Deferred.
Paths are relative to the repository root. Backend test IDs are encoded in test-function names (e.g. `test_t_api_010_…` ⇒ T-API-010). Frontend/E2E IDs are listed in §6.

Abbreviations: **BT** = `backend/tests`, **FE** = `frontend/src`, **E2E** = `frontend/e2e`, **VR** = `docs/VERIFICATION_REPORT.md`.

## 1. Coverage Summary
| Type | Total | Verified | Verified | Deferred | Blocked |
|---|---|---|---|---|---|
| FR | 25 | 25 | 0 | 0 | 0 |
| NFR | 12 | 12 | 0 | 0 | 0 |
| DR | 7 | 7 | 0 | 0 | 0 |
| MLR | 14 | 14 | 0 | 0 | 0 |
| **Total** | **58** | **58 (100 %)** | 0 | 0 | 0 |

"Verified" means: implemented at the listed paths, the listed tests pass under `make verify` (run 2026-10-29 20:21 PDT, exit 0), and the demo rehearsal from reset exercised the demo step. FR-025 (live weather) is verified with mocked HTTP only; a live call was not made (offline-first). NFR-001 and NFR-010 are verified by rehearsal and clean install rather than automated tests.

## 2. Functional Requirements
| ID | Source / rationale | Design | Implementation | Tests | Demo step | Status | Evidence |
|---|---|---|---|---|---|---|---|
| FR-001 Dashboard | Week1 to-be state | SDD §5; TSD §6 #4 | `backend/app/api/system.py::dashboard`; `FE/pages/Dashboard.tsx` | T-API-003; T-FE dashboard; T-E2E-001 | 2 | Verified | BT pass (VR §3) |
| FR-002 Supplier registry | Rank by supplier | TSD §6 #5 | `backend/app/api/entities.py::list_suppliers`; `FE/pages/Suppliers.tsx` | T-API-004; T-E2E-001 | 3 | Verified | BT pass |
| FR-003 Supplier detail | Drill-down | TSD §6 #6–7 | `entities.py::get_supplier`, `supplier_trend`; `FE/pages/SupplierDetail.tsx` | T-API-005; T-E2E-001 | 3–5 | Verified | BT pass |
| FR-004 Shipment list | Rank by shipment | TSD §6 #8 | `entities.py::list_shipments`; `FE/pages/Shipments.tsx` | T-API-006 | J2 | Verified | BT pass |
| FR-005 Shipment detail | Shipment evidence | TSD §6 #9 | `entities.py::get_shipment`; `FE/pages/ShipmentDetail.tsx` | T-API-006; `test_overdue_shipments_are_observed_not_predicted` | J2 | Verified | BT pass |
| FR-006 Risk scoring | Core | ADR-003/009; TSD §11 | `backend/app/services/scoring.py`, `services/risk.py` | T-UNIT-001/002; T-API-007/008 | 5 | Verified | BT pass |
| FR-007 Training pipeline | Classical ML | ADR-004; TSD §10 | `backend/app/ml/train.py`, `ml/metrics.py`, `ml/registry.py`, `scripts/train.py` | T-ML-004…012 | 6 | Verified | BT pass |
| FR-008 Model evaluation page | Honest comparison | TSD §10.4 | `backend/app/api/data.py::model_evaluation`; `FE/pages/ModelEvaluation.tsx` | T-API-017; T-E2E model | 6 | Verified | BT pass |
| FR-009 Trend/forecast | Week3 forecasting | ADR-005 | `backend/app/services/forecast.py`; `FE/components/charts/Charts.tsx` | T-UNIT-004; T-ML-014; T-API-005 | 4 | Verified | BT pass |
| FR-010 Anomaly detection | Ref [4] | ADR-006 | `backend/app/services/anomaly.py`; `entities.py::list_anomalies` | T-UNIT-003; T-ML-015; T-API-015 | 4 | Verified | BT pass |
| FR-011 External signals | Refs [5], [8] | ADR-010 | `backend/app/services/signals/{base,fixture,openmeteo,service}.py`; `data.py` signal routes; `FE/pages/DataPage.tsx` | T-UNIT-012/013; T-API-016/023; T-E2E outage | 4, 10 | Verified | BT pass |
| FR-012 Supplier network | Refs [7], [12] | ADR-007 | `backend/app/services/network.py`; `entities.py::get_network`; `FE/pages/SupplierDetail.tsx` (upstream/downstream lists); `FE/components/ExplainPanel.tsx` (network component). Dedicated `/network` page removed 2026-11-10 (DECISIONS) | T-UNIT-005; T-API-014; T-E2E supplier detail | 4 | Verified (descoped) | BT pass |
| FR-013 Explanation panel | Explainability | MLR-009; TSD §11 | `backend/app/ml/explain.py`; `views.py::assessment_out`; `FE/components/ExplainPanel.tsx` | T-ML-010; T-API-005 | 5 | Verified | BT pass |
| FR-014 Alert generation | Prediction → response | TSD §11 | `scoring.py::_upsert_alerts` | T-API-009 | 7 | Verified | BT pass |
| FR-015 Review workflow | Human-in-the-loop | PRD §12; TSD §6 transitions | `backend/app/services/alerts.py` (effective-action rule, DB-level optimistic lock); `api/alerts.py`; `FE/components/ReviewForm.tsx`, `FE/pages/AlertDetail.tsx` | T-UNIT-014; T-API-010/011; `test_review_fixes.py` (H1, H2, M1); T-E2E-001 | 7 | Verified | BT pass |
| FR-016 Audit history | Prove human review | SDD §11 | `backend/app/services/audit.py`; `api/alerts.py::list_audit` | T-API-012/013 | 8 | Verified | BT pass |
| FR-017 CSV import | Data intake | ADR-013; TSD §8 | `backend/app/services/csv_import.py`; `data.py::import_shipments`; `FE/components/CsvUploadForm.tsx` | T-UNIT-006/007; T-API-018; T-SEC-007; T-E2E csv | 9 | Verified | BT pass |
| FR-018 Sample data | Reproducible demo | DR-003 | `backend/app/seed/generator.py`; `backend/data/samples/*.csv` | T-UNIT-010; T-API-019 | 1, 9 | Verified | BT pass |
| FR-019 Demo reset | Resettable demo | ADR-012 | `backend/app/services/demo.py`; `scripts/reset_demo.py`; `make reset` | T-API-020; T-PERF-002 | 1 | Verified | BT pass; reset 1.19 s |
| FR-020 Disclaimer & labels | Truthfulness | PRD §1 | `backend/app/constants.py::DISCLAIMER`; `FE/components/Layout.tsx` | T-API-002/021; T-E2E banner | 2, 11 | Verified | BT pass |
| FR-021 Persona switcher | Audit actor + RBAC | ADR-008 | `backend/app/security.py`; `main.py` router dependency; `FE/context.tsx` | T-UNIT-008; T-CON-003; T-API-010 | 7 | Verified | BT pass |
| FR-022 Health/ready/meta | Operability | TSD §12 | `api/system.py`; SPA serving in `main.py` | T-API-001/002; T-API-024 | 1 | Verified | BT pass |
| FR-023 No autonomous actions | Safety | PRD §12 | absence of routes; contract test | T-CON-002 | 11 | Verified | BT pass |
| FR-024 Global audit page | Oversight | TSD §7 | `FE/pages/AuditLog.tsx` | T-API-013 | 8 | Verified | BT pass |
| FR-025 Live weather adapter | Optional | ADR-010 | `services/signals/openmeteo.py` | T-UNIT-013 (mocked HTTP) | optional | Verified | BT pass; live call not exercised (offline-first) |

## 3. Non-Functional Requirements
| ID | Design | Implementation | Tests / checks | Status | Evidence |
|---|---|---|---|---|---|
| NFR-001 Usability | SDD §5 | plain-language labels across `FE/` | demo rehearsal | Verified | — |
| NFR-002 Accessibility | SDD §5 | `FE/components/*` (RiskBadge shapes, chart tables, focus styles) | T-FE axe tests; T-E2E axe; manual keyboard | Verified | — |
| NFR-003 Performance | TSD §12 | — | T-PERF-001/002 `backend/scripts/perf_check.py` | Verified | worst p95 83.2 ms; reset 1.19 s (VR) |
| NFR-004 Reliability | SDD §13 | error envelope `main.py`; fallback `signals/service.py`; `FE/components/ErrorBoundary.tsx` | T-API-001/008/016/023; T-FE-SHELL (error boundary) | Verified | BT pass |
| NFR-005 Maintainability | TSD §14 | ruff, mypy strict, ESLint, tsc | `make lint typecheck`; coverage ≥ 80 % | Verified | backend 97 % coverage |
| NFR-006 Observability | SDD §11 | `backend/app/logging_config.py`; request-id middleware (logs before context reset; tracebacks) | T-UNIT-009; `test_m2_request_id_and_headers_on_500` | Verified | BT pass |
| NFR-007 Privacy | THREAT_MODEL | synthetic data only; `confirm_synthetic` | T-UNIT-010; T-API-018/021 | Verified | BT pass |
| NFR-008 Security | THREAT_MODEL | validation, limits, escaping, CSP/headers, CORS, persona checks; artifact SHA-256 + threshold check before unpickling | T-SEC-001…009; T-CON-003; `test_m5_tampered_artifact_is_refused`, `test_m7_threshold_mismatch_is_refused` | Verified | BT pass; pip-audit clean; secret scan 0 findings |
| NFR-009 Reproducibility | ADR-012 | fixed seed and as-of date | T-UNIT-011; T-ML-012; T-API-020 | Verified | BT pass |
| NFR-010 Portability | ADR-002 | Makefile, uv, npm; no Docker | clean `make setup` | Verified | — |
| NFR-011 Offline | ADR-010 | fixture provider default | T-API-023 (sockets blocked) | Verified | BT pass |
| NFR-012 Truthfulness | PRD §13 | limitations in report, UI copy | T-ML-013; content checklist (TEST_STRATEGY) | Verified | BT pass |

## 4. Data Requirements
| ID | Implementation | Tests | Status | Evidence |
|---|---|---|---|---|
| DR-001 Provenance | `models.py` `source`/`is_synthetic` columns and `dataset_info` table; `services/dataset.py`; `csv_import.py` sets `csv_import` | T-API-021; T-UNIT-010; T-DATA-001…006 (`test_dataset_pack.py`); `test_meta_reports_active_dataset` | Verified | BT pass |
| DR-002 Schema & constraints | `backend/app/models.py`; `migrations/versions/0001_initial_schema.py`, `0002_…py` | T-API-022; `test_migration_matches_models`; whole suite on PostgreSQL (`make test-postgres`) | Verified | BT pass |
| DR-003 Data quality | `seed/generator.py` | T-UNIT-010/011 | Verified | base rate in [0.10, 0.35] asserted |
| DR-004 CSV schema | `services/csv_import.py` | T-UNIT-006; T-API-018 | Verified | BT pass |
| DR-005 Event fixture | `data/fixtures/external_events.json`; `scripts/build_fixture.py` | T-UNIT-012 | Verified | BT pass |
| DR-006 Retention/reset | `services/demo.py`; `make clean-data` | T-API-020 | Verified | BT pass |
| DR-007 No real data | generator + fixture are fictional | `scripts/scan_secrets.py`; review | Verified | scan 0 findings |

## 5. ML Requirements
| ID | Implementation | Tests | Status | Evidence |
|---|---|---|---|---|
| MLR-001 Target/unit/horizon | `ml/features.py::labeled_shipments` (with censoring control) | T-ML-001 | Verified | BT pass |
| MLR-002 Leakage controls | `ml/features.py` point-in-time stats; label-knowable date independent of the label (review M6) | T-ML-002/003; T-ML-001 | Verified | features from "world as of order date" identical |
| MLR-003 Time split + embargo | `ml/train.py::time_split` | T-ML-004 | Verified | BT pass |
| MLR-004 Baselines | `ml/train.py` (`baseline_dummy`, `baseline_supplier_history`) | T-ML-006 | Verified | BT pass |
| MLR-005 Candidates | `ml/train.py::_candidates` | T-ML-005/006 | Verified | BT pass |
| MLR-006 Metrics | `ml/metrics.py` | T-ML-006/007 | Verified | BT pass |
| MLR-007 Threshold | `ml/metrics.py::best_f1_threshold` | T-ML-008 | Verified | BT pass |
| MLR-008 Calibration | `ml/train.py` (sigmoid, FrozenEstimator) | T-ML-009 | Verified | BT pass |
| MLR-009 Explanations | `ml/explain.py` | T-ML-010 | Verified | BT pass |
| MLR-010 Registry metadata | `ml/train.py`, `ml/registry.py`, `model_versions` table | T-ML-011 | Verified | BT pass |
| MLR-011 Determinism | seeds, `n_jobs=1` | T-ML-012; T-UNIT-011 | Verified | BT pass |
| MLR-012 Limitations | `ml/train.py::LIMITATIONS`; `scoring.py::BASE_LIMITATIONS` | T-ML-013 | Verified | BT pass |
| MLR-013 Forecast evaluation | `services/forecast.py::evaluate_all` | T-ML-014 | Verified | BT pass |
| MLR-014 Anomaly thresholds | `services/anomaly.py`; config `ANOMALY_Z_THRESHOLD`, `COLD_CHAIN_*` | T-ML-015; T-UNIT-003 | Verified | BT pass |

## 6. Frontend and E2E Test Index
Frontend unit tests (`frontend/src/test/*.test.tsx`, Vitest + Testing Library + axe-core, 33 tests) are grouped by `describe` block:

| ID | Block | Covers | Requirements |
|---|---|---|---|
| T-FE-SHELL | App shell | disclaimer + persona note on every route; 404; degraded banner; persona persisted and sent as `X-Demo-User`; About page axe clean | FR-020, FR-021, FR-011, NFR-002 |
| T-FE-API | API client | error envelope → `ApiError`; no header for viewer; query building | FR-021, NFR-004 |
| T-FE-BADGE | RiskBadge | text + distinct shape per band, not colour alone | NFR-002 |
| T-FE-STATE | DataState | loading / error with Retry / empty / success | FR-001…FR-005 (states) |
| T-FE-CHART | Charts | data-table alternatives; legend lists series and bands | FR-009, NFR-002 |
| T-FE-EXPLAIN | ExplainPanel | probability, index, factors, evidence links, limitations; overdue-shipment wording | FR-013, NFR-012 |
| T-FE-REVIEW | ReviewForm | allowed actions/transitions only; read-only personas; mitigate needs note; version sent; 409 reload; 403 inline; axe clean | FR-015, FR-021 |
| T-FE-CSV | CsvUploadForm | synthetic confirmation required; counts, row errors, error-report link; 415 message; disabled for non-importers | FR-017, NFR-007 |
| — | Pagination / SortableHeader | aria-sort, paging | FR-002, FR-004, NFR-002 |

Playwright E2E (`frontend/e2e/*.spec.ts`, Chromium, 18 tests incl. per-page axe scans) against a real server with a fresh reset:

| ID | Spec title | Demo step | Requirements |
|---|---|---|---|
| T-E2E-001 | triage Northwind: explain the risk, escalate, then record a mitigation plan | 2–8 | FR-001/002/003/013/014/015/016 |
| T-E2E-002 | model evaluation numbers match the generated report | 6 | FR-008 |
| T-E2E-003 | malformed CSV upload shows row-level errors | 9 | FR-017 |
| T-E2E-004 | simulated external outage shows the degraded banner and the app keeps working | 10 | FR-011, NFR-004 |
| T-E2E-005 | the synthetic-data disclaimer is visible on every route | 2, 11 | FR-020 |
| T-A11Y-001 | per-page axe scans (12 pages): no serious/critical violations | all | NFR-002 |
| T-A11Y-002 | keyboard: skip link works and network nodes are selectable with Enter | 4 | NFR-002, FR-012 |
| T-A11Y-003 | no horizontal page scroll at 375 px | — | NFR-002 |

## 7. Final Status
All 58 requirements are **Verified** at the release candidate (2026-10-29). Evidence: `docs/VERIFICATION_REPORT.md` (command log of `make verify`, perf check, clean install, demo rehearsal). Deferred scope (not requirements of this demo, recorded as Won't in PRD §14): LSTM/Transformer forecasters, NLP of news/social media, a trained GNN, production authentication, cloud deployment.

## 8. Hardening pass (2026-10-29)
Added after the release candidate at the owner's request. Backend: 26 new tests (`tests/api/test_review_fixes.py`, `tests/unit/test_dataset_pack.py`), 159 total, 95.8 % coverage; the same suite passes on PostgreSQL 17 (`make test-postgres`). Defects fixed are listed in `docs/BLOCKERS.md` D-08…D-20 and the plan's Phase 10. Frontend and E2E counts are in `docs/VERIFICATION_REPORT.md` §12.
