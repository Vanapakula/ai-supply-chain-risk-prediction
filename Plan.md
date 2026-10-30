# Plan.md — AI Supply Chain Risk Prediction Capstone Demo

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Approved for execution |
| Owner | Shravani Vanapakula (coordinator: Claude Code `integration-lead`) |
| Last updated | 2026-10-22 |
| Inputs | `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md` (canonical names), `docs/PRD.md` (requirement IDs) |
| Total tasks | 179 (including 10 gate tasks per phase) |

> **Path reconciliation (2026-10-29):** the code was organised into fewer, larger modules than this plan first named (e.g. supplier/shipment/network routes live in `backend/app/api/entities.py`; backend tests are grouped by area in `backend/tests/{unit,api,ml,contract}`; frontend tests live in `frontend/src/test/` and `frontend/e2e/`). Every path and test ID below has been rewritten to the file that actually holds the work, and `docs/REQUIREMENTS_TRACEABILITY.md` carries the authoritative map.

## How to read this plan
- Task IDs: `TASK-P<phase>-<nn>`. Build tasks are numbered 01–89; the ten mandatory end-of-phase gate tasks are always **90–99**:
  90 traceability review · 91 architecture/API-contract review · 92 tests & coverage review · 93 lint/type/build · 94 security/privacy/secret scan · 95 accessibility review · 96 data-leakage & model-validity review · 97 debugging & defect correction · 98 rerun affected regression · 99 update documents/decision/blocker logs and evidence.
- Gate tasks that do not apply to a phase are kept and marked **N/A with a reason**; they are never silently dropped.
- Status values: Pending, In Progress, Done, Blocked, Deferred.
- A phase passes only when task 99 is Done and no Critical/High defect is open in its changed scope.
- Every task uses the bounded repair loop (master prompt §9): at most 3 focused repair cycles, then record in `docs/BLOCKERS.md`, mark Blocked, continue independent work, revisit at the phase gate.
- Paths, endpoints, tables, env vars, and Make targets are exactly those of `docs/DECISIONS.md` §2. Any deviation requires an ADR or an Interface Change Request (`docs/INTERFACE_CHANGE_REQUESTS.md`).

