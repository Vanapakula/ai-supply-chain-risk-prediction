# Threat Model

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Approved for implementation |
| Owner | Shravani Vanapakula (prepared by security-reviewer role) |
| Last updated | 2026-10-22 |
| Method | STRIDE per trust boundary; likelihood/impact rated Low/Medium/High for a **local, single-user capstone demo** |
| Related | `docs/PRD.md` (NFR-008, DR-007, FR-021, FR-023), `docs/DECISIONS.md` (ADR-002, ADR-008, ADR-010, ADR-013), `docs/TEST_STRATEGY.md` (T-SEC-*) |

## 1. System Context and Scope
The system runs on one laptop. The FastAPI backend (port 8000) serves the REST API and the built React SPA. Data lives in a local SQLite file (`backend/data/app.db`), model artifacts in `backend/artifacts/`, fixtures and samples in `backend/data/`. The only optional outbound call is to Open-Meteo, and only when `EXTERNAL_SIGNALS_MODE=live`. Production deployment, multi-user authentication, and internet exposure are **out of scope**. The controls are sized for a demo but are designed so that the obvious attack paths are closed anyway.

```mermaid
flowchart LR
  U[Browser / demo user] -- "HTTP :8000 (TB1)" --> API[FastAPI app]
  F[(Untrusted CSV file)] -- "multipart upload (TB5)" --> API
  API -- "SQLAlchemy (TB2)" --> DB[(SQLite app.db)]
  API -- "read/write (TB3)" --> FS[(artifacts/ + data/fixtures)]
  API -- "HTTPS, live mode only (TB4)" --> OM[Open-Meteo API]
```

## 2. Assets
| ID | Asset | Why it matters |
|---|---|---|
| AS-1 | Audit trail (`audit_events`) | Proves human review (FR-016); tampering undermines the core HITL claim |
| AS-2 | Alerts and review decisions | Human decisions and notes (FR-015) |
| AS-3 | Risk assessments and model artifacts | Integrity of what reviewers see; a tampered model misleads |
| AS-4 | Evaluation report | Honest metrics (NFR-012); falsification is a Critical defect |
| AS-5 | Synthetic dataset and fixtures | Reproducibility (NFR-009) |
| AS-6 | Host machine | The demo must not become a path to compromise the laptop |
| AS-7 | Developer secrets (none required) | `.env` must never be committed |

## 3. Actors
| Actor | Trust | Notes |
|---|---|---|
| Demo personas (`planner`, `analyst`, `risk_manager`, `demo_admin`) | Semi-trusted; **identity is self-asserted** via the `X-Demo-User` header (ADR-008) | Role matrix limits the actions available; not real authentication |
| Anonymous / viewer (no header) | Read-only | Can read but not mutate |
| Untrusted CSV file | Untrusted input | May be malformed, oversized, or carry formula-injection payloads |
| Untrusted external payload (Open-Meteo response) | Untrusted input | May be slow, malformed, or unavailable |
| Malicious local web page in the same browser | Untrusted | Could attempt CSRF/CORS abuse against `localhost:8000` |
| Supply-chain (dependency) attacker | Untrusted | Malicious or vulnerable package versions |

## 4. Trust Boundaries
| TB | Boundary | Data crossing |
|---|---|---|
| TB1 | Browser ↔ API | JSON requests, persona header, query params |
| TB2 | API ↔ SQLite | ORM queries |
| TB3 | API ↔ filesystem (artifacts, fixtures, samples) | `model.joblib`, `model_metadata.json`, `evaluation_report.json`, `external_events.json`, sample CSVs |
| TB4 | API ↔ Open-Meteo (optional) | HTTPS GET, JSON response |
| TB5 | CSV upload | Multipart file → parser → DB |

## 5. STRIDE Analysis

Ratings: L = Likelihood, I = Impact (in demo context).

