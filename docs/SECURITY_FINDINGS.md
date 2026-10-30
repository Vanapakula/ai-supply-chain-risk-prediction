# Security Review Findings

| Field | Value |
|---|---|
| Version | 1.0 |
| Date | 2026-10-29 |
| Reviewer role | security-reviewer (read-only review + scans) |
| Scope | `backend/`, `frontend/`, repository root; threat model in `docs/THREAT_MODEL.md` |

This file is the per-phase findings log that `Plan.md` gate tasks `TASK-P*-94` and `TASK-P7-06` call for. Earlier phases were reviewed retrospectively in one pass on 2026-10-29 because all phases were completed in a single working session; the scans below were run on the final code.

## 1. Scans run (evidence in `docs/VERIFICATION_REPORT.md` §1 and §8)
| Check | Tool | Result |
|---|---|---|
| Secrets in repository | `backend/scripts/scan_secrets.py` (private keys, cloud/API tokens, generic `secret=` assignments, un-ignored `.env`) | 0 findings in 141 files |
| Python dependency CVEs | `uv export --locked --no-dev` → `pip-audit --strict` | No known vulnerabilities |
| npm runtime dependency CVEs | `npm audit --omit=dev --audit-level=high` | 0 vulnerabilities |
| Insecure code patterns | `ruff check app --select S` (bandit rule set) | clean after fix D-02 |
| Security headers / CORS / error bodies | `tests/api/test_mutations.py` T-SEC-005/006/009 | pass |
| Upload limits and CSV injection | T-SEC-007, T-UNIT-007, T-API-018 | pass |
| Persona/role enforcement on every `/api` route | T-CON-003, T-UNIT-008, T-API-010 | pass |

## 2. Findings
| ID | Phase found | Severity | Finding | Resolution |
|---|---|---|---|---|
| SF-01 | 2 | Medium | `joblib.load` deserialises a pickle; a tampered artifact could execute code. | Mitigated: artifact loaded only from the resolved `ARTIFACTS_DIR`, only when its embedded version matches the active `model_versions` row written by this app's own training; directory is git-ignored. Residual risk accepted for a local demo (THREAT_MODEL T3). |
| SF-02 | 3 | Medium | Persona header is trivially spoofable. | By design (ADR-008) and labelled "not real authentication" in the UI, README and About page. Out of scope: real auth. |
| SF-03 | 3 | Low | CSV error report could carry spreadsheet formulas from user input. | Fixed in design: cells starting with `= + - @ \t \r` are prefixed with `'` (`csv_import.escape_cell`, T-UNIT-007). |
| SF-04 | 3 | Low | Uploaded filename could contain path separators. | `safe_filename()` keeps the basename and strips unsafe characters (tested). |
| SF-05 | 7 | Low | Seven `assert` statements in application code (stripped under `python -O`). | Replaced with explicit guards (BLOCKERS D-02). |
| SF-06 | 8 | Low | SPA catch-all could serve files outside `frontend/dist` via `..`. | Guarded with `is_relative_to(FRONTEND_DIST)`; `/api/*` never falls through to the SPA. |
| SF-07 | 8 | Info | `/docs` and `/redoc` (FastAPI's built-in API docs) are served without CSP because Swagger UI loads from a CDN. | Accepted for a local demo; the app's own pages carry the strict CSP. Disable the docs routes before any non-local deployment. |
| SF-08 | 9 | Info | SQLite single file, no encryption at rest, no TLS, no rate limiting. | Out of scope (THREAT_MODEL §out-of-scope); data is synthetic. |

No Critical or High findings are open.

## 3. Privacy review
- No personal data: suppliers and company names are fictional; personas are role labels, not people.
- CSV import requires an explicit `confirm_synthetic=true` attestation; imported rows are flagged `is_synthetic`.
- Logs are allow-listed (`logging_config.py`): no headers, bodies, note text or CSV rows are ever logged. Audit `details` pass through `SAFE_DETAIL_KEYS`.
- `.env` is git-ignored and no secret is required by any feature.