## Ownership of shared files
Only `integration-lead` (the coordinator) may write: `backend/app/models.py`, `backend/app/schemas.py`, `backend/migrations/**`, `backend/app/api/__init__.py` (router registry), `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `frontend/package-lock.json`, `docs/openapi.json`, `frontend/src/api/schema.d.ts` (generated), `Makefile`, `Plan.md`. Other agents request changes through an Interface Change Request.

## Agent scopes (default)
| Agent | Default exclusive write scope |
|---|---|
| repo-auditor | `docs/REPOSITORY_AUDIT.md` |
| product-architect | `docs/PRD.md`, `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/DEMO_SCRIPT.md` |
| system-architect | `docs/SDD.md`, ADR proposals (merged by coordinator into `docs/DECISIONS.md`) |
| technical-designer | `docs/TSD.md` |
| backend-engineer | `backend/app/{main,config,db,logging_config,security}.py`, `backend/app/api/*.py` (except `__init__.py`), `backend/app/services/**` (except `risk.py`, `scoring.py`), `backend/scripts/{reset_demo,scan_secrets}.py` |
| ml-data-engineer | `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/{risk,scoring}.py`, `backend/data/**`, `backend/scripts/train.py` |
| frontend-engineer | `frontend/src/**` except tests, `frontend/src/test/**`, and generated `schema.d.ts` |
| qa-engineer | `backend/tests/**`, `frontend/src/**/*.test.ts(x)`, `frontend/src/test/**`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py` |
| security-reviewer | `docs/THREAT_MODEL.md`, `docs/SECURITY_FINDINGS.md` (read-only elsewhere) |
| integration-lead | shared files above, root files, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/INTERFACE_CHANGE_REQUESTS.md`, `docs/VERIFICATION_REPORT.md` |

Within a phase a task's listed scope overrides the default; the per-phase conflict matrix shows that concurrently runnable tasks never overlap.

## Phase overview
| Phase | Title | Build tasks | Gate tasks | Entry criterion |
|---|---|---|---|---|
| 0 | Discovery and baselining | 5 | 10 | — |
| 1 | PRD, SDD, TSD, ADRs, traceability, demo design | 10 | 10 | TASK-P0-99 Done |
| 2 | Repository foundation, configuration, database, synthetic seed data | 8 | 10 | TASK-P1-99 Done |
| 3 | Backend domain APIs and audit workflow | 11 | 10 | TASK-P2-99 Done |
| 4 | Data validation, features, baseline ML, evaluation, inference contract | 9 | 10 | TASK-P3-99 Done |
| 5 | Frontend shell, dashboard, suppliers, shipments, alerts, review workflow | 9 | 10 | TASK-P4-99 Done |
| 6 | Forecast, anomaly, external-signal, and supplier-network demo modules | 9 | 10 | TASK-P5-99 Done |
| 7 | Explainability, accessibility, security, observability, resilience | 7 | 10 | TASK-P6-99 Done |
| 8 | Integration, E2E, performance, demo rehearsal, documentation | 5 | 10 | TASK-P7-99 Done |
| 9 | Final full regression and release candidate | 6 | 10 | TASK-P8-99 Done |

## Critical path
P0 → P1 (documentation gate) → P2 foundation (schema serialized) → P3 backend APIs + contract → P4 ML + scoring → P5 frontend core (against `docs/openapi.json`) → P6 signal modules (backend parallel by module, then contract, then UI) → P7 cross-cutting quality → P8 E2E + rehearsal → P9 release candidate.

## Phase 0: Discovery and baselining

Read-only discovery and the repository audit.

### Write-scope conflict matrix (Phase 0)

| Task | Write scope |
|---|---|
| P0-01..03 | none (read-only) / scratchpad |
| P0-04 | `.git/` (repository root) |
| P0-05 | `docs/REPOSITORY_AUDIT.md` |

Tasks ran sequentially; no overlap.

### TASK-P0-01: Run read-only repository discovery
- Objective: Establish verified facts about the working directory, Git state, and existing files.
- Requirement IDs: NFR-012
- Preconditions: None
- Owner agent: repo-auditor
- Exclusive write scope: None (read-only)
- Read-only dependencies: `~/Desktop/Captone/`, `~/Web-App`
- Exact paths to inspect: `~/Web-App`, `~/Desktop/Captone/Web-App`, Git root
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the master-prompt §3 discovery commands; record outputs.
- Why this approach: Repository is the source of truth.
- Inputs and outputs: In: filesystem. Out: findings for audit.
- Edge/error states: `~/Web-App` missing → use `~/Desktop/Captone/Web-App` (ADR-001).
- Security/privacy checks: No writes; no git commands against home repo beyond read-only status.
- Tests to add or update: None.
- Commands to verify: `pwd; git rev-parse --show-toplevel; ls -la ~/Web-App; ls -laR ~/Desktop/Captone`
- Acceptance criteria: Facts recorded with evidence in `docs/REPOSITORY_AUDIT.md` §1–3.
- Evidence to record: REPOSITORY_AUDIT §1–3.
- Rollback/recovery: N/A (read-only).
- Dependencies: None
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-02: Extract requirements from the capstone reports
- Objective: Derive scope, constraints, and non-goals from Week1–3 reports.
- Requirement IDs: All FR (source)
- Preconditions: TASK-P0-01
- Owner agent: repo-auditor
- Exclusive write scope: None (read-only)
- Read-only dependencies: Week1–3 `.docx` files
- Exact paths to inspect: `Week1/AI_Supply_Chain_Risk_Prediction_Proposal.docx`, `Week2/..._Annotated_Bibliography_IEEE_Revision_02.docx`, `Week3/..._CP03_Related_Work_Shravani.docx`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `textutil -convert txt -stdout` each report; summarise into REPOSITORY_AUDIT §4.
- Why this approach: Requirements must trace to the capstone reports.
- Inputs and outputs: In: docx. Out: requirement source table.
- Edge/error states: Reports plan LSTM/GNN → recorded as contradiction A-03.
- Security/privacy checks: Reports not copied into repo.
- Tests to add or update: None.
- Commands to verify: `textutil -convert txt -stdout <file>`
- Acceptance criteria: REPOSITORY_AUDIT §4 lists source statements.
- Evidence to record: REPOSITORY_AUDIT §4.
- Rollback/recovery: N/A.
- Dependencies: TASK-P0-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-03: Verify toolchain and package registry access
- Objective: Confirm installed runtimes and that required packages install on Python 3.14.
- Requirement IDs: NFR-010
- Preconditions: TASK-P0-01
- Owner agent: repo-auditor
- Exclusive write scope: Scratchpad directory only (outside repo)
- Read-only dependencies: System toolchain
- Exact paths to inspect: `python3`, `uv`, `node`, `npm`, `docker`, `pnpm`
- Exact paths allowed to create/modify: Scratchpad probe venv only
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Version commands; scratch `uv venv` + `uv pip install` of backend/ML packages; `npm view` versions.
- Why this approach: Versions must be discovered, not guessed (TSD requirement).
- Inputs and outputs: In: registries. Out: version table.
- Edge/error states: Docker/pnpm absent → local-first stack (ADR-002).
- Security/privacy checks: Probe env outside repo; nothing committed.
- Tests to add or update: Import smoke in scratch venv.
- Commands to verify: `python3 --version; uv --version; node --version; npm --version`
- Acceptance criteria: Version table in REPOSITORY_AUDIT §2.
- Evidence to record: REPOSITORY_AUDIT §2.
- Rollback/recovery: Delete scratch probe dir.
- Dependencies: TASK-P0-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-04: Initialise a dedicated Git repository in Web-App
- Objective: Isolate project version control from the home-directory repo.
- Requirement IDs: NFR-007
- Preconditions: TASK-P0-01
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `.git/` (repository root)
- Read-only dependencies: None
- Exact paths to inspect: `git rev-parse --show-toplevel`
- Exact paths allowed to create/modify: `.git/` (repository root) (created by git init)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; the home-directory `.git`
- Implementation details: `git init -b main` inside `Web-App`.
- Why this approach: Avoid committing personal home files (ADR-001).
- Inputs and outputs: In: empty dir. Out: empty repo on `main`.
- Edge/error states: Repo already exists → do not re-init.
- Security/privacy checks: Home repo untouched.
- Tests to add or update: None.
- Commands to verify: `git -C Web-App rev-parse --show-toplevel`
- Acceptance criteria: Top-level resolves to `.../Captone/Web-App`.
- Evidence to record: Command output in REPOSITORY_AUDIT §1.
- Rollback/recovery: Remove `Web-App/.git` only with user approval.
- Dependencies: TASK-P0-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-05: Write docs/REPOSITORY_AUDIT.md
- Objective: Record verified stack, commands, directory map, feature status, risks, recommended architecture.
- Requirement IDs: NFR-012
- Preconditions: TASK-P0-01..04
- Owner agent: repo-auditor
- Exclusive write scope: `docs/REPOSITORY_AUDIT.md`
- Read-only dependencies: Discovery outputs
- Exact paths to inspect: Discovery outputs
- Exact paths allowed to create/modify: `docs/REPOSITORY_AUDIT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Write the audit with evidence per statement.
- Why this approach: Master prompt §3.
- Inputs and outputs: In: findings. Out: audit doc.
- Edge/error states: Empty repo → state so explicitly.
- Security/privacy checks: No personal paths beyond what is needed; no secrets.
- Tests to add or update: None.
- Commands to verify: `test -f docs/REPOSITORY_AUDIT.md`
- Acceptance criteria: All §3 sections present with evidence.
- Evidence to record: File exists.
- Rollback/recovery: git revert of the file.
- Dependencies: TASK-P0-01..04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-90: Review requirement traceability for Phase 0
- Objective: Confirm every requirement touched in Phase 0 (Discovery) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 0 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P0-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 0 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-91: Review architecture and API contract for Phase 0
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P0-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P0-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-92: Review tests and coverage for Phase 0
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P0-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P0-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: N/A — no code yet
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P0-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-93: Run lint, type, and build checks for Phase 0
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P0-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: N/A — no code yet
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: N/A — no code yet (record N/A)
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P0-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-94: Run security, privacy, and secret scan for Phase 0
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P0-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P0-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-95: Review accessibility for Phase 0
- Objective: N/A — no UI exists in Phase 0
- Requirement IDs: NFR-002 (N/A this phase)
- Preconditions: TASK-P0-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason in phase log; no UI changed.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded with reason.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P0-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-96: Review data leakage and model validity for Phase 0
- Objective: N/A — no ML code exists in Phase 0
- Requirement IDs: MLR-* (N/A this phase)
- Preconditions: TASK-P0-95 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: `docs/REPOSITORY_AUDIT.md`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P0-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-97: Debug and correct Phase 0 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P0-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: N/A — no code yet
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P0-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-98: Rerun the affected regression suite for Phase 0
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P0-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: N/A — no code yet
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P0-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P0-99: Update documents, decision log, blocker log, and evidence for Phase 0
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P0-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 0 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P0-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 1: PRD, SDD, TSD, ADRs, traceability, demo design

Mandatory documentation gate. Implementation tasks may not start until TASK-P1-99 passes.

### Write-scope conflict matrix (Phase 1)

| Task | Write scope | Parallel-safe |
|---|---|---|
| P1-03 | `docs/SDD.md` | yes |
| P1-04 | `docs/TSD.md` | yes |
| P1-05, P1-06 | `Plan.md`, `docs/REQUIREMENTS_TRACEABILITY.md` | yes (single agent) |
| P1-07 | `docs/TEST_STRATEGY.md` | yes |
| P1-08 | `docs/THREAT_MODEL.md` | yes |
| P1-09 | `docs/DEMO_SCRIPT.md` | yes |
| P1-10 | `docs/BLOCKERS.md`, `docs/INTERFACE_CHANGE_REQUESTS.md` | yes |

Each file has exactly one writer; no two tasks share a file.

### TASK-P1-01: Write docs/DECISIONS.md with ADRs and canonical design brief
- Objective: Write `docs/DECISIONS.md` per master prompt specification.
- Requirement IDs: All
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: system-architect
- Exclusive write scope: `docs/DECISIONS.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: ADR-001..014 and canonical layout/entities/endpoints/config/make targets.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/DECISIONS.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/DECISIONS.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/DECISIONS.md`
- Dependencies: TASK-P0-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-02: Write docs/PRD.md
- Objective: Write `docs/PRD.md` per master prompt specification.
- Requirement IDs: FR-001..025, NFR-001..012, DR-001..007, MLR-001..014
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: product-architect
- Exclusive write scope: `docs/PRD.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/PRD.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Structure per master prompt §4.1 with ID'd requirements.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/PRD.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/PRD.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/PRD.md`
- Dependencies: TASK-P0-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-03: Write docs/SDD.md
- Objective: Write `docs/SDD.md` per master prompt specification.
- Requirement IDs: All (design mapping)
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: system-architect
- Exclusive write scope: `docs/SDD.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/SDD.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Sections per §4.2: drivers, current vs target, C4 Mermaid (context/container/component), stack rationale, frontend/backend/ML architecture, Mermaid ERD, trust boundaries, adapter design, observability, deployment, reliability, ADR summary, rejected alternatives.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/SDD.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/SDD.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/SDD.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-04: Write docs/TSD.md
- Objective: Write `docs/TSD.md` per master prompt specification.
- Requirement IDs: All (technical contract)
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: technical-designer
- Exclusive write scope: `docs/TSD.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/TSD.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Sections per §4.3: exact layout, discovered versions, env vars, domain types/invariants, tables/constraints/indexes, every endpoint contract, UI routes, CSV schema, features, training/inference contracts, fusion formula, tests, CI gates, commands, failure modes.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/TSD.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/TSD.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/TSD.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-05: Write Plan.md
- Objective: Write `Plan.md` per master prompt specification.
- Requirement IDs: All
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: product-architect
- Exclusive write scope: `Plan.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Phases 0–9, atomic tasks with full template, per-phase 10 gate tasks, write-scope conflict matrices.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s Plan.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' Plan.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- Plan.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-06: Write docs/REQUIREMENTS_TRACEABILITY.md
- Objective: Write `docs/REQUIREMENTS_TRACEABILITY.md` per master prompt specification.
- Requirement IDs: All
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: One row per FR/NFR/DR/MLR: source, design section, implementation paths, test paths/IDs, demo step, status, evidence.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/REQUIREMENTS_TRACEABILITY.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/REQUIREMENTS_TRACEABILITY.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-07: Write docs/TEST_STRATEGY.md
- Objective: Write `docs/TEST_STRATEGY.md` per master prompt specification.
- Requirement IDs: NFR-002, NFR-005, NFR-009, MLR-002, MLR-011
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: qa-engineer
- Exclusive write scope: `docs/TEST_STRATEGY.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/TEST_STRATEGY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Test levels (unit, API, contract, ML, data-quality, component, a11y, E2E, security, performance), tools, test-ID scheme matching traceability, coverage targets, content/truthfulness checklist, manual keyboard checklist.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/TEST_STRATEGY.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/TEST_STRATEGY.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/TEST_STRATEGY.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-08: Write docs/THREAT_MODEL.md
- Objective: Write `docs/THREAT_MODEL.md` per master prompt specification.
- Requirement IDs: NFR-007, NFR-008, DR-007, FR-021, FR-023
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: security-reviewer
- Exclusive write scope: `docs/THREAT_MODEL.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/THREAT_MODEL.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: STRIDE over trust boundaries (browser↔API, API↔SQLite, API↔external provider, CSV upload, artifacts); mitigations mapped to tests.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/THREAT_MODEL.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/THREAT_MODEL.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/THREAT_MODEL.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-09: Write docs/DEMO_SCRIPT.md
- Objective: Write `docs/DEMO_SCRIPT.md` per master prompt specification.
- Requirement IDs: FR-001..FR-023
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: product-architect
- Exclusive write scope: `docs/DEMO_SCRIPT.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/DEMO_SCRIPT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: 11-step narrative per master prompt §11 with exact clicks, expected on-screen evidence, talking points, fallback if a step fails, and truthfulness reminders.
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/DEMO_SCRIPT.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/DEMO_SCRIPT.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/DEMO_SCRIPT.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-10: Create docs/BLOCKERS.md and docs/INTERFACE_CHANGE_REQUESTS.md
- Objective: Write `docs/BLOCKERS.md`, `docs/INTERFACE_CHANGE_REQUESTS.md` per master prompt specification.
- Requirement IDs: NFR-012
- Preconditions: REPOSITORY_AUDIT, DECISIONS, PRD exist
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `docs/BLOCKERS.md`, `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `docs/REPOSITORY_AUDIT.md`, `docs/DECISIONS.md`, `docs/PRD.md`, other docs (read-only)
- Exact paths to inspect: `docs/*.md`
- Exact paths allowed to create/modify: `docs/BLOCKERS.md`, `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Blocker template (ID, task, evidence, attempts, workaround, status) and ICR template (ID, requester, owner scope, change, impact, decision).
- Why this approach: Mandatory documentation gate (master prompt §4) before implementation.
- Inputs and outputs: In: PRD/ADRs. Out: document.
- Edge/error states: Conflict with DECISIONS brief → raise ICR, do not diverge.
- Security/privacy checks: No secrets, no personal data, no unverified claims.
- Tests to add or update: Doc review checklist (section presence, ID references resolve).
- Commands to verify: `test -s docs/BLOCKERS.md, docs/INTERFACE_CHANGE_REQUESTS.md`; `grep -oE '(FR|NFR|DR|MLR)-[0-9]+' docs/BLOCKERS.md, docs/INTERFACE_CHANGE_REQUESTS.md | sort -u | wc -l`
- Acceptance criteria: All required sections present; every requirement ID referenced exists in PRD; names match DECISIONS §2.
- Evidence to record: File present; section checklist.
- Rollback/recovery: `git checkout -- docs/BLOCKERS.md, docs/INTERFACE_CHANGE_REQUESTS.md`
- Dependencies: TASK-P1-01, TASK-P1-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-90: Review requirement traceability for Phase 1
- Objective: Confirm every requirement touched in Phase 1 (Documentation gate) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 1 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `docs/*.md`, `Plan.md`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P1-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 1 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-91: Review architecture and API contract for Phase 1
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift. In Phase 1 this reviews the TSD endpoint contracts against DECISIONS §2.3 before code exists.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P1-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `docs/*.md`, `Plan.md`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `docs/*.md`, `Plan.md`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P1-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-92: Review tests and coverage for Phase 1
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P1-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: `docs/*.md`, `Plan.md`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P1-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: N/A — documents only (review checklist)
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P1-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-93: Run lint, type, and build checks for Phase 1
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P1-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: `docs/*.md`, `Plan.md`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: N/A — documents only
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: N/A — documents only; check Mermaid blocks render via review
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P1-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-94: Run security, privacy, and secret scan for Phase 1
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P1-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `docs/*.md`, `Plan.md`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `docs/*.md`, `Plan.md`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P1-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-95: Review accessibility for Phase 1
- Objective: N/A — no UI code in Phase 1 (UI contracts reviewed in TASK-P1-91)
- Requirement IDs: NFR-002 (N/A this phase)
- Preconditions: TASK-P1-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: `docs/*.md`, `Plan.md`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason in phase log; no UI changed.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded with reason.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P1-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-96: Review data leakage and model validity for Phase 1
- Objective: N/A — no ML code in Phase 1 (ML requirements reviewed for leakage controls in TASK-P1-90)
- Requirement IDs: MLR-* (N/A this phase)
- Preconditions: TASK-P1-95 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: `docs/*.md`, `Plan.md`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P1-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-97: Debug and correct Phase 1 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P1-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: N/A — documents only (review checklist)
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P1-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-98: Rerun the affected regression suite for Phase 1
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P1-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: N/A — documents only; re-run ID-consistency grep across docs
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P1-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P1-99: Update documents, decision log, blocker log, and evidence for Phase 1
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P1-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `docs/*.md`, `Plan.md`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 1 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P1-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 2: Repository foundation, configuration, database, synthetic seed data

Creates the shared foundation. Shared files (`models.py`, migrations, lockfiles) are owned by integration-lead only.

### Write-scope conflict matrix (Phase 2)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P2-01 | integration-lead | root files | — |
| P2-02 | integration-lead | `backend/pyproject.toml`, `uv.lock`, `scripts/scan_secrets.py` | P2-07 (disjoint trees) |
| P2-03 | backend-engineer | `backend/app/{__init__,config,db,logging_config}.py` | P2-07 |
| P2-04 | integration-lead | `models.py`, migrations | — (serialized: schema) |
| P2-05 | ml-data-engineer | `backend/app/seed/**` | P2-06 (disjoint files) |
| P2-06 | ml-data-engineer | `backend/data/**` | P2-05 |
| P2-07 | integration-lead | `frontend/` scaffold files | P2-02, P2-03 |
| P2-08 | qa-engineer | `backend/tests/**` | — |

No two concurrently runnable tasks share a path.

### TASK-P2-01: Create root scaffolding and Makefile
- Objective: Create root project files and the Make targets of DECISIONS §2.5 (initially wired to whatever exists, failing clearly otherwise).
- Requirement IDs: NFR-005, NFR-010, DR-006
- Preconditions: TASK-P1-99 passed
- Owner agent: integration-lead
- Exclusive write scope: `README.md`, `Makefile`, `.gitignore`, `.env.example`, `.editorconfig`
- Read-only dependencies: `docs/DECISIONS.md`, `docs/TSD.md`
- Exact paths to inspect: `docs/DECISIONS.md` §2.4–2.5, `docs/TSD.md` (env vars, commands)
- Exact paths allowed to create/modify: `README.md`, `Makefile`, `.gitignore`, `.env.example`, `.editorconfig`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `.gitignore` excludes `.env`, `backend/data/*.db`, `backend/artifacts/`, `.venv/`, `node_modules/`, `frontend/dist/`, `playwright-report/`; `.env.example` lists every variable from DECISIONS §2.4 with safe defaults and comments; Makefile targets call `uv run` / `npm --prefix frontend`.
- Why this approach: One command surface for setup, verify, and demo (NFR-010).
- Inputs and outputs: In: brief. Out: root files.
- Edge/error states: Target for a not-yet-built component prints 'not yet implemented' and exits non-zero (never silently passes).
- Security/privacy checks: `.env` ignored; `.env.example` contains no real secrets.
- Tests to add or update: `make -n verify` dry run.
- Commands to verify: `make help`; `git check-ignore backend/data/app.db .env`
- Acceptance criteria: All §2.5 targets defined; ignore rules effective.
- Evidence to record: `make help` output; check-ignore output.
- Rollback/recovery: Delete created root files.
- Dependencies: TASK-P1-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-02: Create backend Python project and lockfile
- Objective: Define backend dependencies and tool config; produce `uv.lock`.
- Requirement IDs: NFR-005, NFR-009, NFR-010
- Preconditions: TASK-P2-01
- Owner agent: integration-lead
- Exclusive write scope: `backend/pyproject.toml`, `backend/uv.lock`, `backend/.python-version`, `backend/scripts/scan_secrets.py`
- Read-only dependencies: `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` toolchain section
- Exact paths allowed to create/modify: `backend/pyproject.toml`, `backend/uv.lock`, `backend/.python-version`, `backend/scripts/scan_secrets.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Deps: fastapi, uvicorn, sqlalchemy, alembic, pydantic-settings, python-multipart, scikit-learn, pandas, numpy, joblib, httpx. Dev: pytest, pytest-cov, ruff, mypy, pandas-stubs. Ruff rules E,F,I,B,UP,S,N; mypy strict for `app/`; pytest markers unit/api/ml/contract. `scan_secrets.py` greps tracked files for key/token/password patterns and private-key headers (redacted output).
- Why this approach: uv gives a reproducible lock on Python 3.14.7 (REPOSITORY_AUDIT §2).
- Inputs and outputs: In: dep list. Out: lockfile, venv.
- Edge/error states: Wheel missing on 3.14 → record blocker; consider pin/alternative.
- Security/privacy checks: No index credentials; scan script never prints full matches.
- Tests to add or update: `backend/scripts/scan_secrets.py (run by make scan)` (T-SEC-004).
- Commands to verify: `cd backend && uv sync && uv run python -c 'import sklearn, fastapi'`; `make scan`
- Acceptance criteria: `uv sync --locked` succeeds from clean.
- Evidence to record: Resolved versions list.
- Rollback/recovery: Remove `backend/.venv`, revert lockfile.
- Dependencies: TASK-P2-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-03: Implement configuration, database session, and structured logging
- Objective: Central Settings, SQLAlchemy engine/session, JSON logging with request-id support.
- Requirement IDs: NFR-006, NFR-009, DR-006
- Preconditions: TASK-P2-02
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/db.py`, `backend/app/logging_config.py`
- Read-only dependencies: `backend/pyproject.toml`, `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` env var table
- Exact paths allowed to create/modify: `backend/app/__init__.py`, `backend/app/config.py`, `backend/app/db.py`, `backend/app/logging_config.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `Settings(BaseSettings)` with all DECISIONS §2.4 variables, parsed `RISK_WEIGHTS` (must sum to 1.0 ± 1e-6) and `RISK_BAND_CUTOFFS` (strictly increasing); SQLite `foreign_keys=ON` pragma; `get_db` dependency; JSON formatter with ts, level, logger, msg, request_id, and a redaction filter.
- Why this approach: Single validated config source; deterministic as-of date (ADR-012).
- Inputs and outputs: In: env. Out: settings object, session factory.
- Edge/error states: Invalid weights/cut-offs → startup error naming the variable.
- Security/privacy checks: Settings repr hides nothing secret (none exist); log filter drops header/body payloads.
- Tests to add or update: `backend/tests/unit/test_risk_network.py` (T-UNIT-015 (config validation; in test_risk_network.py)), `backend/tests/unit/test_csv_security_logging.py` (T-UNIT-009).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_config.py tests/unit/test_logging.py -q`
- Acceptance criteria: Config validation and log format tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P2-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-04: Define ORM models and initial Alembic migration
- Objective: Create all tables of DECISIONS §2.2 with constraints and indexes via migration.
- Requirement IDs: DR-001, DR-002, FR-016
- Preconditions: TASK-P2-03
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/models.py`, `backend/app/constants.py`, `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/0001_initial_schema.py`
- Read-only dependencies: `backend/app/db.py`, `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` tables section, `docs/SDD.md` ERD
- Exact paths allowed to create/modify: `backend/app/models.py`, `backend/app/constants.py`, `backend/alembic.ini`, `backend/migrations/env.py`, `backend/migrations/script.py.mako`, `backend/migrations/versions/0001_initial_schema.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `constants.py` holds shared enums/reference lists (regions with lat/lon, categories, modes, statuses, bands, actions, personas) per TSD §1. Tables: suppliers, shipments, observations, external_events, supplier_relationships, risk_assessments, alerts, alert_notes, audit_events, model_versions, import_batches. CHECKs: tier 1–3, severity 1–5, probability 0–1, index 0–100, enums; `source` + `is_synthetic` on data tables; `alerts.version` integer for optimistic locking; indexes on FKs, `band`, `status`, `is_current`.
- Why this approach: Migrations not ad hoc DDL (master prompt §7); one schema source (ADR-014).
- Inputs and outputs: In: TSD. Out: schema.
- Edge/error states: Downgrade must drop cleanly.
- Security/privacy checks: No PII columns.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (T-API-022), `backend/tests/api/test_mutations.py` (T-API-021, T-API-022).
- Commands to verify: `make migrate`; `cd backend && uv run alembic downgrade base && uv run alembic upgrade head`
- Acceptance criteria: Upgrade from empty and downgrade to base both succeed; constraint tests reject invalid rows.
- Evidence to record: Alembic output, test output.
- Rollback/recovery: `alembic downgrade base`; delete db file.
- Dependencies: TASK-P2-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-05: Build the deterministic synthetic data generator and loader
- Objective: Generate labelled synthetic suppliers, relationships, shipments, observations; load into DB.
- Requirement IDs: DR-001, DR-003, FR-018, NFR-007, NFR-009
- Preconditions: TASK-P2-04
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/seed/__init__.py`, `backend/app/seed/generator.py`, `backend/app/seed/loader.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`
- Exact paths to inspect: `docs/TSD.md` seed section, ADR-003/012
- Exact paths allowed to create/modify: `backend/app/seed/__init__.py`, `backend/app/seed/generator.py`, `backend/app/seed/loader.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: numpy `default_rng(SEED)`; ~40 fictional suppliers '(synthetic)' across tiers 1–3; tiered relationships; ~3,000 shipments 2025-04-01..2026-09-30 plus open shipments ordered within 30 days of as-of; latent delay process from supplier reliability, mode, region events, upstream issues, season, noise; cold-chain temperature series; planted demo scenario 'Northwind Components (synthetic)' with rising lead time, temperature excursion, port-congestion fixture overlap, high-risk tier-2 upstream; loader inserts with `source='synthetic_seed'`, `is_synthetic=True`; dataset SHA-256 helper.
- Why this approach: No real data exists (REPOSITORY_AUDIT §5); determinism required (NFR-009).
- Inputs and outputs: In: seed, as-of. Out: populated DB, dataset hash.
- Edge/error states: Loading into non-empty DB → loader refuses unless called by reset.
- Security/privacy checks: Fictional names only; no real company or person names.
- Tests to add or update: `backend/tests/unit/test_seed_signals_workflow.py` (T-UNIT-010, T-UNIT-011).
- Commands to verify: `make seed`; `cd backend && uv run pytest tests/unit/test_seed_quality.py -q`
- Acceptance criteria: Base delay rate within 10–35%; FK/date rules hold; two runs give identical hash; demo scenario present.
- Evidence to record: Hash, row counts, base rate.
- Rollback/recovery: `make reset` or delete db.
- Dependencies: TASK-P2-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-06: Create external-event fixture and CSV sample files
- Objective: Ship the offline external-events fixture and CSV template/valid/malformed samples.
- Requirement IDs: DR-004, DR-005, FR-011, FR-017, FR-018
- Preconditions: TASK-P2-04
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/data/fixtures/external_events.json`, `backend/data/samples/shipments_template.csv`, `backend/data/samples/shipments_valid_sample.csv`, `backend/data/samples/shipments_malformed_sample.csv`
- Read-only dependencies: `docs/TSD.md` CSV schema
- Exact paths to inspect: `docs/TSD.md` CSV + fixture sections
- Exact paths allowed to create/modify: `backend/data/fixtures/external_events.json`, `backend/data/samples/shipments_template.csv`, `backend/data/samples/shipments_valid_sample.csv`, `backend/data/samples/shipments_malformed_sample.csv`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Fixture events (weather, port_congestion, labor_strike, geopolitical) with region, date, severity 1–5, title, `source_label`, `is_fixture: true`, `synthetic: true`, including a port-congestion event matching the demo supplier's region; malformed sample covers missing column value, bad date, unknown supplier, bad enum, expected<order, duplicate id, negative quantity, formula-injection cell.
- Why this approach: Offline-first (ADR-010) and reproducible import demo (ADR-013).
- Inputs and outputs: In: schema. Out: data files.
- Edge/error states: Fixture schema change → update tests same task.
- Security/privacy checks: Injection cell sample uses harmless `=1+1`.
- Tests to add or update: `backend/tests/api/test_read_endpoints.py` (T-UNIT-016 (sample files; covered by T-API-019), T-API-019), `backend/tests/unit/test_seed_signals_workflow.py` (T-UNIT-012).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_samples.py -q`
- Acceptance criteria: Files parse; malformed sample contains each error class at least once.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P2-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-07: Scaffold the frontend project and lockfile
- Objective: Create Vite + React + TypeScript app with lint, test, and build tooling.
- Requirement IDs: NFR-002, NFR-005, NFR-010
- Preconditions: TASK-P2-01
- Owner agent: integration-lead
- Exclusive write scope: `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/eslint.config.js`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/test/setup.ts`
- Read-only dependencies: `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` frontend toolchain
- Exact paths allowed to create/modify: `frontend/package.json`, `frontend/package-lock.json`, `frontend/vite.config.ts`, `frontend/tsconfig*.json`, `frontend/eslint.config.js`, `frontend/index.html`, `frontend/src/main.tsx`, `frontend/src/test/setup.ts`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: React 19, react-router-dom 7, Vite, TypeScript, ESLint (+ jsx-a11y), Vitest + Testing Library + jsdom + axe-core, openapi-typescript, Playwright (dev). Vite proxy `/api` → `http://localhost:8000`. Scripts: dev, build, lint, typecheck, test, gen:types, e2e.
- Why this approach: Verified available versions (REPOSITORY_AUDIT §2); lockfile reproducibility.
- Inputs and outputs: In: npm registry. Out: lockfile, tooling.
- Edge/error states: Tooling incompatible with TS version → pin compatible version, record ADR.
- Security/privacy checks: No postinstall scripts from unknown packages beyond tooling; `npm audit` recorded.
- Tests to add or update: `frontend/src/test/app.test.tsx` smoke (T-FE-SHELL).
- Commands to verify: `cd frontend && npm ci && npm run lint && npm run typecheck && npm run test -- --run && npm run build`
- Acceptance criteria: All scripts exit 0 on the empty shell app.
- Evidence to record: Command output, resolved versions.
- Rollback/recovery: Remove `frontend/node_modules`, revert files.
- Dependencies: TASK-P2-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-08: Write seed, migration, and config tests
- Objective: Own the tests for Phase 2 code paths.
- Requirement IDs: DR-001, DR-002, DR-003, NFR-009
- Preconditions: TASK-P2-03..06
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/conftest.py`, `backend/tests/unit/**`
- Read-only dependencies: `backend/app/**`, `backend/data/**`
- Exact paths to inspect: Phase 2 modules
- Exact paths allowed to create/modify: `backend/tests/conftest.py`, `backend/tests/unit/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `conftest.py` provides temp-SQLite engine fixture, migrated schema, and seeded session; tests per IDs in TASK-P2-03..06.
- Why this approach: QA owns tests; app code read-only for QA (master prompt §6).
- Inputs and outputs: In: modules. Out: tests.
- Edge/error states: Test needs app change → ICR.
- Security/privacy checks: Temp DB files under pytest tmp_path only.
- Tests to add or update: T-UNIT-015 (config validation; in test_risk_network.py), T-UNIT-009, T-API-022, T-API-021, T-API-022, T-UNIT-010, T-UNIT-011, T-UNIT-016 (sample files; covered by T-API-019), T-API-019, T-SEC-004.
- Commands to verify: `make test-backend`
- Acceptance criteria: All Phase 2 tests pass.
- Evidence to record: pytest summary.
- Rollback/recovery: Revert test files.
- Dependencies: TASK-P2-03..06
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-90: Review requirement traceability for Phase 2
- Objective: Confirm every requirement touched in Phase 2 (Foundation) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 2 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P2-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 2 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-91: Review architecture and API contract for Phase 2
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P2-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P2-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-92: Review tests and coverage for Phase 2
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P2-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P2-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test-backend`; `cd frontend && npm run test -- --run`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P2-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-93: Run lint, type, and build checks for Phase 2
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P2-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Build failure in scaffold → fix config in TASK-P2-07 scope.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`; `cd frontend && npm run build`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P2-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-94: Run security, privacy, and secret scan for Phase 2
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P2-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold; `docs/THREAT_MODEL.md`
- Exact paths to inspect: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P2-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-95: Review accessibility for Phase 2
- Objective: N/A — frontend shell has no product screens yet (scaffold only)
- Requirement IDs: NFR-002 (N/A this phase)
- Preconditions: TASK-P2-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason in phase log; no UI changed.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded with reason.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P2-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-96: Review data leakage and model validity for Phase 2
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P2-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P2-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-97: Debug and correct Phase 2 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P2-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test-backend`; `cd frontend && npm run test -- --run`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P2-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-98: Rerun the affected regression suite for Phase 2
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P2-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make migrate && make seed && make test`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P2-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P2-99: Update documents, decision log, blocker log, and evidence for Phase 2
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P2-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: root files, `backend/app/{config,db,logging_config,models}.py`, `backend/app/seed/**`, `backend/migrations/**`, `backend/data/**`, `frontend/` scaffold
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 2 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P2-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 3: Backend domain APIs and audit workflow

Backend read APIs, review workflow, audit, CSV import, reset, and the API contract.

### Write-scope conflict matrix (Phase 3)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P3-01 | integration-lead | `schemas.py` | — (serialized: contract) |
| P3-02 | backend-engineer | `security.py` | — |
| P3-03 | backend-engineer | `main.py`, `api/health.py`, `api/meta.py` | — |
| P3-04 | backend-engineer | `services/audit.py`, `api/audit.py` | P3-05 |
| P3-05 | backend-engineer | `api/suppliers.py`, `api/shipments.py` | P3-04 |
| P3-06 | backend-engineer | `services/alerts.py`, `api/alerts.py` | P3-07, P3-08 |
| P3-07 | backend-engineer | `api/dashboard.py` | P3-06, P3-08 |
| P3-08 | backend-engineer | `services/csv_import.py`, `api/imports.py` | P3-06, P3-07 |
| P3-09 | backend-engineer | `api/admin.py`, `scripts/reset_demo.py` | — |
| P3-10 | integration-lead | `api/__init__.py`, `export_openapi.py`, `docs/openapi.json`, contract test | — |
| P3-11 | qa-engineer | `backend/tests/**` (except contract test) | — |

Router registration is centralised in `api/__init__.py` (P3-10) so parallel router tasks never edit the same file.

### TASK-P3-01: Define API schemas (Pydantic) as the single API source of truth
- Objective: Create request/response models for every endpoint in DECISIONS §2.3.
- Requirement IDs: FR-001..FR-025, NFR-008
- Preconditions: TASK-P2-99 passed
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/schemas.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` API contract
- Exact paths allowed to create/modify: `backend/app/schemas.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Pydantic v2 models: Page[T] envelope (items, total, page, page_size), SupplierSummary/Detail, ShipmentSummary/Detail, AssessmentOut (probability, risk_index, band, horizon_days, model_version, components, factors, evidence, recommended_action, assessed_at), AlertOut/AlertUpdate(version, action, status, owner)/NoteCreate, AuditEventOut, DashboardSummary, NetworkGraph, AnomalyOut, ExternalEventOut, SignalStatus, ModelSummary, EvaluationReport, ImportResult, RowError, ResetResult, Meta, Readiness, ErrorResponse(detail, code, request_id, errors?) — exactly as TSD §6.
- Why this approach: One contract feeding OpenAPI and generated TS types (ADR-011).
- Inputs and outputs: In: TSD. Out: schemas module.
- Edge/error states: Strict enums; `extra='forbid'` on request models.
- Security/privacy checks: Length limits on free text (notes ≤ 2,000 chars, owner ∈ personas).
- Tests to add or update: `backend/tests/contract/test_openapi.py` (T-UNIT-017 (schemas; covered by T-CON-001)).
- Commands to verify: `cd backend && uv run mypy app/schemas.py && uv run pytest tests/unit/test_schemas.py -q`
- Acceptance criteria: All endpoint payloads typed; validation tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P2-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-02: Implement demo personas and role checks
- Objective: `X-Demo-User` header parsing, allow-list, role matrix, `require_role` dependency.
- Requirement IDs: FR-021, FR-015, FR-019, NFR-008
- Preconditions: TASK-P3-01
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/security.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: ADR-008, PRD §7 table
- Exact paths allowed to create/modify: `backend/app/security.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Personas planner/analyst/risk_manager/demo_admin; missing header → read-only `viewer`; unknown → 401; insufficient role → 403 with ErrorResponse.
- Why this approach: Audit attribution and RBAC without real auth (ADR-008).
- Inputs and outputs: In: header. Out: Actor(id, role).
- Edge/error states: Header case-insensitive; whitespace trimmed; max length 32.
- Security/privacy checks: Labelled non-production; no passwords or tokens.
- Tests to add or update: `backend/tests/unit/test_csv_security_logging.py` (T-UNIT-008).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_security.py -q`
- Acceptance criteria: Role matrix tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P3-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-03: Create the FastAPI app factory, middleware, and health/meta routes
- Objective: App factory with request-id + timing middleware, security headers, CORS, error handlers, `/api/health`, `/api/ready`, `/api/meta`.
- Requirement IDs: FR-022, NFR-004, NFR-006, NFR-008
- Preconditions: TASK-P3-02
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/main.py`, `backend/app/api/system.py`, `backend/app/api/system.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`, `backend/app/security.py`
- Exact paths to inspect: `docs/SDD.md` backend architecture
- Exact paths allowed to create/modify: `backend/app/main.py`, `backend/app/api/system.py`, `backend/app/api/system.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `create_app()`; routers included from `backend/app/api/__init__.py` registry (owned by integration-lead, TASK-P3-10); headers CSP, X-Content-Type-Options, Referrer-Policy, X-Frame-Options; CORS from `CORS_ORIGINS`; handlers map HTTPException/RequestValidationError/unhandled → ErrorResponse (no stack traces to client); ready = DB ping + active model check.
- Why this approach: Consistent error envelope and observability.
- Inputs and outputs: In: requests. Out: JSON responses + logs.
- Edge/error states: Ready returns 503 with reasons list when model missing.
- Security/privacy checks: Unhandled errors logged server-side with request_id only.
- Tests to add or update: `backend/tests/api/test_read_endpoints.py` (T-API-001, T-API-002), `backend/tests/api/test_mutations.py` (T-SEC-005, T-SEC-006), `backend/tests/api/test_mutations.py` (T-SEC-009, T-API-008).
- Commands to verify: `cd backend && uv run pytest tests/api/test_health.py tests/api/test_errors.py -q`
- Acceptance criteria: Health/ready/meta behave per TSD.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-04: Implement the audit service and audit endpoint
- Objective: Append-only audit writer and `GET /api/audit`.
- Requirement IDs: FR-016, FR-024, NFR-006
- Preconditions: TASK-P3-03
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/audit.py`, `backend/app/api/alerts.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` audit section
- Exact paths allowed to create/modify: `backend/app/services/audit.py`, `backend/app/api/alerts.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `record(db, actor, action, entity_type, entity_id, metadata)` with metadata allow-list (ids, before/after of action/status/owner, counts); list endpoint with filters and pagination; no update/delete routes.
- Why this approach: Human review must be provable (PRD §12).
- Inputs and outputs: In: domain events. Out: audit rows.
- Edge/error states: Metadata keys outside allow-list dropped.
- Security/privacy checks: No raw CSV rows or note bodies over 200 chars in metadata.
- Tests to add or update: `backend/tests/api/test_mutations.py` (T-API-012, T-API-013).
- Commands to verify: `cd backend && uv run pytest tests/api/test_audit.py -q`
- Acceptance criteria: Audit list filters work; append-only verified.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-05: Implement supplier and shipment read endpoints
- Objective: List/detail endpoints for suppliers and shipments with filters, sort, pagination.
- Requirement IDs: FR-002, FR-003, FR-004, FR-005, DR-001
- Preconditions: TASK-P3-03
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/api/entities.py`, `backend/app/api/entities.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: `docs/TSD.md` endpoint contracts
- Exact paths allowed to create/modify: `backend/app/api/entities.py`, `backend/app/api/entities.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Whitelisted sort keys; `page_size` 1–100; search by id/name (ILIKE via bound params); detail joins current assessment, recent shipments, alerts; 404 ErrorResponse for unknown ids. Trend/anomaly/network sections return empty lists until Phase 6.
- Why this approach: Core navigation (J1, J2).
- Inputs and outputs: In: query params. Out: Page/Detail payloads.
- Edge/error states: Unknown sort key → 422; empty result → 200 with empty items.
- Security/privacy checks: No raw SQL string building.
- Tests to add or update: `backend/tests/api/test_read_endpoints.py` (T-API-004, T-API-005), `backend/tests/api/test_read_endpoints.py` (T-API-006).
- Commands to verify: `cd backend && uv run pytest tests/api/test_suppliers.py tests/api/test_shipments.py -q`
- Acceptance criteria: Contract tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-06: Implement alert service and review workflow endpoints
- Objective: Alert list/detail, PATCH review with optimistic locking and transition rules, notes.
- Requirement IDs: FR-014, FR-015, FR-016, FR-023
- Preconditions: TASK-P3-04
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/alerts.py`, `backend/app/api/alerts.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`, `backend/app/services/audit.py`
- Exact paths to inspect: PRD §7, §12; `docs/TSD.md` alert state machine
- Exact paths allowed to create/modify: `backend/app/services/alerts.py`, `backend/app/api/alerts.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `upsert_alert_for_assessment()` (idempotent: one open alert per entity; never overrides human-set action/status); transitions per TSD §6 (open→in_review|resolved|dismissed; in_review→open|resolved|dismissed; resolved|dismissed→open by risk_manager only); mitigate requires note and planner/risk_manager; resolving/dismissing an escalated alert requires risk_manager; dismissing high/critical requires note; `allowed_transitions`/`allowed_actions` computed per persona; `version` mismatch → 409; each mutation writes one audit event with before/after.
- Why this approach: Human-in-the-loop response (PRD §12).
- Inputs and outputs: In: AlertUpdate/NoteCreate. Out: AlertOut.
- Edge/error states: Invalid transition → 422; stale version → 409; wrong role → 403; unknown alert → 404.
- Security/privacy checks: Owner must be a known persona; note length limit.
- Tests to add or update: `backend/tests/api/test_mutations.py` (T-API-009, T-API-010, T-API-011), `backend/tests/unit/test_seed_signals_workflow.py` (T-UNIT-014, T-API-009).
- Commands to verify: `cd backend && uv run pytest tests/api/test_alerts.py tests/unit/test_alert_generation.py -q`
- Acceptance criteria: State machine and audit tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-07: Implement the dashboard summary endpoint
- Objective: `GET /api/dashboard/summary` with exposure KPIs, band distribution, top suppliers, recent alerts, 12-week trend.
- Requirement IDs: FR-001
- Preconditions: TASK-P3-05
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/api/system.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: PRD FR-001
- Exact paths allowed to create/modify: `backend/app/api/system.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Aggregate queries on current assessments and shipments; weekly buckets ending at `DEMO_AS_OF_DATE`.
- Why this approach: Primary demo entry point.
- Inputs and outputs: Out: DashboardSummary.
- Edge/error states: No assessments → zeros + `has_data=false`.
- Security/privacy checks: Read-only.
- Tests to add or update: `backend/tests/api/test_read_endpoints.py` (T-API-003).
- Commands to verify: `cd backend && uv run pytest tests/api/test_dashboard.py -q`
- Acceptance criteria: Numbers equal direct DB counts in test.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P3-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-08: Implement CSV shipment import service and endpoints
- Objective: Validated CSV upload with row-level errors, dry-run, error-report download, template and sample downloads (`/imports/template.csv`, `/imports/samples/{name}`).
- Requirement IDs: FR-017, FR-018, DR-004, NFR-008
- Preconditions: TASK-P3-05
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/csv_import.py`, `backend/app/api/data.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`, `backend/data/samples/**`
- Exact paths to inspect: ADR-013; `docs/TSD.md` CSV section
- Exact paths allowed to create/modify: `backend/app/services/csv_import.py`, `backend/app/api/data.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Require multipart field `confirm_synthetic=true` (422 `confirmation_required`); role analyst/demo_admin; check content-type/extension (415), size ≤ MAX_UPLOAD_BYTES (413), rows ≤ MAX_UPLOAD_ROWS, UTF-8 decode, header set (422 listing missing/unknown columns); per-row validation; insert valid rows with `source='csv_import'`; persist `import_batches` with errors JSON; error CSV escapes `= + - @ \t \r` leading cells; re-score hook called when ≥1 accepted (no-op until Phase 4).
- Why this approach: Data intake with safe failure (J3).
- Inputs and outputs: In: multipart file. Out: ImportResult; CSV error report.
- Edge/error states: Empty file, header-only file, BOM, CRLF, duplicate ids within file and vs DB.
- Security/privacy checks: CSV injection escaping; no raw rows in logs.
- Tests to add or update: `backend/tests/unit/test_csv_security_logging.py` (T-UNIT-006, T-UNIT-007), `backend/tests/api/test_mutations.py` (T-API-018, T-API-019).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_csv_import.py tests/api/test_imports.py -q`
- Acceptance criteria: Malformed sample yields expected error set; valid sample accepted.
- Evidence to record: Test output with accepted/rejected counts.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-05, TASK-P2-06
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-09: Implement demo reset endpoint and script
- Objective: `POST /api/admin/reset` and `backend/scripts/reset_demo.py` (reseed; train+score hooks wired in Phase 4).
- Requirement IDs: FR-019, DR-006
- Preconditions: TASK-P3-06
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/api/data.py`, `backend/scripts/reset_demo.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`, `backend/app/seed/**`
- Exact paths to inspect: ADR-012
- Exact paths allowed to create/modify: `backend/app/api/data.py`, `backend/scripts/reset_demo.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Drop/recreate via Alembic downgrade/upgrade or table truncation in a transaction; reseed; call train/score hooks; write `demo.reset` audit event after success; demo_admin only.
- Why this approach: Reproducible demo starting point.
- Inputs and outputs: Out: reset summary (counts, model version).
- Edge/error states: Failure mid-reset → rollback transaction, 500 ErrorResponse, previous data intact.
- Security/privacy checks: demo_admin role required.
- Tests to add or update: `backend/tests/api/test_mutations.py` (T-API-020).
- Commands to verify: `make reset`; `cd backend && uv run pytest tests/api/test_admin.py -q`
- Acceptance criteria: Two resets give identical counts.
- Evidence to record: Counts from both runs.
- Rollback/recovery: Delete db file and `make reset`.
- Dependencies: TASK-P3-06
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-10: Register routers, export OpenAPI, and add the contract test
- Objective: Integrate Phase 3 routers; generate `docs/openapi.json`; contract + prohibited-operation tests.
- Requirement IDs: FR-023, NFR-005
- Preconditions: TASK-P3-02..09
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/api/__init__.py`, `backend/scripts/export_openapi.py`, `docs/openapi.json`, `backend/tests/contract/test_openapi.py`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: All Phase 3 routers
- Exact paths allowed to create/modify: `backend/app/api/__init__.py`, `backend/scripts/export_openapi.py`, `docs/openapi.json`, `backend/tests/contract/test_openapi.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Router registry list; export script writes sorted, indented JSON; test compares live schema to file (T-CON-001) and asserts no path/operationId matches /order|purchase|switch|payment|contract|deactivate/ (T-CON-002).
- Why this approach: Contract-first (ADR-011); FR-023 enforced by test.
- Inputs and outputs: Out: openapi.json.
- Edge/error states: Schema drift → test fails with diff hint `make openapi`.
- Security/privacy checks: Prohibited-operation guard.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (T-CON-001..004).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json && cd backend && uv run pytest tests/contract -q`
- Acceptance criteria: Contract tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-02..09
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-11: Write API integration tests for Phase 3
- Objective: Own API tests for Phase 3 endpoints including audit-on-every-mutation.
- Requirement IDs: FR-001..FR-005, FR-014..FR-017, FR-019, FR-021, FR-022
- Preconditions: TASK-P3-10
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/api/**`, `backend/tests/unit/test_{schemas,security,csv_import,alert_generation}.py`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: Phase 3 routers
- Exact paths allowed to create/modify: `backend/tests/api/**`, `backend/tests/unit/test_{schemas,security,csv_import,alert_generation}.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: TestClient fixture with seeded temp DB and persona headers; tests listed in TASK-P3-01..09; T-API-012 enumerates every mutating route and asserts exactly one audit event.
- Why this approach: QA-owned tests.
- Inputs and outputs: Out: tests.
- Edge/error states: Missing behaviour → ICR to backend-engineer.
- Security/privacy checks: Synthetic fixtures only.
- Tests to add or update: All T-API-* for Phase 3.
- Commands to verify: `make test-backend`
- Acceptance criteria: All pass; coverage ≥ 80% of `backend/app`.
- Evidence to record: pytest + coverage summary.
- Rollback/recovery: Revert test files.
- Dependencies: TASK-P3-10
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-90: Review requirement traceability for Phase 3
- Objective: Confirm every requirement touched in Phase 3 (Backend APIs and audit) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 3 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P3-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 3 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-91: Review architecture and API contract for Phase 3
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P3-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P3-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-92: Review tests and coverage for Phase 3
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P3-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P3-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test-backend`; `cd backend && uv run pytest --cov=app --cov-report=term-missing -q`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P3-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-93: Run lint, type, and build checks for Phase 3
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P3-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: N/A for frontend; backend import check `uv run python -c 'from app.main import create_app; create_app()'`
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P3-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-94: Run security, privacy, and secret scan for Phase 3
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P3-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P3-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-95: Review accessibility for Phase 3
- Objective: N/A — Phase 3 is backend-only
- Requirement IDs: NFR-002 (N/A this phase)
- Preconditions: TASK-P3-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason in phase log; no UI changed.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded with reason.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P3-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-96: Review data leakage and model validity for Phase 3
- Objective: N/A — no ML code changed in Phase 3 (import re-score hook is a no-op until Phase 4)
- Requirement IDs: MLR-* (N/A this phase)
- Preconditions: TASK-P3-95 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P3-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-97: Debug and correct Phase 3 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P3-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test-backend`; `cd backend && uv run pytest --cov=app --cov-report=term-missing -q`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P3-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-98: Rerun the affected regression suite for Phase 3
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P3-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make reset && make test-backend && make openapi && git diff --exit-code docs/openapi.json`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P3-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P3-99: Update documents, decision log, blocker log, and evidence for Phase 3
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P3-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `backend/app/{schemas,security,main}.py`, `backend/app/api/**`, `backend/app/services/{audit,alerts,csv_import}.py`, `backend/scripts/**`, `docs/openapi.json`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 3 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P3-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 4: Data validation, features, baseline ML, evaluation, inference contract

Point-in-time features, honest baselines, evaluation artifacts, and the scoring contract.

### Write-scope conflict matrix (Phase 4)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P4-01 | ml-data-engineer | `ml/features.py` | — |
| P4-02 | ml-data-engineer | `ml/train.py`, `scripts/train.py` | — |
| P4-03 | ml-data-engineer | `ml/evaluate.py` | P4-04 |
| P4-04 | ml-data-engineer | `ml/registry.py` | P4-03 |
| P4-05 | ml-data-engineer | `ml/explain.py` | P4-07 |
| P4-06 | ml-data-engineer | `services/risk.py`, `services/scoring.py` | P4-07 |
| P4-07 | backend-engineer | `api/model.py` | P4-05, P4-06 |
| P4-08 | integration-lead | `schemas.py`, `api/__init__.py`, `docs/openapi.json` | — (serialized) |
| P4-09 | qa-engineer | `backend/tests/ml/**` + listed test files | — |

ml-data-engineer and backend-engineer write disjoint files.

### TASK-P4-01: Implement point-in-time feature engineering and labels
- Objective: Build the shipment feature matrix and `is_delayed` label without leakage.
- Requirement IDs: MLR-001, MLR-002, DR-003
- Preconditions: TASK-P3-99 passed
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/ml/__init__.py`, `backend/app/ml/features.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009
- Exact paths to inspect: `docs/TSD.md` feature specification
- Exact paths allowed to create/modify: `backend/app/ml/__init__.py`, `backend/app/ml/features.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Features as of order date: planned_lead_time_days, transport_mode, product_category, quantity (log), is_cold_chain, supplier tier/criticality/baseline_lead_time, supplier_delay_rate_90d and _365d (only shipments with actual_date < order_date, excluding self), supplier_lead_time_drift_90d, region_event_max_severity_14d (event_date ≤ order_date), upstream_delay_rate_90d (ADR-007), month sin/cos. Label from actual vs expected with DELAY_THRESHOLD_DAYS; open shipments get no label.
- Why this approach: Leakage controls are the main validity risk (MLR-002).
- Inputs and outputs: In: DB tables. Out: DataFrame X, y, meta.
- Edge/error states: Supplier with no history → NaN (imputed in pipeline), plus `history_count` feature.
- Security/privacy checks: No identifiers used as features.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py` (T-ML-001, T-ML-002, T-ML-003).
- Commands to verify: `cd backend && uv run pytest tests/ml/test_features.py -q`
- Acceptance criteria: Point-in-time test: mutating any future outcome does not change earlier rows' features.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P3-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-02: Implement training: baselines, candidates, champion, calibration, threshold
- Objective: Train per ADR-004 with time split and deterministic seed.
- Requirement IDs: FR-007, MLR-003, MLR-004, MLR-005, MLR-007, MLR-008, MLR-011
- Preconditions: TASK-P4-01
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/ml/train.py`, `backend/scripts/train.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009, `backend/app/ml/features.py`
- Exact paths to inspect: ADR-004
- Exact paths allowed to create/modify: `backend/app/ml/train.py`, `backend/scripts/train.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Sort completed shipments by order_date; 60/20/20 split with recorded boundary dates; sklearn Pipelines (ColumnTransformer: median impute + scale numeric, most-frequent impute + one-hot categorical); LR balanced; RF balanced_subsample n=300 min_leaf=5; supplier-history heuristic; DummyClassifier(prior); champion by validation PR-AUC; sigmoid calibration on validation (FrozenEstimator); F1-optimal threshold on validation; test evaluated once.
- Why this approach: Honest comparison with simple baselines (master prompt §7).
- Inputs and outputs: In: features. Out: fitted champion, predictions per split.
- Edge/error states: Single-class split → training fails loudly; previous model stays active.
- Security/privacy checks: Artifacts written only under ARTIFACTS_DIR.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py` (T-ML-004, T-ML-005), `backend/tests/ml/test_ml_validity.py` (T-ML-006, T-ML-008).
- Commands to verify: `make train`
- Acceptance criteria: Champion selected without touching test; threshold stored.
- Evidence to record: Train log with split dates, counts.
- Rollback/recovery: Restore previous artifacts dir.
- Dependencies: TASK-P4-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-03: Implement evaluation report generation
- Objective: Write `artifacts/evaluation_report.json` with metrics for champion and baselines.
- Requirement IDs: FR-008, MLR-006, MLR-008, MLR-012, MLR-013
- Preconditions: TASK-P4-02
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/ml/metrics.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009, `backend/app/ml/train.py`
- Exact paths to inspect: PRD MLR-006
- Exact paths allowed to create/modify: `backend/app/ml/metrics.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Per model on test: precision, recall, F1, PR-AUC, ROC-AUC, Brier, confusion matrix, 10-bin reliability, base rate, accuracy (secondary); calibration before/after for champion; limitations list; synthetic-data notice; slot for forecast MAE (filled in Phase 6).
- Why this approach: Reproducible, non-misleading evidence.
- Inputs and outputs: Out: JSON report (stable key order).
- Edge/error states: Undefined metric (no positives) → null with reason.
- Security/privacy checks: No row-level data in report.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py` (T-ML-007, T-ML-009, T-ML-013).
- Commands to verify: `make train && jq '.models | keys' backend/artifacts/evaluation_report.json`
- Acceptance criteria: Report schema test passes.
- Evidence to record: Report excerpt (copied, not retyped).
- Rollback/recovery: Revert file.
- Dependencies: TASK-P4-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-04: Implement model registry metadata and model_versions row
- Objective: Persist artifact + metadata and register active version.
- Requirement IDs: MLR-010, FR-007
- Preconditions: TASK-P4-02
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/ml/registry.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009
- Exact paths to inspect: PRD MLR-010
- Exact paths allowed to create/modify: `backend/app/ml/registry.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: joblib dump; metadata JSON (version `v<YYYYMMDD>-<hash8>`, trained_at, seed, features, split dates, counts, class balance, dataset SHA-256, threshold, library versions); single `is_active` row; load_active() for inference.
- Why this approach: Traceable model versions in UI (FR-013).
- Inputs and outputs: Out: model.joblib, model_metadata.json, DB row.
- Edge/error states: Corrupt/missing artifact → load returns None → API 503.
- Security/privacy checks: joblib loaded only from ARTIFACTS_DIR written by this app (trust boundary noted in threat model).
- Tests to add or update: `backend/tests/ml/test_ml_validity.py` (T-ML-011).
- Commands to verify: `cd backend && uv run pytest tests/ml/test_registry.py -q`
- Acceptance criteria: Active version unique; metadata complete.
- Evidence to record: Metadata JSON excerpt.
- Rollback/recovery: Restore previous artifacts.
- Dependencies: TASK-P4-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-05: Implement local explanations and global importance
- Objective: Occlusion attribution per assessment and permutation importance.
- Requirement IDs: FR-013, MLR-009
- Preconditions: TASK-P4-04
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/ml/explain.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009, `backend/app/ml/registry.py`
- Exact paths to inspect: PRD MLR-009
- Exact paths allowed to create/modify: `backend/app/ml/explain.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: For each feature, replace with training median/mode and record Δprobability; top 5 by |Δ| with direction and human-readable label/value; permutation importance on validation stored in metadata.
- Why this approach: Model-agnostic and honest (labelled approximate).
- Inputs and outputs: In: model, feature row. Out: factor list.
- Edge/error states: Ties → stable ordering by feature name.
- Security/privacy checks: None.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py` (T-ML-010).
- Commands to verify: `cd backend && uv run pytest tests/ml/test_explain.py -q`
- Acceptance criteria: Factors deterministic and sum-sign consistent with direction.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P4-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-06: Implement risk fusion, scoring service, and alert generation hook
- Objective: Compute assessments for suppliers (reference order) and open shipments; fuse components; create alerts.
- Requirement IDs: FR-006, FR-014, MLR-001, NFR-009
- Preconditions: TASK-P4-05
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/services/risk.py`, `backend/app/services/scoring.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/config.py`, `backend/app/db.py`, `docs/TSD.md`, ADR-003/004/009, `backend/app/ml/**`, `backend/app/services/alerts.py`, `backend/app/services/audit.py`
- Exact paths to inspect: ADR-009
- Exact paths allowed to create/modify: `backend/app/services/risk.py`, `backend/app/services/scoring.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `fuse(components, weights) → index 0–100`; band via cut-offs; action map; components: ml (calibrated prob), anomaly/external/network via provider interfaces returning 0.0 until Phase 6; write new current assessments, mark old non-current; call `upsert_alert_for_assessment`; `risk.rescored` audit event; wire into reset and import hooks.
- Why this approach: Separates probability from composite index (ADR-009).
- Inputs and outputs: In: DB + model. Out: assessments, alerts.
- Edge/error states: No active model → raise ModelUnavailable → 503.
- Security/privacy checks: Weights only from config.
- Tests to add or update: `backend/tests/unit/test_risk_network.py` (T-UNIT-001, T-UNIT-002), `backend/tests/api/test_read_endpoints.py` (T-API-007, T-API-008).
- Commands to verify: `make reset && cd backend && uv run pytest tests/unit/test_risk_fusion.py tests/api/test_scoring.py -q`
- Acceptance criteria: Weighted components equal index ±0.5; re-score idempotent for alerts.
- Evidence to record: Test output; count of alerts by action after reset.
- Rollback/recovery: Revert files; `make reset`.
- Dependencies: TASK-P4-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-07: Expose model metadata and evaluation endpoints
- Objective: `GET /api/model/current`, `GET /api/model/evaluation`.
- Requirement IDs: FR-008, MLR-010
- Preconditions: TASK-P4-04
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/api/data.py`
- Read-only dependencies: `backend/app/ml/registry.py`, `backend/app/schemas.py`
- Exact paths to inspect: TSD model endpoints
- Exact paths allowed to create/modify: `backend/app/api/data.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Read active metadata/report; 404 ErrorResponse 'evaluation not available' when missing.
- Why this approach: UI evaluation page (FR-008).
- Inputs and outputs: Out: ModelMetadata, EvaluationReport.
- Edge/error states: Missing artifacts → 404 with guidance.
- Security/privacy checks: Read-only.
- Tests to add or update: `backend/tests/api/test_read_endpoints.py` (T-API-017).
- Commands to verify: `cd backend && uv run pytest tests/api/test_model.py -q`
- Acceptance criteria: Payload equals artifact JSON.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P4-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-08: Integrate Phase 4 routers, schemas, and OpenAPI
- Objective: Register model router; add/adjust ML-related schemas; regenerate contract.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P4-06, TASK-P4-07
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/schemas.py`, `backend/app/api/__init__.py`, `docs/openapi.json`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: Phase 4 diff
- Exact paths allowed to create/modify: `backend/app/schemas.py`, `backend/app/api/__init__.py`, `docs/openapi.json`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Serialized contract update; `make openapi`.
- Why this approach: Single contract owner.
- Inputs and outputs: Out: updated openapi.json.
- Edge/error states: Breaking change → ICR documented.
- Security/privacy checks: Contract prohibited-op test still passes.
- Tests to add or update: T-CON-001..004.
- Commands to verify: `make openapi && cd backend && uv run pytest tests/contract -q`
- Acceptance criteria: Contract tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P4-06, TASK-P4-07
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-09: Write ML validity, determinism, and scoring tests
- Objective: Own ML tests including leakage and determinism.
- Requirement IDs: MLR-002, MLR-003, MLR-011, NFR-009
- Preconditions: TASK-P4-08
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/ml/**`, `backend/tests/unit/test_risk_network.py`, `backend/tests/api/test_{scoring,model}.py`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: Phase 4 modules
- Exact paths allowed to create/modify: `backend/tests/ml/**`, `backend/tests/unit/test_risk_network.py`, `backend/tests/api/test_{scoring,model}.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Tests listed in TASK-P4-01..07 plus T-ML-012 (two trainings identical except trained_at), T-API-020 (two resets identical dashboard).
- Why this approach: QA-owned validity checks.
- Inputs and outputs: Out: tests.
- Edge/error states: Slow tests marked `ml` and kept < 60 s total.
- Security/privacy checks: Synthetic only.
- Tests to add or update: T-ML-*, T-UNIT-001, T-UNIT-002, T-API-007, T-API-008, T-API-017.
- Commands to verify: `cd backend && uv run pytest tests/ml -q`
- Acceptance criteria: All pass.
- Evidence to record: pytest summary.
- Rollback/recovery: Revert tests.
- Dependencies: TASK-P4-08
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-90: Review requirement traceability for Phase 4
- Objective: Confirm every requirement touched in Phase 4 (ML pipeline) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 4 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P4-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 4 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-91: Review architecture and API contract for Phase 4
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P4-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P4-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-92: Review tests and coverage for Phase 4
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P4-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P4-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test-backend`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P4-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-93: Run lint, type, and build checks for Phase 4
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P4-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: N/A for frontend; `make train` must succeed
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P4-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-94: Run security, privacy, and secret scan for Phase 4
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P4-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P4-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-95: Review accessibility for Phase 4
- Objective: N/A — Phase 4 is backend/ML-only
- Requirement IDs: NFR-002 (N/A this phase)
- Preconditions: TASK-P4-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason in phase log; no UI changed.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded with reason.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P4-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-96: Review data leakage and model validity for Phase 4
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P4-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P4-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-97: Debug and correct Phase 4 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P4-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test-backend`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P4-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-98: Rerun the affected regression suite for Phase 4
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P4-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make reset && make test-backend && make openapi && git diff --exit-code docs/openapi.json`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P4-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P4-99: Update documents, decision log, blocker log, and evidence for Phase 4
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P4-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `backend/app/ml/**`, `backend/app/services/{risk,scoring}.py`, `backend/app/api/data.py`, `backend/scripts/train.py`, `docs/openapi.json`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 4 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P4-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 5: Frontend shell, dashboard, suppliers, shipments, alerts, review workflow

Core UI with loading/empty/error/success states everywhere.

### Write-scope conflict matrix (Phase 5)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P5-01 | frontend-engineer | `src/api/client.ts`, `hooks.ts` | — |
| P5-02 | frontend-engineer | `App.tsx`, `routes.tsx`, shell components, `styles.css` | — |
| P5-03 | frontend-engineer | `components/charts/**` | — |
| P5-04 | frontend-engineer (A) | `pages/Dashboard.tsx` | P5-05..07 |
| P5-05 | frontend-engineer (B) | `pages/Suppliers.tsx`, `SupplierDetail.tsx` | P5-04, 06, 07 |
| P5-06 | frontend-engineer (C) | `pages/Shipments.tsx`, `ShipmentDetail.tsx` | P5-04, 05, 07 |
| P5-07 | frontend-engineer (D) | `pages/Alerts.tsx`, `AlertDetail.tsx`, `components/AuditHistory.tsx` | P5-04..06 |
| P5-08 | frontend-engineer | `pages/About.tsx`, `AuditLog.tsx` | — |
| P5-09 | qa-engineer | `*.test.tsx`, `src/test/**` | — |

`routes.tsx` is written once in P5-02 with all routes pointing at page modules; page tasks never edit it. `schema.d.ts` is regenerated only by integration-lead.

### TASK-P5-01: Generate API types and build the API client and hooks
- Objective: Typed fetch client from `docs/openapi.json`; data hooks with loading/error state.
- Requirement IDs: FR-021, NFR-004, NFR-005
- Preconditions: TASK-P4-99 passed
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture)
- Exact paths to inspect: `docs/openapi.json`
- Exact paths allowed to create/modify: `frontend/src/api/client.ts`, `frontend/src/api/hooks.ts` (and generated `frontend/src/api/schema.d.ts` via `npm run types`, regenerated only by integration-lead)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `apiFetch<T>()` adds `X-Demo-User` from persona context, parses ErrorResponse into typed ApiError (status, code, message, details); `useApi(path, params)` returns {data, error, loading, reload}; mutation helper with 409 handling.
- Why this approach: Contract-synchronised types (ADR-011).
- Inputs and outputs: In: openapi.json. Out: client, hooks.
- Edge/error states: Network failure → ApiError code `network`.
- Security/privacy checks: No tokens stored; persona persisted in `localStorage` via PersonaContext (try/catch, per TSD §7).
- Tests to add or update: `frontend/src/test/app.test.tsx` (T-FE-API).
- Commands to verify: `cd frontend && npm run gen:types && npm run typecheck && npm run test -- --run api`
- Acceptance criteria: Client compiles against generated types; tests pass.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P4-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-02: Build the app shell: layout, routes, disclaimer, persona switcher, shared states
- Objective: Navigation, routing, global disclaimer banner, persona switcher, DataState and RiskBadge components.
- Requirement IDs: FR-020, FR-021, NFR-001, NFR-002
- Preconditions: TASK-P5-01
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/App.tsx`, `frontend/src/App.tsx`, `frontend/src/components/{Layout,DisclaimerBanner,PersonaSwitcher,DataState,RiskBadge,SyntheticTag}.tsx`, `frontend/src/styles.css`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/api/**`
- Exact paths to inspect: TSD UI routes
- Exact paths allowed to create/modify: `frontend/src/App.tsx`, `frontend/src/App.tsx`, `frontend/src/components/{Layout,DisclaimerBanner,PersonaSwitcher,DataState,RiskBadge,SyntheticTag}.tsx`, `frontend/src/styles.css`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Routes: `/`, `/suppliers`, `/suppliers/:id`, `/shipments`, `/shipments/:id`, `/alerts`, `/alerts/:id`, `/network`, `/model`, `/data`, `/audit`, `/about`, 404; skip link; landmarks; RiskBadge = text + icon shape + colour; DataState renders loading skeleton / empty / error+Retry; CSS tokens with AA contrast and visible `:focus-visible` ring.
- Why this approach: Consistent states and accessibility on every screen.
- Inputs and outputs: Out: shell.
- Edge/error states: Unknown route → NotFound page.
- Security/privacy checks: No dangerouslySetInnerHTML.
- Tests to add or update: `frontend/src/test/components.test.tsx` (T-FE-SHELL, T-FE-SHELL, T-FE-CHART, T-FE-BADGE).
- Commands to verify: `cd frontend && npm run lint && npm run typecheck && npm run test -- --run`
- Acceptance criteria: Shell renders; banner on all routes.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-03: Build accessible SVG chart components with table alternatives
- Objective: Bar (band distribution), line/area (trend with band), and sparkline components.
- Requirement IDs: FR-001, FR-009, NFR-002
- Preconditions: TASK-P5-02
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/components/charts/**` (excluding tests)
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture)
- Exact paths to inspect: SDD visualization choices
- Exact paths allowed to create/modify: `frontend/src/components/charts/**` (excluding tests)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Pure SVG with `role=img`, `aria-label` summary, `<details>` data table alternative; patterns/labels so series are distinguishable without colour.
- Why this approach: No heavy chart dependency; full accessibility control.
- Inputs and outputs: In: typed series. Out: SVG.
- Edge/error states: Empty series → 'No data' text.
- Security/privacy checks: None.
- Tests to add or update: `frontend/src/test/components.test.tsx` (T-FE-CHART, T-A11Y-001).
- Commands to verify: `cd frontend && npm run test -- --run charts`
- Acceptance criteria: Charts render with accessible names and tables.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-04: Build the Dashboard page
- Objective: Exposure KPIs, band distribution, top suppliers, recent alerts, trend.
- Requirement IDs: FR-001, FR-020
- Preconditions: TASK-P5-03
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/Dashboard.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: `/api/dashboard/summary` contract
- Exact paths allowed to create/modify: `frontend/src/pages/Dashboard.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Uses DataState; KPI cards with explanatory captions ('composite risk index, not a probability').
- Why this approach: Demo step 2.
- Inputs and outputs: In: DashboardSummary.
- Edge/error states: has_data=false → empty state linking to Data page.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts` (T-FE-CHART).
- Commands to verify: `cd frontend && npm run test -- --run Dashboard`
- Acceptance criteria: Loading/empty/error/success covered by tests.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P5-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-05: Build supplier list and supplier detail pages
- Objective: Searchable/filterable registry and detail page with assessment, shipments, alerts.
- Requirement IDs: FR-002, FR-003, DR-001
- Preconditions: TASK-P5-03
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/Suppliers.tsx`, `frontend/src/pages/SupplierDetail.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: Supplier endpoints
- Exact paths allowed to create/modify: `frontend/src/pages/Suppliers.tsx`, `frontend/src/pages/SupplierDetail.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: URL-synced filters; accessible table with sortable column buttons (`aria-sort`); detail sections with placeholders for trend/anomaly/network/explain (filled Phase 6/7).
- Why this approach: Demo step 3.
- Inputs and outputs: In: Page<SupplierSummary>, SupplierDetail.
- Edge/error states: 404 → 'Supplier not found'.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/demo-flow.spec.ts` (T-FE-SHELL), `frontend/e2e/demo-flow.spec.ts` (T-FE-SHELL).
- Commands to verify: `cd frontend && npm run test -- --run Supplier`
- Acceptance criteria: Filters and states tested.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-06: Build shipment list and shipment detail pages
- Objective: Shipment registry and detail with dates, status, observations placeholder, assessment.
- Requirement IDs: FR-004, FR-005
- Preconditions: TASK-P5-03
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/Shipments.tsx`, `frontend/src/pages/ShipmentDetail.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: Shipment endpoints
- Exact paths allowed to create/modify: `frontend/src/pages/Shipments.tsx`, `frontend/src/pages/ShipmentDetail.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: As P5-05; delivered shipments show outcome and 'scored at order date' note.
- Why this approach: J2.
- Inputs and outputs: In: Page<ShipmentSummary>, ShipmentDetail.
- Edge/error states: 404 handling.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts` (T-FE-STATE), `frontend/e2e/pages.spec.ts` (T-FE-STATE).
- Commands to verify: `cd frontend && npm run test -- --run Shipment`
- Acceptance criteria: States tested.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-07: Build alert queue, alert detail review form, and audit history
- Objective: Alert list, review form (action/status/owner/note), conflict handling, audit history component.
- Requirement IDs: FR-014, FR-015, FR-016
- Preconditions: TASK-P5-03
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/Alerts.tsx`, `frontend/src/pages/AlertDetail.tsx`, `frontend/src/components/Lists.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: Alert endpoints, PRD §7/§12
- Exact paths allowed to create/modify: `frontend/src/pages/Alerts.tsx`, `frontend/src/pages/AlertDetail.tsx`, `frontend/src/components/Lists.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Radio group for flag/escalate/mitigate with definitions; status select limited to valid transitions; owner select of personas; note textarea (required for mitigate); show recommended vs chosen action; 403/409/422 messages with reload on 409; success live region.
- Why this approach: Demo steps 7–8.
- Inputs and outputs: In: AlertDetail. Out: PATCH/POST.
- Edge/error states: Viewer persona → form disabled with explanation.
- Security/privacy checks: Text rendered as text only.
- Tests to add or update: `frontend/src/test/forms.test.tsx` (T-FE-REVIEW), `frontend/e2e/demo-flow.spec.ts` (T-FE-SHELL).
- Commands to verify: `cd frontend && npm run test -- --run Alert`
- Acceptance criteria: Review flow and error paths tested.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-08: Build About and global Audit Log pages
- Objective: Limitations, provenance, prohibited actions; global audit list.
- Requirement IDs: FR-020, FR-023, FR-024, MLR-012, NFR-012
- Preconditions: TASK-P5-07
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/About.tsx`, `frontend/src/pages/AuditLog.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: PRD §12, MLR-012
- Exact paths allowed to create/modify: `frontend/src/pages/About.tsx`, `frontend/src/pages/AuditLog.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Static content reviewed against truthfulness checklist; audit filters (actor, entity type).
- Why this approach: Demo step 11; FR-024.
- Inputs and outputs: In: /api/audit.
- Edge/error states: Empty audit state.
- Security/privacy checks: None.
- Tests to add or update: `frontend/src/test/app.test.tsx` (T-FE-SHELL), `frontend/e2e/pages.spec.ts` (T-FE-SHELL).
- Commands to verify: `cd frontend && npm run test -- --run About AuditLog`
- Acceptance criteria: Truthfulness test passes (no forbidden claims).
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-07
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-09: Write frontend component and accessibility tests
- Objective: Own frontend tests including axe scan of each page.
- Requirement IDs: NFR-002, NFR-005
- Preconditions: TASK-P5-02..08
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/**/*.test.tsx`, `frontend/src/test/*.test.tsx`, `frontend/src/test/**`
- Read-only dependencies: `frontend/src/**` (non-test)
- Exact paths to inspect: Phase 5 pages/components
- Exact paths allowed to create/modify: `frontend/src/**/*.test.tsx`, `frontend/src/test/*.test.tsx`, `frontend/src/test/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: MSW-free fetch mocks via `vi.fn`; `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)` renders each page with mock data and runs axe-core (T-A11Y-001); content test scans rendered text for forbidden claims (guaranteed, 99% accurate, saves $, autonomous).
- Why this approach: QA-owned tests; NFR-002.
- Inputs and outputs: Out: tests.
- Edge/error states: Component change needed → ICR.
- Security/privacy checks: Synthetic mock data.
- Tests to add or update: All T-FE-* for Phase 5.
- Commands to verify: `make test-frontend`
- Acceptance criteria: All pass; 0 serious/critical axe violations.
- Evidence to record: Vitest summary.
- Rollback/recovery: Revert tests.
- Dependencies: TASK-P5-02..08
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-90: Review requirement traceability for Phase 5
- Objective: Confirm every requirement touched in Phase 5 (Frontend shell and core screens) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 5 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `frontend/src/**`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P5-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 5 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-91: Review architecture and API contract for Phase 5
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P5-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `frontend/src/**`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `frontend/src/**`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P5-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-92: Review tests and coverage for Phase 5
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P5-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/**`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P5-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test-frontend`; `cd frontend && npm run test -- --run --coverage`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P5-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-93: Run lint, type, and build checks for Phase 5
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P5-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/**`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Build failure → owning frontend task fixes.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `cd frontend && npm run lint && npm run typecheck && npm run build`; `make lint`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P5-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-94: Run security, privacy, and secret scan for Phase 5
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P5-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `frontend/src/**`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `frontend/src/**`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P5-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-95: Review accessibility for Phase 5
- Objective: Verify keyboard access, visible focus, labels, contrast, and non-colour risk cues on changed UI.
- Requirement IDs: NFR-002
- Preconditions: TASK-P5-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/pages/**`, `frontend/src/components/**`
- Exact paths allowed to create/modify: `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run axe component tests and (Phase 8+) Playwright axe scan; manual keyboard pass: Tab order, Enter/Space activation, Escape closes dialogs, focus ring visible.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Commands to verify: `cd frontend && npm run test -- --run a11y`; `make e2e` (Phase 8+)
- Acceptance criteria: 0 serious/critical axe violations; manual keyboard smoke passes.
- Evidence to record: axe summary and manual checklist.
- Rollback/recovery: N/A.
- Dependencies: TASK-P5-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-96: Review data leakage and model validity for Phase 5
- Objective: N/A — no ML code changed in Phase 5 (UI wording reviewed for certainty claims in TASK-P5-92)
- Requirement IDs: MLR-* (N/A this phase)
- Preconditions: TASK-P5-95 Done
- Owner agent: qa-engineer
- Exclusive write scope: None
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/**`
- Exact paths allowed to create/modify: None
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Record N/A reason.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: None.
- Commands to verify: N/A
- Acceptance criteria: N/A recorded.
- Evidence to record: N/A note.
- Rollback/recovery: N/A.
- Dependencies: TASK-P5-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-97: Debug and correct Phase 5 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P5-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test-frontend`; `cd frontend && npm run test -- --run --coverage`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P5-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-98: Rerun the affected regression suite for Phase 5
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P5-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make test && cd frontend && npm run build`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P5-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P5-99: Update documents, decision log, blocker log, and evidence for Phase 5
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P5-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 5 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P5-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 6: Forecast, anomaly, external-signal, and supplier-network demo modules

The four supporting signal modules, fused into scoring and shown in the UI.

### Write-scope conflict matrix (Phase 6)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P6-01 | backend-engineer (A) | `services/forecast.py`, trend route in `api/suppliers.py` | P6-02..04 |
| P6-02 | backend-engineer (B) | `services/anomaly.py`, `api/anomalies.py` | P6-01, 03, 04 |
| P6-03 | backend-engineer (C) | `services/signals/**`, `api/signals.py`, outage route in `api/admin.py` | P6-01, 02, 04 |
| P6-04 | backend-engineer (D) | `services/network.py`, `api/network.py` | P6-01..03 |
| P6-05 | ml-data-engineer | `services/scoring.py`, `ml/evaluate.py` | — |
| P6-06 | integration-lead | `schemas.py`, `api/__init__.py`, `openapi.json`, `schema.d.ts` | — (serialized) |
| P6-07 | frontend-engineer (A) | listed components, `Network.tsx`, `SupplierDetail.tsx`, `ShipmentDetail.tsx` | P6-08 |
| P6-08 | frontend-engineer (B) | `pages/DataImport.tsx` | P6-07 |
| P6-09 | qa-engineer | tests | — |

`api/suppliers.py` and `api/admin.py` are touched by exactly one task each in this phase.

### TASK-P6-01: Implement trend and forecast service and supplier trend endpoint
- Objective: Weekly observed vs expected lead time with SES forecast and naive comparison.
- Requirement IDs: FR-009, MLR-013
- Preconditions: TASK-P5-99 passed
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/forecast.py`, `backend/app/api/entities.py` (trend route only)
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: ADR-005
- Exact paths allowed to create/modify: `backend/app/services/forecast.py`, `backend/app/api/entities.py` (trend route only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Weekly buckets to as-of; alpha grid {0.1..0.9} by one-step MAE on history; 4-week forecast with ±1.96σ residual band; naive last-value MAE on last 8 weeks; < 8 weeks → `insufficient_history`.
- Why this approach: Transparent forecast (ADR-005).
- Inputs and outputs: Out: TrendResponse.
- Edge/error states: Gaps in weeks → carried as null, not zero.
- Security/privacy checks: Read-only.
- Tests to add or update: `backend/tests/unit/test_anomaly_forecast.py` (T-UNIT-004, T-ML-014), `backend/tests/api/test_read_endpoints.py` (T-API-005).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_forecast.py -q`
- Acceptance criteria: SES matches hand-computed example; insufficient-history path tested.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-02: Implement anomaly detection service and endpoint
- Objective: Temperature and lead-time anomalies per ADR-006.
- Requirement IDs: FR-010, MLR-014
- Preconditions: TASK-P5-99 passed
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/anomaly.py`, `backend/app/api/entities.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: ADR-006
- Exact paths allowed to create/modify: `backend/app/services/anomaly.py`, `backend/app/api/entities.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Robust z (0.6745·(x−median)/MAD, MAD=0 guard); cold-chain 2–8 °C rule; severity normalisation; trailing 90-day lead-time window ending at as-of; endpoint filters supplier_id/shipment_id/kind.
- Why this approach: Explainable anomalies.
- Inputs and outputs: Out: AnomalyOut list.
- Edge/error states: MAD=0 → only rule-based check.
- Security/privacy checks: Read-only.
- Tests to add or update: `backend/tests/unit/test_anomaly_forecast.py` (T-UNIT-003, T-ML-015), `backend/tests/api/test_read_endpoints.py` (T-API-015).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_anomaly.py -q`
- Acceptance criteria: Boundary tests at 3.5 and 2/8 °C pass; demo supplier has ≥1 anomaly.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-03: Implement external signal providers, signal endpoints, and outage toggle
- Objective: Fixture provider (default), optional Open-Meteo provider, fallback logic, status/refresh/outage endpoints.
- Requirement IDs: FR-011, FR-025, NFR-004, NFR-011, DR-005
- Preconditions: TASK-P5-99 passed
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/signals/__init__.py`, `backend/app/services/signals/base.py`, `backend/app/services/signals/fixture.py`, `backend/app/services/signals/openmeteo.py`, `backend/app/api/data.py`, `backend/app/api/data.py` (outage route only)
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`, `backend/data/fixtures/external_events.json`
- Exact paths to inspect: ADR-010
- Exact paths allowed to create/modify: `backend/app/services/signals/__init__.py`, `backend/app/services/signals/base.py`, `backend/app/services/signals/fixture.py`, `backend/app/services/signals/openmeteo.py`, `backend/app/api/data.py`, `backend/app/api/data.py` (outage route only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `SignalProvider` Protocol; fixture loads JSON → upsert events (`source='fixture'`); Open-Meteo via httpx with `EXTERNAL_TIMEOUT_SECONDS`, maps heavy precipitation/wind to weather events; any exception/timeout/malformed payload or simulated outage → status degraded + fixture fallback; audit `signals.refreshed`/`signals.outage_toggled`.
- Why this approach: Offline-first with graceful degradation.
- Inputs and outputs: Out: SignalStatus, events.
- Edge/error states: Live mode with no network → degraded, app still works.
- Security/privacy checks: Outbound host fixed in code (no user-supplied URLs → no SSRF); timeout bounded.
- Tests to add or update: `backend/tests/unit/test_seed_signals_workflow.py` (T-UNIT-012, T-UNIT-013), `backend/tests/api/test_mutations.py` (T-API-016, T-API-023).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_signals.py tests/api/test_signals.py -q`
- Acceptance criteria: Fallback paths tested with mocked httpx; offline test passes.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-04: Implement supplier network service and endpoint
- Objective: Graph build, propagation heuristic network_score, `GET /api/network`.
- Requirement IDs: FR-012, MLR-002
- Preconditions: TASK-P5-99 passed
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/services/network.py`, `backend/app/api/entities.py`
- Read-only dependencies: `backend/app/models.py`, `backend/app/schemas.py`, `backend/app/db.py`, `backend/app/config.py`, `docs/TSD.md`
- Exact paths to inspect: ADR-007
- Exact paths allowed to create/modify: `backend/app/services/network.py`, `backend/app/api/entities.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Adjacency from supplier_relationships; network_score = max over upstream within 2 hops of decay^(hops−1)·weight·own_risk; nodes with tier, band, score; edges with weight; 'Our Company' sink node; label `method: graph_propagation_heuristic`.
- Why this approach: Honest graph feature (not GNN).
- Inputs and outputs: Out: NetworkGraph.
- Edge/error states: Cycles guarded by visited set; isolated nodes allowed.
- Security/privacy checks: Read-only.
- Tests to add or update: `backend/tests/unit/test_risk_network.py` (T-UNIT-005), `backend/tests/api/test_read_endpoints.py` (T-API-014).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_network.py -q`
- Acceptance criteria: Hand-computed propagation example passes.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P5-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-05: Wire anomaly, external, and network components into scoring and evaluation
- Objective: Replace Phase 4 zero-component providers with real ones; add forecast MAE to evaluation report.
- Requirement IDs: FR-006, MLR-013, NFR-009
- Preconditions: TASK-P6-01..04
- Owner agent: ml-data-engineer
- Exclusive write scope: `backend/app/services/scoring.py`, `backend/app/ml/metrics.py`
- Read-only dependencies: `backend/app/services/{anomaly,network,forecast}.py`, `backend/app/services/signals/**`
- Exact paths to inspect: ADR-009
- Exact paths allowed to create/modify: `backend/app/services/scoring.py`, `backend/app/ml/metrics.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Component providers: anomaly = max severity over entity's last 14 days; external = max severity/5 of events in entity region within 14 days of as-of; network = network_score; evaluation report gets `forecast` block (aggregate SES vs naive MAE).
- Why this approach: Completes the multi-signal fusion.
- Inputs and outputs: Out: richer assessments, report.
- Edge/error states: Component unavailable → 0 with `component_status` noted in evidence.
- Security/privacy checks: None.
- Tests to add or update: `backend/tests/unit/test_risk_network.py` (T-UNIT-001), `backend/tests/ml/test_ml_validity.py` (T-ML-014).
- Commands to verify: `make reset && cd backend && uv run pytest tests/unit/test_risk_fusion.py tests/ml -q`
- Acceptance criteria: Demo supplier band is high or critical with all four components non-zero.
- Evidence to record: Demo supplier assessment JSON excerpt.
- Rollback/recovery: Revert files; `make reset`.
- Dependencies: TASK-P6-01..04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-06: Integrate Phase 6 routers, schemas, OpenAPI, and generated types
- Objective: Register new routers, update schemas and contract, regenerate TS types.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P6-05
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/schemas.py`, `backend/app/api/__init__.py`, `docs/openapi.json`, `frontend/src/api/schema.d.ts`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: Phase 6 diff
- Exact paths allowed to create/modify: `backend/app/schemas.py`, `backend/app/api/__init__.py`, `docs/openapi.json`, `frontend/src/api/schema.d.ts`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Serialized contract update; `make openapi && make types`.
- Why this approach: Single contract owner.
- Inputs and outputs: Out: contract + types.
- Edge/error states: Type break in frontend → ICR to frontend-engineer.
- Security/privacy checks: Prohibited-op test passes.
- Tests to add or update: T-CON-001..004.
- Commands to verify: `make openapi types && cd frontend && npm run typecheck`
- Acceptance criteria: Contract tests and typecheck pass.
- Evidence to record: Command output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P6-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-07: Build trend, anomaly, external-event, and network UI
- Objective: Supplier/shipment detail sections, Network page, signal status banner.
- Requirement IDs: FR-003, FR-005, FR-009, FR-010, FR-011, FR-012, NFR-002
- Preconditions: TASK-P6-06
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/components/{TrendPanel,AnomalyList,EventList,SignalStatusBanner,NetworkGraph}.tsx`, `frontend/src/pages/Network.tsx`, `frontend/src/pages/SupplierDetail.tsx`, `frontend/src/pages/ShipmentDetail.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture)
- Exact paths to inspect: Phase 6 endpoints
- Exact paths allowed to create/modify: `frontend/src/components/{TrendPanel,AnomalyList,EventList,SignalStatusBanner,NetworkGraph}.tsx`, `frontend/src/pages/Network.tsx`, `frontend/src/pages/SupplierDetail.tsx`, `frontend/src/pages/ShipmentDetail.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: TrendPanel uses line chart + band + table; temperature chart shows 2–8 °C band; NetworkGraph: layered SVG by tier, nodes are focusable buttons with band text + shape, arrow-key navigation, side panel with neighbours, text list alternative, 'graph propagation heuristic — not a GNN' caption; SignalStatusBanner in Layout slot shows degraded/fallback state.
- Why this approach: Demo step 4 and 10.
- Inputs and outputs: In: trend/anomaly/events/network payloads.
- Edge/error states: Insufficient history / empty graph states.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts` (T-A11Y-002), `frontend/src/test/app.test.tsx` (T-FE-CSV), `frontend/src/test/components.test.tsx` (T-FE-SHELL).
- Commands to verify: `cd frontend && npm run test -- --run`
- Acceptance criteria: Sections render with states; keyboard nav on graph.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P6-06
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-08: Build the Data page: CSV import, samples, signal controls, reset
- Objective: Upload with dry-run, row-error table, error CSV download, sample downloads, signal refresh/outage toggle, reset button.
- Requirement IDs: FR-011, FR-017, FR-018, FR-019
- Preconditions: TASK-P6-06
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/pages/DataPage.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture), `frontend/src/components/**`
- Exact paths to inspect: Import/admin/signals endpoints
- Exact paths allowed to create/modify: `frontend/src/pages/DataPage.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Labelled file input; results summary; row-error table (row, column, message); admin-only controls disabled for other personas with reason; confirm dialog before reset (focus-trapped, Escape closes).
- Why this approach: Demo steps 1, 9, 10.
- Inputs and outputs: In: file. Out: ImportResult display.
- Edge/error states: 413/415/422 messages.
- Security/privacy checks: Client-side size pre-check (server remains authority).
- Tests to add or update: `frontend/src/test/forms.test.tsx` (T-FE-CSV).
- Commands to verify: `cd frontend && npm run test -- --run DataImport`
- Acceptance criteria: Malformed upload result rendered.
- Evidence to record: Test output.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P6-06
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-09: Write Phase 6 tests
- Objective: Own tests for forecast, anomaly, signals, network, and their UI.
- Requirement IDs: FR-009..FR-012, FR-025, NFR-011
- Preconditions: TASK-P6-01..08
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`
- Read-only dependencies: `backend/app/**`, `frontend/src/**` (non-test)
- Exact paths to inspect: Phase 6 code
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Tests listed in TASK-P6-01..08; offline test monkeypatches httpx to raise; a11y test cases for Network and Data pages.
- Why this approach: QA-owned.
- Inputs and outputs: Out: tests.
- Edge/error states: —
- Security/privacy checks: No real network calls in tests.
- Tests to add or update: T-UNIT-004, T-ML-014, T-UNIT-003, T-ML-015, T-UNIT-012, T-UNIT-013, T-UNIT-005, T-API-016, T-API-023, T-API-014, T-A11Y-002, T-FE-CSV.
- Commands to verify: `make test`
- Acceptance criteria: All pass.
- Evidence to record: Summaries.
- Rollback/recovery: Revert tests.
- Dependencies: TASK-P6-01..08
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-90: Review requirement traceability for Phase 6
- Objective: Confirm every requirement touched in Phase 6 (Forecast, anomaly, external, network) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 6 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P6-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 6 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-91: Review architecture and API contract for Phase 6
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P6-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P6-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-92: Review tests and coverage for Phase 6
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P6-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths to inspect: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P6-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P6-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-93: Run lint, type, and build checks for Phase 6
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P6-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths to inspect: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Build failure → owning task.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`; `cd frontend && npm run build`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P6-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-94: Run security, privacy, and secret scan for Phase 6
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P6-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P6-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-95: Review accessibility for Phase 6
- Objective: Verify keyboard access, visible focus, labels, contrast, and non-colour risk cues on changed UI.
- Requirement IDs: NFR-002
- Preconditions: TASK-P6-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/pages/**`, `frontend/src/components/**`
- Exact paths allowed to create/modify: `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run axe component tests and (Phase 8+) Playwright axe scan; manual keyboard pass: Tab order, Enter/Space activation, Escape closes dialogs, focus ring visible.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Commands to verify: `cd frontend && npm run test -- --run a11y`; `make e2e` (Phase 8+)
- Acceptance criteria: 0 serious/critical axe violations; manual keyboard smoke passes.
- Evidence to record: axe summary and manual checklist.
- Rollback/recovery: N/A.
- Dependencies: TASK-P6-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-96: Review data leakage and model validity for Phase 6
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P6-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P6-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-97: Debug and correct Phase 6 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P6-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test`; `cd backend && uv run pytest --cov=app -q`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P6-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-98: Rerun the affected regression suite for Phase 6
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P6-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make reset && make test && make openapi && git diff --exit-code docs/openapi.json`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P6-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P6-99: Update documents, decision log, blocker log, and evidence for Phase 6
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P6-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `backend/app/services/{forecast,anomaly,network,scoring}.py`, `backend/app/services/signals/**`, `backend/app/api/{anomalies,signals,network,admin}.py`, `frontend/src/**`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 6 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P6-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 7: Explainability, accessibility, security, observability, resilience

Cross-cutting quality work.

### Write-scope conflict matrix (Phase 7)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P7-01 | frontend-engineer | `ExplainPanel.tsx`, three detail pages | P7-02, P7-03 |
| P7-02 | backend-engineer | `main.py`, `scan_secrets.py` | P7-01 |
| P7-03 | backend-engineer | `logging_config.py` | P7-01 |
| P7-04 | frontend-engineer | `ErrorBoundary.tsx`, `App.tsx` | P7-02, P7-03 |
| P7-05 | frontend-engineer | styles, components, pages | — (after P7-01, P7-04) |
| P7-06 | security-reviewer | `docs/SECURITY_FINDINGS.md` | all (read-only) |
| P7-07 | qa-engineer | tests | — |

P7-01 and P7-04 are sequenced (both frontend-engineer, disjoint files); P7-05 runs alone because its scope is broad.

### TASK-P7-01: Build the explanation panel and certainty-language review
- Objective: ExplainPanel with factors, evidence, model version, probability, components, limitations.
- Requirement IDs: FR-013, MLR-009, MLR-012, NFR-012
- Preconditions: TASK-P6-99 passed
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/components/ExplainPanel.tsx`, `frontend/src/pages/SupplierDetail.tsx`, `frontend/src/pages/ShipmentDetail.tsx`, `frontend/src/pages/AlertDetail.tsx`
- Read-only dependencies: `docs/openapi.json`, `frontend/src/api/schema.d.ts`, `docs/TSD.md` (UI routes), `docs/SDD.md` (frontend architecture)
- Exact paths to inspect: AssessmentOut contract
- Exact paths allowed to create/modify: `frontend/src/components/ExplainPanel.tsx`, `frontend/src/pages/SupplierDetail.tsx`, `frontend/src/pages/ShipmentDetail.tsx`, `frontend/src/pages/AlertDetail.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Factor rows: label, value, direction arrow + text ('raises'/'lowers'), magnitude bar with numeric pp; probability shown as 'estimated ~NN% chance of > 2-day delay (calibrated on synthetic data)'; composite components table; model version + trained timestamp; limitations disclosure.
- Why this approach: Explainability requirement; no certainty language.
- Inputs and outputs: In: assessment.
- Edge/error states: No factors → 'Explanation unavailable'.
- Security/privacy checks: None.
- Tests to add or update: `frontend/src/test/components.test.tsx` (T-FE-EXPLAIN).
- Commands to verify: `cd frontend && npm run test -- --run ExplainPanel`
- Acceptance criteria: Panel tested; wording passes truthfulness test.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P6-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-02: Harden backend security controls and dependency scanning
- Objective: Verify headers/CORS/limits; extend `make scan` with pip-audit and npm audit.
- Requirement IDs: NFR-008, DR-007
- Preconditions: TASK-P6-99 passed
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/main.py`, `backend/scripts/scan_secrets.py`
- Read-only dependencies: `docs/THREAT_MODEL.md`
- Exact paths to inspect: THREAT_MODEL mitigations
- Exact paths allowed to create/modify: `backend/app/main.py`, `backend/scripts/scan_secrets.py` (Makefile `scan` target change requested via ICR to integration-lead)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Confirm CSP `default-src 'self'`; request body size guard; ensure 500 handler hides internals; scan script covers `.env*`, private keys, high-entropy strings (redacted).
- Why this approach: Threat-model mitigations implemented and tested.
- Inputs and outputs: Out: hardened config.
- Edge/error states: Offline → audits recorded as skipped in BLOCKERS with reason.
- Security/privacy checks: This task is the control.
- Tests to add or update: `backend/tests/api/test_mutations.py` (T-SEC-005, T-SEC-006).
- Commands to verify: `make scan`
- Acceptance criteria: Tests pass; no High/Critical vulnerabilities unaddressed.
- Evidence to record: Scan output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P6-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-03: Complete observability: request logging and domain events
- Objective: Ensure every request and domain event emits structured logs without sensitive payloads.
- Requirement IDs: NFR-006
- Preconditions: TASK-P7-02
- Owner agent: backend-engineer
- Exclusive write scope: `backend/app/logging_config.py`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: `backend/app/logging_config.py`, middleware
- Exact paths allowed to create/modify: `backend/app/logging_config.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Domain event helper `log_event(name, **safe)`; audit and scoring call it; redaction filter test.
- Why this approach: Debuggable demo.
- Inputs and outputs: Out: JSON logs.
- Edge/error states: Log failure never breaks request.
- Security/privacy checks: No note bodies or CSV rows in logs.
- Tests to add or update: `backend/tests/unit/test_csv_security_logging.py` (T-UNIT-009).
- Commands to verify: `cd backend && uv run pytest tests/unit/test_logging.py -q`
- Acceptance criteria: Log lines parse as JSON with request_id.
- Evidence to record: Sample log line.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P7-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-04: Verify resilience paths end to end
- Objective: Missing model, outage, DB unavailable at readiness, frontend error boundary.
- Requirement IDs: NFR-004, NFR-011, FR-011
- Preconditions: TASK-P7-03
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/components/ErrorBoundary.tsx`, `frontend/src/App.tsx`
- Read-only dependencies: `backend/app/**`
- Exact paths to inspect: Resilience requirements
- Exact paths allowed to create/modify: `frontend/src/components/ErrorBoundary.tsx`, `frontend/src/App.tsx`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Top-level and per-route error boundary with Retry; backend paths already tested; verify UI messages for 503 model unavailable.
- Why this approach: Graceful degradation.
- Inputs and outputs: —
- Edge/error states: Render exception → boundary fallback, not blank page.
- Security/privacy checks: No stack traces shown.
- Tests to add or update: `frontend/src/test/app.test.tsx` (T-FE-SHELL (error boundary)).
- Commands to verify: `cd frontend && npm run test -- --run ErrorBoundary`
- Acceptance criteria: Boundary test passes.
- Evidence to record: Test output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P7-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-05: Run a full accessibility pass and fix issues
- Objective: Keyboard, focus, contrast, labels, non-colour cues across all pages.
- Requirement IDs: NFR-002
- Preconditions: TASK-P7-01, TASK-P7-04
- Owner agent: frontend-engineer
- Exclusive write scope: `frontend/src/styles.css`, `frontend/src/components/**`, `frontend/src/pages/**` (non-test)
- Read-only dependencies: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Exact paths to inspect: axe results
- Exact paths allowed to create/modify: `frontend/src/styles.css`, `frontend/src/components/**`, `frontend/src/pages/**` (non-test)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Fix violations at the source; verify focus order and visible focus on every interactive element; check contrast tokens with a calculator script.
- Why this approach: NFR-002.
- Inputs and outputs: Out: fixes.
- Edge/error states: —
- Security/privacy checks: None.
- Tests to add or update: T-A11Y-001 (owned by qa).
- Commands to verify: `cd frontend && npm run test -- --run a11y`
- Acceptance criteria: 0 serious/critical violations; manual keyboard checklist passes.
- Evidence to record: axe summary + checklist.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P7-01, TASK-P7-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-06: Write security review findings
- Objective: Read-only security review of the full codebase against the threat model.
- Requirement IDs: NFR-007, NFR-008, DR-007, FR-023
- Preconditions: TASK-P7-02
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md`
- Read-only dependencies: Entire repo
- Exact paths to inspect: `backend/app/**`, `frontend/src/**`, `docs/THREAT_MODEL.md`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Check each STRIDE mitigation has code + test; list findings with severity and owner.
- Why this approach: Independent reviewer (master prompt §6).
- Inputs and outputs: Out: findings.
- Edge/error states: Finding in another scope → routed via coordinator.
- Security/privacy checks: Redact any secret-like value.
- Tests to add or update: None.
- Commands to verify: `make scan`
- Acceptance criteria: Findings documented; Critical/High routed.
- Evidence to record: Findings file.
- Rollback/recovery: N/A.
- Dependencies: TASK-P7-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-07: Write Phase 7 tests
- Objective: Own tests for explanation, security headers, logging, resilience, a11y.
- Requirement IDs: FR-013, NFR-002, NFR-004, NFR-006, NFR-008
- Preconditions: TASK-P7-01..05
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`
- Read-only dependencies: app code
- Exact paths to inspect: Phase 7 changes
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Tests listed in P7-01..05.
- Why this approach: QA-owned.
- Inputs and outputs: Out: tests.
- Edge/error states: —
- Security/privacy checks: —
- Tests to add or update: T-FE-EXPLAIN, T-SEC-005, T-SEC-006, T-UNIT-009, T-FE-SHELL (error boundary), T-A11Y-001.
- Commands to verify: `make test`
- Acceptance criteria: All pass.
- Evidence to record: Summaries.
- Rollback/recovery: Revert tests.
- Dependencies: TASK-P7-01..05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-90: Review requirement traceability for Phase 7
- Objective: Confirm every requirement touched in Phase 7 (Explainability, accessibility, security, observability, resilience) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 7 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P7-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 7 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-91: Review architecture and API contract for Phase 7
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P7-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P7-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-92: Review tests and coverage for Phase 7
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P7-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths to inspect: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P7-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test`; coverage commands
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P7-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-93: Run lint, type, and build checks for Phase 7
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P7-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths to inspect: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Build failure → owning task.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`; `cd frontend && npm run build`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P7-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-94: Run security, privacy, and secret scan for Phase 7
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P7-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P7-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-95: Review accessibility for Phase 7
- Objective: Verify keyboard access, visible focus, labels, contrast, and non-colour risk cues on changed UI.
- Requirement IDs: NFR-002
- Preconditions: TASK-P7-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/pages/**`, `frontend/src/components/**`
- Exact paths allowed to create/modify: `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run axe component tests and (Phase 8+) Playwright axe scan; manual keyboard pass: Tab order, Enter/Space activation, Escape closes dialogs, focus ring visible.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Commands to verify: `cd frontend && npm run test -- --run a11y`; `make e2e` (Phase 8+)
- Acceptance criteria: 0 serious/critical axe violations; manual keyboard smoke passes.
- Evidence to record: axe summary and manual checklist.
- Rollback/recovery: N/A.
- Dependencies: TASK-P7-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-96: Review data leakage and model validity for Phase 7
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P7-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P7-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-97: Debug and correct Phase 7 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P7-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test`; coverage commands
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P7-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-98: Rerun the affected regression suite for Phase 7
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P7-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make reset && make test && make scan`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P7-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P7-99: Update documents, decision log, blocker log, and evidence for Phase 7
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P7-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `frontend/src/**`, `backend/app/{main,logging_config}.py`, `backend/scripts/scan_secrets.py`, `docs/SECURITY_FINDINGS.md`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 7 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P7-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 8: Integration, E2E, performance, demo rehearsal, documentation

End-to-end proof of the demo story.

### Write-scope conflict matrix (Phase 8)

| Task | Owner | Write scope | Parallel with |
|---|---|---|---|
| P8-01 | integration-lead | static mount in `main.py`, `Makefile` | — |
| P8-02 | qa-engineer | `frontend/e2e/**`, `playwright.config.ts` | P8-03, P8-05 |
| P8-03 | qa-engineer | `backend/scripts/perf_check.py` | P8-02, P8-05 |
| P8-04 | product-architect | `docs/DEMO_SCRIPT.md` | P8-05 |
| P8-05 | integration-lead | `README.md` | P8-02..04 |

All write scopes are disjoint.

### TASK-P8-01: Serve the built frontend from FastAPI and finalise make run/dev
- Objective: Single-port demo mode and two-process dev mode.
- Requirement IDs: NFR-010, FR-022
- Preconditions: TASK-P7-99 passed
- Owner agent: integration-lead
- Exclusive write scope: `backend/app/main.py` (static mount only), `Makefile`
- Read-only dependencies: `frontend/dist/`
- Exact paths to inspect: `Makefile`, `backend/app/main.py`
- Exact paths allowed to create/modify: `backend/app/main.py` (static mount only), `Makefile`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Mount `frontend/dist` when `SERVE_FRONTEND=true` with SPA fallback for non-`/api` paths; `make run` = build + uvicorn :8000; `make dev` = uvicorn --reload + vite.
- Why this approach: Simple, reliable demo launch.
- Inputs and outputs: Out: running app.
- Edge/error states: dist missing → API still works, root shows build hint.
- Security/privacy checks: Static mount cannot serve files outside dist.
- Tests to add or update: `backend/tests/api/test_static.py` (T-API-024).
- Commands to verify: `make run` then `curl -sf localhost:8000/api/health && curl -sf localhost:8000/ | grep -q '<div id="root"'`
- Acceptance criteria: Both URLs respond.
- Evidence to record: curl output.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P7-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-02: Write Playwright end-to-end critical-path tests
- Objective: E2E specs for the demo story.
- Requirement IDs: FR-001, FR-003, FR-008, FR-011, FR-015, FR-016, FR-017, FR-020, NFR-002
- Preconditions: TASK-P8-01
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/playwright.config.ts`, `frontend/e2e/**`
- Read-only dependencies: app code
- Exact paths to inspect: `docs/DEMO_SCRIPT.md`
- Exact paths allowed to create/modify: `frontend/playwright.config.ts`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: webServer = `make run` on a temp DB after reset; specs per TEST_STRATEGY §6: `demo-flow.spec.ts` (T-E2E-001, incl. disclaimer on every visited route), `csv-import.spec.ts` (T-E2E-002), `outage.spec.ts` (T-E2E-003), `model-evaluation.spec.ts` (T-E2E-004: UI numbers equal `/api/model/evaluation`), `a11y.spec.ts` (T-E2E-005 / T-A11Y-002: axe on every route); dashboard timing for T-PERF-003.
- Why this approach: Proves the demo flow end to end.
- Inputs and outputs: Out: specs, report.
- Edge/error states: Browser download unavailable → BLOCKER with in-app-browser rehearsal fallback.
- Security/privacy checks: Runs against localhost only.
- Tests to add or update: T-E2E-001..005, T-A11Y-002, T-PERF-003.
- Commands to verify: `make e2e`
- Acceptance criteria: All specs pass headless.
- Evidence to record: Playwright summary.
- Rollback/recovery: Revert files.
- Dependencies: TASK-P8-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-03: Measure performance against NFR-003 budgets
- Objective: Timing script for API p95 and reset duration.
- Requirement IDs: NFR-003
- Preconditions: TASK-P8-01
- Owner agent: qa-engineer
- Exclusive write scope: `backend/scripts/perf_check.py`
- Read-only dependencies: app code
- Exact paths to inspect: NFR-003
- Exact paths allowed to create/modify: `backend/scripts/perf_check.py`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Warm app via TestClient or HTTP; 50 requests per list/detail endpoint; report p50/p95; time `reset`.
- Why this approach: Evidence instead of assumption.
- Inputs and outputs: Out: timing table.
- Edge/error states: Budget miss → defect with profiling note.
- Security/privacy checks: Local only.
- Tests to add or update: T-PERF-001..003.
- Commands to verify: `cd backend && uv run python scripts/perf_check.py`
- Acceptance criteria: p95 < 300 ms; reset < 60 s, or defect logged.
- Evidence to record: Timing table in VERIFICATION_REPORT.
- Rollback/recovery: Delete script.
- Dependencies: TASK-P8-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-04: Rehearse the demo from reset twice and refine the demo script
- Objective: Run DEMO_SCRIPT steps 1–11 twice from reset; fix script wording to match reality.
- Requirement IDs: FR-001..FR-023, NFR-001
- Preconditions: TASK-P8-02
- Owner agent: product-architect
- Exclusive write scope: `docs/DEMO_SCRIPT.md`
- Read-only dependencies: Running app
- Exact paths to inspect: Running app at localhost:8000
- Exact paths allowed to create/modify: `docs/DEMO_SCRIPT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Follow each step; record observed values (copied from UI/report); note any divergence as defect.
- Why this approach: Demo reliability metric (PRD §13).
- Inputs and outputs: Out: rehearsal log.
- Edge/error states: Step fails → defect + fallback path in script.
- Security/privacy checks: Truthfulness reminders verified on screen.
- Tests to add or update: manual rehearsal (VERIFICATION_REPORT §6)..002.
- Commands to verify: `make reset && make run`
- Acceptance criteria: 2 of 2 rehearsals succeed.
- Evidence to record: Rehearsal log with timestamps.
- Rollback/recovery: Revert script edits.
- Dependencies: TASK-P8-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-05: Write the README and finalise run documentation
- Objective: Setup, commands, architecture summary, data provenance, limitations.
- Requirement IDs: NFR-010, NFR-012, FR-020
- Preconditions: TASK-P8-01
- Owner agent: integration-lead
- Exclusive write scope: `README.md`
- Read-only dependencies: All docs
- Exact paths to inspect: `Makefile`, `docs/*.md`
- Exact paths allowed to create/modify: `README.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Quick start (`make setup && make reset && make run`), command table, links to docs, synthetic-data disclosure, prohibited actions.
- Why this approach: Reproducible handoff.
- Inputs and outputs: Out: README.
- Edge/error states: —
- Security/privacy checks: No secrets.
- Tests to add or update: clean install (VERIFICATION_REPORT §2) uses README steps.
- Commands to verify: Follow README in a fresh clone (Phase 9).
- Acceptance criteria: README commands match Makefile.
- Evidence to record: Review note.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P8-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-90: Review requirement traceability for Phase 8
- Objective: Confirm every requirement touched in Phase 8 (Integration, E2E, performance, rehearsal) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 8 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P8-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 8 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-91: Review architecture and API contract for Phase 8
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P8-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P8-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-92: Review tests and coverage for Phase 8
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P8-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths to inspect: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P8-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make test`; `make e2e`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P8-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-93: Run lint, type, and build checks for Phase 8
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P8-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths to inspect: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Build failure → owning task.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make lint`; `make format-check`; `make typecheck`; `make build`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P8-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-94: Run security, privacy, and secret scan for Phase 8
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P8-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`; `docs/THREAT_MODEL.md`
- Exact paths to inspect: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P8-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-95: Review accessibility for Phase 8
- Objective: Verify keyboard access, visible focus, labels, contrast, and non-colour risk cues on changed UI.
- Requirement IDs: NFR-002
- Preconditions: TASK-P8-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/pages/**`, `frontend/src/components/**`
- Exact paths allowed to create/modify: `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run axe component tests and (Phase 8+) Playwright axe scan; manual keyboard pass: Tab order, Enter/Space activation, Escape closes dialogs, focus ring visible.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Commands to verify: `cd frontend && npm run test -- --run a11y`; `make e2e` (Phase 8+)
- Acceptance criteria: 0 serious/critical axe violations; manual keyboard smoke passes.
- Evidence to record: axe summary and manual checklist.
- Rollback/recovery: N/A.
- Dependencies: TASK-P8-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-96: Review data leakage and model validity for Phase 8
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P8-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P8-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-97: Debug and correct Phase 8 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P8-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make test`; `make e2e`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P8-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-98: Rerun the affected regression suite for Phase 8
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P8-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make reset && make test && make e2e`
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P8-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P8-99: Update documents, decision log, blocker log, and evidence for Phase 8
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P8-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: `backend/app/main.py`, `Makefile`, `frontend/e2e/**`, `frontend/playwright.config.ts`, `backend/scripts/perf_check.py`, `docs/DEMO_SCRIPT.md`, `README.md`
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 8 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P8-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 9: Final full regression and release candidate

Clean-install, full regression, verification report, final rehearsal.

### Write-scope conflict matrix (Phase 9)

| Task | Owner | Write scope |
|---|---|---|
| P9-01..03 | qa-engineer | none (execution; temp dirs) |
| P9-04 | integration-lead | `docs/VERIFICATION_REPORT.md` |
| P9-05 | product-architect | `docs/REQUIREMENTS_TRACEABILITY.md` |
| P9-06 | integration-lead | `docs/VERIFICATION_REPORT.md` (RC section; after P9-04) |

Tasks are sequential; P9-04 and P9-06 share a file and are strictly ordered.

### TASK-P9-01: Perform a clean install from lockfiles
- Objective: Prove reproducible install.
- Requirement IDs: NFR-010, NFR-009
- Preconditions: TASK-P8-99 passed
- Owner agent: qa-engineer
- Exclusive write scope: None (execution in a temporary clone outside the repo)
- Read-only dependencies: Repo
- Exact paths to inspect: `backend/uv.lock`, `frontend/package-lock.json`
- Exact paths allowed to create/modify: Temporary clone directory in scratchpad only
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `git clone` to scratch; `uv sync --locked`; `npm ci`.
- Why this approach: Master prompt §10.
- Inputs and outputs: Out: install log.
- Edge/error states: Lock drift → defect to integration-lead.
- Security/privacy checks: No `.env` needed.
- Tests to add or update: clean install (VERIFICATION_REPORT §2).
- Commands to verify: `cd <clone>/backend && uv sync --locked && cd ../frontend && npm ci`
- Acceptance criteria: Both succeed.
- Evidence to record: Command output.
- Rollback/recovery: Delete temp clone.
- Dependencies: TASK-P8-99
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-02: Verify migration from empty database and seed
- Objective: Empty DB → migrate → seed → validate.
- Requirement IDs: DR-002, DR-003, FR-019
- Preconditions: TASK-P9-01
- Owner agent: qa-engineer
- Exclusive write scope: None (temp DB)
- Read-only dependencies: Repo
- Exact paths to inspect: Migrations
- Exact paths allowed to create/modify: None (temp DB)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `DATABASE_URL=sqlite:///<tmp>/rc.db make migrate seed`; run seed quality tests against it.
- Why this approach: §10 migration requirement.
- Inputs and outputs: Out: counts.
- Edge/error states: —
- Security/privacy checks: Temp DB deleted after.
- Tests to add or update: T-API-022, T-UNIT-010, T-UNIT-011.
- Commands to verify: `make migrate && make seed && cd backend && uv run pytest tests/unit/test_seed_quality.py -q`
- Acceptance criteria: Pass.
- Evidence to record: Counts + output.
- Rollback/recovery: Delete temp DB.
- Dependencies: TASK-P9-01
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-03: Run the full regression gate
- Objective: Run every §10 command that exists.
- Requirement IDs: All
- Preconditions: TASK-P9-02
- Owner agent: qa-engineer
- Exclusive write scope: None (execution)
- Read-only dependencies: Repo
- Exact paths to inspect: Makefile
- Exact paths allowed to create/modify: None (execution)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: `make verify` (format-check, lint, typecheck, unit/API/contract/ML tests, frontend tests, build, e2e, scan) plus offline-fixture check with network-blocked provider and startup/health check.
- Why this approach: Release gate.
- Inputs and outputs: Out: full results.
- Edge/error states: Any failure → TASK-P9-97.
- Security/privacy checks: Scan included.
- Tests to add or update: All.
- Commands to verify: `make verify`; `EXTERNAL_SIGNALS_MODE=fixture make run` + `curl -sf localhost:8000/api/ready`
- Acceptance criteria: All exit 0.
- Evidence to record: Exact commands, versions, timestamps, results.
- Rollback/recovery: N/A.
- Dependencies: TASK-P9-02
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-04: Write docs/VERIFICATION_REPORT.md
- Objective: Record commands, versions, timestamps, results, limitations; copy metrics from artifacts.
- Requirement IDs: NFR-012, MLR-006
- Preconditions: TASK-P9-03
- Owner agent: integration-lead
- Exclusive write scope: `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: Command outputs, `backend/artifacts/evaluation_report.json`
- Exact paths to inspect: Artifacts and logs
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Tables per §10 item; model/baseline metrics copied programmatically (jq) not retyped; known limitations.
- Why this approach: Never claim 'all tests pass' without evidence.
- Inputs and outputs: Out: report.
- Edge/error states: Skipped check → listed with reason.
- Security/privacy checks: No secrets.
- Tests to add or update: None.
- Commands to verify: `jq . backend/artifacts/evaluation_report.json`
- Acceptance criteria: Every §10 item has a row with result.
- Evidence to record: The report itself.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P9-03
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-05: Finalise traceability to Verified
- Objective: Set each requirement status with evidence links.
- Requirement IDs: All
- Preconditions: TASK-P9-04
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: `docs/VERIFICATION_REPORT.md`
- Exact paths to inspect: Traceability + report
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Update statuses; compute completion percentage.
- Why this approach: PRD §13 metric.
- Inputs and outputs: Out: final matrix.
- Edge/error states: Unverified Must → RC blocked.
- Security/privacy checks: —
- Tests to add or update: None.
- Commands to verify: `grep -c 'Verified' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: 100% of Must Verified or explicitly Blocked with reason.
- Evidence to record: Coverage table.
- Rollback/recovery: Revert file.
- Dependencies: TASK-P9-04
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-06: Rehearse the release-candidate demo and produce the completion report
- Objective: Final rehearsal from reset; completion report per master prompt §13; git status summary.
- Requirement IDs: FR-001..FR-023
- Preconditions: TASK-P9-05
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (RC section)
- Read-only dependencies: Repo
- Exact paths to inspect: Running app
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (RC section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Reset → full DEMO_SCRIPT; record; summarise implemented features, deferred items, results (copied from artifacts), verification outcomes, limitations, run instructions, risks, traceability %, `git status`/`git diff --stat`.
- Why this approach: §13 completion report.
- Inputs and outputs: Out: completion report.
- Edge/error states: Rehearsal failure → back to TASK-P9-97.
- Security/privacy checks: —
- Tests to add or update: manual rehearsal (VERIFICATION_REPORT §6).
- Commands to verify: `make reset && make run`; `git status --short`
- Acceptance criteria: Rehearsal succeeds; report complete.
- Evidence to record: Report.
- Rollback/recovery: N/A.
- Dependencies: TASK-P9-05
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-90: Review requirement traceability for Phase 9
- Objective: Confirm every requirement touched in Phase 9 (Release candidate) maps to design, implementation, tests, and demo step.
- Requirement IDs: All IDs listed in this phase's tasks
- Preconditions: All non-gate Phase 9 tasks Done or Blocked
- Owner agent: product-architect
- Exclusive write scope: `docs/REQUIREMENTS_TRACEABILITY.md`
- Read-only dependencies: entire repository; `docs/PRD.md`; `Plan.md`
- Exact paths to inspect: `docs/REQUIREMENTS_TRACEABILITY.md`, `docs/PRD.md`, phase task list in `Plan.md`
- Exact paths allowed to create/modify: `docs/REQUIREMENTS_TRACEABILITY.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Walk each requirement ID referenced in the phase; update status (Planned→In Progress/Verified/Blocked) and evidence columns using only command output recorded in task evidence.
- Why this approach: Prevents orphan code and untested requirements (master prompt §4.4).
- Inputs and outputs: In: task evidence. Out: updated traceability rows.
- Edge/error states: Requirement with no test → status stays In Progress and a defect is opened in TASK-P9-97.
- Security/privacy checks: No secrets or raw data pasted into evidence cells.
- Tests to add or update: None (review task).
- Commands to verify: `grep -cE '^\| (FR|NFR|DR|MLR)-' docs/REQUIREMENTS_TRACEABILITY.md`
- Acceptance criteria: Every requirement touched in the phase has non-empty implementation and test paths; no row claims Verified without evidence.
- Evidence to record: Count of rows by status before/after, appended to `docs/VERIFICATION_REPORT.md` phase log (from Phase 2 on).
- Rollback/recovery: Revert the traceability edits with `git checkout -- docs/REQUIREMENTS_TRACEABILITY.md`.
- Dependencies: All Phase 9 build tasks
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-91: Review architecture and API contract for Phase 9
- Objective: Check changed code/docs against SDD, TSD, ADRs, and `docs/openapi.json`; detect contract drift.
- Requirement IDs: NFR-005, FR-023
- Preconditions: TASK-P9-90 Done
- Owner agent: integration-lead
- Exclusive write scope: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Read-only dependencies: entire repository; `docs/SDD.md`; `docs/TSD.md`; `docs/openapi.json`
- Exact paths to inspect: entire repository, `docs/SDD.md`, `docs/TSD.md`, `docs/DECISIONS.md`
- Exact paths allowed to create/modify: `docs/DECISIONS.md` (new ADR rows only), `docs/INTERFACE_CHANGE_REQUESTS.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Diff implementation against documented module boundaries, endpoint list (DECISIONS §2.3) and schemas; any deviation becomes an ADR or an Interface Change Request; confirm no prohibited endpoint exists.
- Why this approach: Single source of truth for contracts (ADR-011, ADR-014).
- Inputs and outputs: In: phase diff. Out: ADR/ICR entries or 'no drift' note.
- Edge/error states: Drift found → open ICR, route to owner, do not silently patch another scope.
- Security/privacy checks: Confirm no new endpoint lacks role checks or input validation.
- Tests to add or update: `backend/tests/contract/test_openapi.py` (from Phase 3).
- Commands to verify: `make openapi && git diff --exit-code docs/openapi.json` (Phase 3+); `cd backend && uv run pytest tests/contract -q` (Phase 3+)
- Acceptance criteria: Zero undocumented contract changes; zero prohibited operations.
- Evidence to record: Contract-test output and `git diff --stat` summary.
- Rollback/recovery: Revert offending change via owning task.
- Dependencies: TASK-P9-90
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-92: Review tests and coverage for Phase 9
- Objective: Ensure each changed module has tests that assert behaviour (not just execution) and coverage targets hold.
- Requirement IDs: NFR-005
- Preconditions: TASK-P9-91 Done
- Owner agent: qa-engineer
- Exclusive write scope: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: entire repository
- Exact paths to inspect: entire repository; test directories
- Exact paths allowed to create/modify: `backend/tests/**`, `frontend/src/**/*.test.tsx`, `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Map each new function/route/component to at least one test; add missing tests for error/empty/loading paths; never weaken or delete assertions.
- Why this approach: Master prompt §9: tests in the same task, no hidden failures.
- Inputs and outputs: In: coverage report. Out: added tests, coverage numbers.
- Edge/error states: Untestable code → defect logged in TASK-P9-97.
- Security/privacy checks: Fixtures contain only synthetic data.
- Tests to add or update: As identified by the review.
- Commands to verify: `make verify`
- Acceptance criteria: Backend line coverage ≥ 80% on `backend/app` (from Phase 3); all phase tests pass.
- Evidence to record: Coverage percentage and test counts.
- Rollback/recovery: Remove only newly added failing test drafts; never existing assertions.
- Dependencies: TASK-P9-91
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-93: Run lint, type, and build checks for Phase 9
- Objective: Run formatter check, linters, static type checks, and production build for the phase scope.
- Requirement IDs: NFR-005
- Preconditions: TASK-P9-92 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (read-only check); fixes routed to owning agent
- Read-only dependencies: entire repository
- Exact paths to inspect: entire repository
- Exact paths allowed to create/modify: None (read-only check); fixes routed to owning agent
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the commands below; route failures to the owning task's agent; re-run after fixes.
- Why this approach: Keeps the codebase consistently typed and buildable at every phase boundary.
- Inputs and outputs: In: source. Out: command exit codes.
- Edge/error states: Any failure blocks the release candidate.
- Security/privacy checks: Lint rules include ruff `S` (bandit) security checks on backend.
- Tests to add or update: None.
- Commands to verify: `make format-check && make lint && make typecheck && make build`
- Acceptance criteria: All listed commands exit 0.
- Evidence to record: Exact commands, exit codes, tool versions.
- Rollback/recovery: N/A (no writes).
- Dependencies: TASK-P9-92
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-94: Run security, privacy, and secret scan for Phase 9
- Objective: Scan the phase diff for secrets, personal data, unsafe patterns, and vulnerable dependencies.
- Requirement IDs: NFR-007, NFR-008, DR-007
- Preconditions: TASK-P9-93 Done
- Owner agent: security-reviewer
- Exclusive write scope: `docs/SECURITY_FINDINGS.md` (findings only)
- Read-only dependencies: entire repository; `docs/THREAT_MODEL.md`
- Exact paths to inspect: entire repository; `.gitignore`; `.env.example`
- Exact paths allowed to create/modify: `docs/SECURITY_FINDINGS.md` (findings only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run the secret scan script and dependency audits; review diff for PII, debug output, permissive CORS, unvalidated input; record findings with severity.
- Why this approach: Master prompt §1.3 and §10; read-only reviewer avoids conflicting fixes.
- Inputs and outputs: In: diff. Out: findings list.
- Edge/error states: Scanner unavailable offline → record in `docs/BLOCKERS.md` with manual grep evidence.
- Security/privacy checks: Never print matched secret values in findings (redact).
- Tests to add or update: None.
- Commands to verify: `make scan` (from Phase 2: secret scan; Phase 7+: also `uvx pip-audit` and `npm audit --omit=dev`); `git status --short` shows no `.env` or `*.db`
- Acceptance criteria: Zero Critical/High findings open in phase scope.
- Evidence to record: Scan output summary and finding IDs.
- Rollback/recovery: N/A (read-only).
- Dependencies: TASK-P9-93
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-95: Review accessibility for Phase 9
- Objective: Verify keyboard access, visible focus, labels, contrast, and non-colour risk cues on changed UI.
- Requirement IDs: NFR-002
- Preconditions: TASK-P9-94 Done
- Owner agent: qa-engineer
- Exclusive write scope: `frontend/src/test/**`, `frontend/e2e/**`
- Read-only dependencies: `frontend/src/**`
- Exact paths to inspect: `frontend/src/pages/**`, `frontend/src/components/**`
- Exact paths allowed to create/modify: `frontend/src/test/**`, `frontend/e2e/**`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run axe component tests and (Phase 8+) Playwright axe scan; manual keyboard pass: Tab order, Enter/Space activation, Escape closes dialogs, focus ring visible.
- Why this approach: NFR-002 requires 0 serious/critical violations.
- Inputs and outputs: In: rendered pages. Out: violation list.
- Edge/error states: Third-party widget violation → wrap or replace; never disable the rule globally.
- Security/privacy checks: None.
- Tests to add or update: `frontend/e2e/pages.spec.ts (axe per page) + frontend/src/test/*.test.tsx (axe per component)`
- Commands to verify: `cd frontend && npm run test -- --run a11y`; `make e2e` (Phase 8+)
- Acceptance criteria: 0 serious/critical axe violations; manual keyboard smoke passes.
- Evidence to record: axe summary and manual checklist.
- Rollback/recovery: N/A.
- Dependencies: TASK-P9-94
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-96: Review data leakage and model validity for Phase 9
- Objective: Re-check point-in-time features, split ordering, baseline comparison, and honest reporting for changed ML/data code.
- Requirement IDs: MLR-002, MLR-003, MLR-004, MLR-011, NFR-012
- Preconditions: TASK-P9-95 Done
- Owner agent: ml-data-engineer
- Exclusive write scope: `docs/VERIFICATION_REPORT.md` (ML review section)
- Read-only dependencies: `backend/app/ml/**`, `backend/app/seed/**`, `backend/app/services/**`
- Exact paths to inspect: `backend/app/ml/features.py`, `backend/app/ml/train.py`, `backend/artifacts/evaluation_report.json`
- Exact paths allowed to create/modify: `docs/VERIFICATION_REPORT.md` (ML review section)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run leakage tests; verify no feature uses `actual_date`/`status`; confirm split boundary dates strictly increase; confirm test slice used once; compare two training runs for determinism.
- Why this approach: MLR-002/003/011; master prompt §7.
- Inputs and outputs: In: artifacts. Out: review notes.
- Edge/error states: Leakage found → Critical defect; phase cannot pass.
- Security/privacy checks: No real data in artifacts.
- Tests to add or update: `backend/tests/ml/test_ml_validity.py`, `backend/tests/ml/test_ml_validity.py`
- Commands to verify: `cd backend && uv run pytest tests/ml -q`; `make train && cp backend/artifacts/evaluation_report.json backend/artifacts/evaluation_report.prev.json && make train && diff <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.prev.json) <(jq 'del(.trained_at)' backend/artifacts/evaluation_report.json)` (artifacts dir is git-ignored)
- Acceptance criteria: No leakage; deterministic metrics; no unverified claims.
- Evidence to record: Test output and diff result.
- Rollback/recovery: N/A.
- Dependencies: TASK-P9-95
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-97: Debug and correct Phase 9 defects
- Objective: Fix all Critical/High defects found by gate tasks 90–96 using bounded repair loops (max 3 cycles per defect).
- Requirement IDs: As per defect
- Preconditions: TASK-P9-96 Done
- Owner agent: Owning agent of the defective scope (coordinator assigns)
- Exclusive write scope: Only the owning task's exclusive write scope
- Read-only dependencies: entire repository
- Exact paths to inspect: Defect evidence from gate tasks
- Exact paths allowed to create/modify: Only the owning task's exclusive write scope
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Capture command, exit status, error; diagnose root cause; smallest fix; rerun smallest failing test then suite; after 3 failed cycles record in `docs/BLOCKERS.md` and mark Blocked.
- Why this approach: Master prompt §1.9 and §9.
- Inputs and outputs: In: defect list. Out: fixes or blocker entries.
- Edge/error states: Fix requires cross-scope change → Interface Change Request.
- Security/privacy checks: Do not disable tests, add blanket ignores, or weaken assertions.
- Tests to add or update: Regression test for every fixed defect.
- Commands to verify: `make verify`
- Acceptance criteria: No Critical/High defect open in phase scope.
- Evidence to record: Defect ID → fix commit/diff → passing test output.
- Rollback/recovery: `git restore` the specific files of a failed fix attempt.
- Dependencies: TASK-P9-90..96
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-98: Rerun the affected regression suite for Phase 9
- Objective: Rerun the full affected suite after fixes to prove nothing regressed.
- Requirement IDs: NFR-005, NFR-009
- Preconditions: TASK-P9-97 Done
- Owner agent: qa-engineer
- Exclusive write scope: None (execution only)
- Read-only dependencies: entire repository
- Exact paths to inspect: Test output
- Exact paths allowed to create/modify: None (execution only)
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Run commands below from a clean shell; record results.
- Why this approach: Fixes can regress other areas.
- Inputs and outputs: In: repo. Out: pass/fail evidence.
- Edge/error states: Flaky test → investigate (do not retry-until-green); record if unresolved.
- Security/privacy checks: None.
- Tests to add or update: None new.
- Commands to verify: `make verify` from a clean clone
- Acceptance criteria: All commands exit 0.
- Evidence to record: Commands, exit codes, counts, timestamp.
- Rollback/recovery: N/A.
- Dependencies: TASK-P9-97
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

### TASK-P9-99: Update documents, decision log, blocker log, and evidence for Phase 9
- Objective: Close the phase: statuses in `Plan.md`, ADRs, blockers, and verification evidence are current.
- Requirement IDs: NFR-012
- Preconditions: TASK-P9-98 Done
- Owner agent: integration-lead (coordinator)
- Exclusive write scope: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Read-only dependencies: entire repository
- Exact paths to inspect: `Plan.md`, all `docs/*.md`
- Exact paths allowed to create/modify: `Plan.md`, `docs/DECISIONS.md`, `docs/BLOCKERS.md`, `docs/VERIFICATION_REPORT.md`
- Forbidden paths: `.env` (never create/commit), `.git/` internals, anything outside `Web-App/`, `~/Desktop/Captone/Week1-3/` (read-only inputs), the home-directory Git repo; every path not listed above
- Implementation details: Set task statuses; append phase log entry (date, commands, results); update blockers; commit phase if the user approves commits.
- Why this approach: Evidence-based completion (master prompt §9.12).
- Inputs and outputs: In: gate evidence. Out: updated docs.
- Edge/error states: Open Critical/High defect → phase stays open.
- Security/privacy checks: No secrets in docs.
- Tests to add or update: None.
- Commands to verify: `git status --short`; `git diff --stat`
- Acceptance criteria: Phase 9 marked passed only with evidence; Critical/High = 0.
- Evidence to record: Phase log entry.
- Rollback/recovery: Revert doc edits via git.
- Dependencies: TASK-P9-98
- Status: Done — 2026-10-29; evidence in docs/VERIFICATION_REPORT.md

## Phase 10: Hardening pass (added 2026-10-29, after the release candidate)

Requested by the owner after the first commit: end-to-end tests of every page and function, independent code reviews of the backend, the frontend and their integration, dead-code removal, a regression loop, database verification on a second engine, loadable datasets, and a full restart + rehearsal. Tasks use the same template fields in compact form.

### TASK-P10-01: Run three independent read-only code reviews
- Objective: Backend, frontend and integration reviews with ranked findings. · Requirement IDs: NFR-005, NFR-008, FR-015 · Owner agent: security-reviewer / frontend-engineer / integration-lead · Exclusive write scope: none (read-only) · Tests to add or update: — · Commands to verify: reviews return findings with file:line and confirmation · Acceptance criteria: findings ranked and recorded · Evidence to record: `docs/BLOCKERS.md` D-08…D-20, `docs/SECURITY_FINDINGS.md` · Status: Done — 2026-10-29
### TASK-P10-02: Fix backend findings and remove dead code
- Objective: Fix H1/H2/M1…M9/L1…L5 (workflow bypass, DB-level optimistic locking, reopen 409, logging/request ids, contract 401/422, routing envelope, artifact hash + threshold check, label-knowable date, sync upload, malformed CSV, readiness, atomic artifacts, forecast backtest, best network path) and delete unused code. · Requirement IDs: FR-015, FR-016, NFR-004, NFR-006, NFR-008, MLR-002/003 · Owner agent: backend-engineer · Exclusive write scope: `backend/app/**`, `backend/tests/**` · Tests to add or update: `backend/tests/api/test_review_fixes.py` (13 tests) · Commands to verify: `make test-backend` · Acceptance criteria: 159 backend tests pass; mypy/ruff clean · Status: Done — 2026-10-29
### TASK-P10-03: Fix frontend findings, remove dead exports, extend unit tests
- Objective: Fix H1 (focus loss), H2 (false Saved), H3 (axis label), M1…M8, L1…L13; knip clean; adopt `meta.dataset` and typed `ModelReport`. · Requirement IDs: NFR-001, NFR-002, NFR-012, FR-020 · Owner agent: frontend-engineer · Exclusive write scope: `frontend/**` · Tests to add or update: `frontend/src/test/*.test.tsx` · Commands to verify: `npm run lint && npm run typecheck && npm test && npx knip` · Status: Done — 2026-10-29 (see VERIFICATION_REPORT §12)
### TASK-P10-04: End-to-end tests for every route and function
- Objective: Playwright coverage of all 12 routes, every main interaction, keyboard paths, 375 px on all routes, axe with details opened, error-envelope pages, reload resilience. · Requirement IDs: FR-001…FR-024, NFR-002 · Owner agent: frontend-engineer (qa) · Exclusive write scope: `frontend/e2e/**` · Commands to verify: `make e2e` · Status: Done — 2026-10-29 (see VERIFICATION_REPORT §12)
### TASK-P10-05: Verify storage on PostgreSQL and make the code dialect-portable
- Objective: Install PostgreSQL 17 (Homebrew), add the `postgres` dependency group and `make test-postgres`; run the full backend suite on PostgreSQL via template databases; remove SQLite-only SQL. · Requirement IDs: DR-002, DR-006, NFR-010 · Owner agent: backend-engineer · Exclusive write scope: `backend/app/db.py`, `backend/app/models.py`, `backend/app/services/signals/service.py`, `backend/app/seed/loader.py`, `backend/migrations/**`, `backend/tests/conftest.py`, `Makefile` · Commands to verify: `make test-postgres` · Acceptance criteria: identical suite passes on both engines · Evidence: ADR-015; VERIFICATION_REPORT §11 · Status: Done — 2026-10-29
### TASK-P10-06: Dataset packs, provenance, synthetic packs and a public-data converter
- Objective: `dataset_info` table (migration 0002), `services/dataset.py` validator/loader, `scripts/load_dataset.py`, `scripts/export_dataset.py`, `scripts/convert_dataco.py` (DataCo, CC BY 4.0), three synthetic packs in `datasets/`, research notes in `datasets/README.md`. · Requirement IDs: DR-001, DR-003, DR-007, FR-020 · Owner agent: ml-data-engineer · Exclusive write scope: `backend/app/services/dataset.py`, `backend/scripts/*dataset*.py`, `backend/scripts/convert_dataco.py`, `datasets/**` · Tests to add or update: `backend/tests/unit/test_dataset_pack.py` (13 tests) · Commands to verify: `uv run python -m scripts.load_dataset ../datasets/synthetic-seed7` · Status: Done — 2026-10-29
### TASK-P10-07: Regression loop, restart all services, rehearse end to end, commit
- Objective: Repeat `make verify` until clean; stop every server; `make reset && make run`; walk every page in the browser; record evidence; commit. · Owner agent: integration-lead · Commands to verify: `make verify`, `make test-postgres`, browser walkthrough · Evidence: VERIFICATION_REPORT §12 · Status: Done — 2026-10-29