### TB1 — Browser ↔ API
| ID | STRIDE | Threat | L | I | Mitigation / control | Test |
|---|---|---|---|---|---|---|
| T1-S | Spoofing | Anyone sets `X-Demo-User: demo_admin` | High | Medium | **Accepted, non-production by design.** The allow-list rejects unknown values (401); the UI and docs state "not real authentication"; the scope is local-only, bound to `127.0.0.1` by default | T-UNIT-008, T-API-010 |
| T1-T | Tampering | Mass assignment on PATCH alerts (e.g. setting `assessment_id`, `created_at`) | Medium | Medium | Pydantic request models with `extra="forbid"`; only `action`, `status`, `owner`, `version` accepted | T-API-010 |
| T1-T2 | Tampering | Lost update from concurrent review edits | Low | Medium | Optimistic locking via `version` → 409 | T-API-010 |
| T1-R | Repudiation | Reviewer denies a decision | Medium | High | Append-only `audit_events` with actor, timestamp, before/after; no update/delete routes | T-API-012, T-API-013 |
| T1-I | Info disclosure | Stack traces or internal paths in error bodies | Medium | Low | Global exception handler returns a generic message and request id; details are logged server-side only; `APP_ENV != dev` hides debug | T-SEC-009 |
| T1-I2 | Info disclosure | Cross-origin page reads API data | Low | Low | Restrictive CORS (`CORS_ORIGINS`, default only `http://localhost:5173` for dev); same-origin in demo mode | T-SEC-006 |
| T1-D | DoS | Huge `page_size` or expensive queries | Medium | Low | `page_size` ≤ 100 (422 above); indexed filter columns | T-API-004 |
| T1-E | Elevation | Non-admin calls `/admin/reset` or the outage toggle | Medium | Medium | `require_role("demo_admin")` dependency; contract test that every mutating route has a role dependency | T-API-020, T-CON-003 |
| T1-E2 | Elevation / CSRF | Malicious local page POSTs to `localhost:8000` | Low | Medium | Mutations require the custom `X-Demo-User` header, which forces a CORS preflight that disallowed origins fail; JSON-only bodies; `SameSite`-irrelevant (no cookies) | T-SEC-006 |
| T1-X | XSS | Notes or CSV values rendered in the UI execute script | Medium | Medium | React escapes text by default; no `dangerouslySetInnerHTML`; CSP `default-src 'self'` on served responses; ESLint rule `react/no-danger` | T-SEC-005, lint |
| T1-C | Clickjacking | Framing the UI to trick review clicks | Low | Low | `X-Frame-Options: DENY` and CSP `frame-ancestors 'none'` | T-SEC-005 |

### TB2 — API ↔ SQLite
| ID | STRIDE | Threat | L | I | Mitigation / control | Test |
|---|---|---|---|---|---|---|
| T2-T | Tampering | SQL injection via search, sort, or filter params | Medium | High | SQLAlchemy ORM with bound parameters; `sort`/`order` validated against allow-listed enums (never interpolated) | T-API-004 |
| T2-T2 | Tampering | Invalid data bypasses validation | Low | Medium | DB CHECK, NOT NULL, and FK constraints (DR-002) as a second line behind Pydantic | T-API-022 |
| T2-R | Repudiation | Audit rows edited directly | Low | High | No API path to modify audit; local file access is a residual risk (§7) | T-API-013 |
| T2-D | DoS | Locked DB during reset | Low | Low | Reset runs in a single transaction or rebuild; the UI shows an error and keeps the previous state | T-API-020 |

### TB3 — API ↔ Filesystem artifacts
| ID | STRIDE | Threat | L | I | Mitigation / control | Test |
|---|---|---|---|---|---|---|
| T3-T | Tampering / Elevation | **Pickle risk:** `joblib.load` of a malicious `model.joblib` executes code | Low | High | Artifacts are only (a) produced by this project's own `make train`, (b) loaded from the resolved `ARTIFACTS_DIR`, never from user input or upload; no endpoint accepts model files; the artifact SHA-256 is recorded in `model_metadata.json` and verified before load; `artifacts/` is git-ignored | T-SEC-008 |
| T3-T2 | Tampering | Path traversal via any filename/id parameter (e.g. `batch_id`) | Low | Medium | Ids are validated as integers or patterned strings; file paths are built from constants only; resolved paths are checked to stay under the base directory | T-SEC-008 |
| T3-I | Info disclosure | Evaluation report altered to show better metrics | Low | High | Report regenerated by `make reset`/`make train`; determinism test; the UI reads the same file the tests check | T-ML-012, T-E2E-004 |
| T3-T3 | Tampering | Fixture file edited with malformed events | Low | Low | Fixture schema validated at load; invalid fixture → provider `degraded` with a clear error | T-UNIT-012 |

### TB4 — API ↔ Open-Meteo (live mode only, FR-025)
| ID | STRIDE | Threat | L | I | Mitigation / control | Test |
|---|---|---|---|---|---|---|
| T4-S | Spoofing | Response from a spoofed endpoint | Low | Low | HTTPS with default certificate verification; fixed base URL from config (no user-supplied URLs → no SSRF) | T-UNIT-013 |
| T4-T | Tampering | Malformed or hostile JSON payload | Medium | Low | Response parsed into strict Pydantic models; values range-checked; failures → fallback to fixtures | T-UNIT-013 |
| T4-D | DoS | Slow or unavailable service hangs requests | Medium | Medium | 3-second timeout (`EXTERNAL_TIMEOUT_SECONDS`); refresh is explicit, not on the page-load path; fallback to the last good or fixture events; `degraded` status | T-UNIT-013, T-API-016, T-E2E-003 |
| T4-I | Info disclosure | Leaking internal data in outbound requests | Low | Low | Only region coordinates are sent; no keys needed; no supplier data sent | Review |

### TB5 — CSV upload
| ID | STRIDE | Threat | L | I | Mitigation / control | Test |
|---|---|---|---|---|---|---|
| T5-T | Tampering | Malformed rows corrupt data | High | Medium | Row-level validation (types, enums, dates, FK, duplicates); invalid rows rejected; valid rows inserted with `source='csv_import'` (ADR-013) | T-UNIT-006, T-API-018 |
| T5-E | Elevation (downstream) | **CSV/formula injection** in the error report opened in Excel | Medium | Medium | Cells starting with `= + - @ \t \r` are prefixed with `'` in `errors.csv` | T-UNIT-007, T-SEC-007 |
| T5-D | DoS | Oversized file or row bomb | Medium | Medium | `MAX_UPLOAD_BYTES` 1 MB (413), `MAX_UPLOAD_ROWS` 5,000 (422), content-type/extension check (415), streaming read with a byte cap | T-API-018, T-SEC-007 |
| T5-I | Info disclosure | Raw CSV contents written to logs | Medium | Low | Logs record batch id, counts, and error codes only — never row values | T-UNIT-009 |
| T5-P | Privacy | Real or confidential supplier/personal data uploaded into the demo | Medium | Medium | Upload requires the form field `confirm_synthetic=true` (UI checkbox: "I confirm this file contains only synthetic, non-confidential data"); missing → 422; DR-007 | T-API-018 |
| T5-R | Repudiation | Unattributed import | Low | Low | `import_batches.actor` + `import.completed` audit event | T-API-012 |
| T5-T2 | Tampering | Non-UTF-8 / BOM / encoding tricks | Medium | Low | Decode as UTF-8 (BOM-tolerant); a decoding failure → 422 with a message | T-API-018 |

### Cross-cutting
| ID | Threat | Mitigation / control | Test |
|---|---|---|---|
| X-1 | Secrets committed (`.env`, keys) | No secrets required; `.env` and `*.pem`, `*.key` git-ignored; `.env.example` holds safe defaults only; `scripts/scan_secrets.py` scans tracked files for key/token/private-key patterns | T-SEC-004 |
| X-2 | Vulnerable dependencies | Lockfiles (`uv.lock`, `package-lock.json`); `uvx pip-audit`; `npm audit --omit=dev --audit-level=high`; findings recorded in VERIFICATION_REPORT | T-SEC-002, T-SEC-003 |
| X-3 | Insecure code patterns | ruff `S` (bandit) rules in lint | T-SEC-001 |
| X-4 | Logs leak sensitive data | JSON logs exclude header values, bodies, and CSV rows; persona name only as actor | T-UNIT-009 |
| X-5 | Missing security headers | Middleware adds CSP, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY` | T-SEC-005 |
| X-6 | Autonomous harmful action | No order/supplier-switch/payment/contract/messaging endpoints; contract test on the prohibited verbs list (FR-023) | T-CON-002 |
| X-7 | Misleading output (integrity of decisions) | Uncertainty language, synthetic labels, index ≠ probability, limitations (NFR-012) | TEST_STRATEGY §12 checklist |

## 6. Control Summary Mapped to NFR-008
| Control | Where | Threats |
|---|---|---|
| Pydantic validation, `extra="forbid"`, enum-validated sort/order | `backend/app/schemas.py`, routers | T1-T, T2-T, T4-T |
| Upload limits + content-type + UTF-8 decode | `backend/app/services/csv_import.py`, `api/imports.py` | T5-D, T5-T2 |
| CSV injection escaping | `services/csv_import.py` | T5-E |
| ORM bound parameters, DB constraints | `app/models.py`, migrations | T2-T, T2-T2 |
| Persona allow-list + role matrix (**non-production**) | `app/security.py` | T1-S, T1-E |
| Restrictive CORS, custom-header requirement | `app/main.py`, `config.py` | T1-I2, T1-E2 |
| Security headers middleware | `app/main.py` | T1-X, T1-C, X-5 |
| Generic error handler + request id | `app/main.py`, `logging_config.py` | T1-I |
| Artifact load from `ARTIFACTS_DIR` only, SHA-256 check, no upload of models | `app/ml/registry.py` | T3-T |
| Timeout + strict parsing + fallback | `services/signals/openmeteo.py` | T4-* |
| Log redaction | `logging_config.py` | T5-I, X-4 |
| Secret scan, dependency audit, bandit rules | `scripts/scan_secrets.py`, `make scan` | X-1, X-2, X-3 |
| Bind to `127.0.0.1` by default | `Makefile` run target | T1-S |

## 7. Residual Risks
| ID | Residual risk | Rating | Rationale |
|---|---|---|---|
| R-1 | Persona identity is self-asserted; anyone with access can act as `demo_admin` | Medium (accepted) | Intentional for a single-user demo (ADR-008); documented in the UI and About page |
| R-2 | Anyone with local filesystem access can edit `app.db` or replace artifacts | Low (accepted) | Host-level trust is assumed; the SHA-256 check detects artifact replacement but not a coordinated metadata edit |
| R-3 | joblib/pickle deserialisation remains inherently unsafe for untrusted files | Low | Mitigated by never loading external artifacts; documented |
| R-4 | Dependency vulnerabilities discovered after the audit date | Low | Re-run `make scan` before each demo |
| R-5 | SQLite has no at-rest encryption | Low | Only synthetic data is stored (DR-007) |

## 8. Out of Scope
Production authentication and authorisation (SSO/OIDC, sessions, MFA), TLS termination, multi-tenant isolation, rate limiting at the network edge, WAF, at-rest encryption, backups of real data, privacy compliance for real personal data (none is processed), and hardening for internet exposure. These are required before any non-demo use and are listed as future work on the About page.

## 9. Verification
All T-SEC tests in `docs/TEST_STRATEGY.md` §7 (T-SEC-001…T-SEC-009), plus T-API-010/012/013/018/020, T-UNIT-007/008/009/013, and T-CON-002/003. Results and scan output are recorded in `docs/VERIFICATION_REPORT.md`. Any High/Critical finding blocks the phase (TEST_STRATEGY §9) unless it is recorded in `docs/BLOCKERS.md` with a justified workaround.
