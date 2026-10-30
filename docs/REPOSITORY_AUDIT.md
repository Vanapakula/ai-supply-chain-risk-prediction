# Repository Audit

| Field | Value |
|---|---|
| Document | Repository Audit (Phase 0 output) |
| Version | 1.0 |
| Status | Final for Phase 0 |
| Owner | Shravani Vanapakula (project owner); prepared by Claude Code (repo-auditor role) |
| Audit date | 2026-10-22 |

Every statement below cites the command or path that produced it. Nothing is inferred beyond what those commands showed.

## 1. Location and Version Control

| Finding | Evidence |
|---|---|
| The master prompt names `~/Web-App` as the working directory, but that path does not exist. | `ls -la ~/Web-App` → `No such file or directory` |
| An empty folder `~/Desktop/Captone/Web-App` exists next to the Week1–Week3 report folders. It is treated as the intended repository. | `ls -laR ~/Desktop/Captone` → `Web-App` contains only `.` and `..` |
| Before this audit, the only Git repository was rooted at the user's home directory (`/Users/shravanivanapakula`) with **no commits** and the whole home folder untracked. | `git rev-parse --show-toplevel` → `/Users/shravanivanapakula`; `git log` → `your current branch 'main' does not have any commits yet` |
| To avoid committing into the home-directory repository, a new repository was initialised inside `Web-App` (non-destructive; the home repo is untouched). See ADR-001 in `docs/DECISIONS.md`. | `git init -b main` in `Web-App` → `Initialized empty Git repository in .../Web-App/.git/` |

## 2. Verified Current Stack

The repository contained **no files**. There is no existing stack, manifest, test, schema, CI config, or entry point.

| Item searched for | Result | Evidence |
|---|---|---|
| `package.json`, `pyproject.toml`, `requirements*.txt` | None | Empty directory listing |
| `compose.y*ml`, `Dockerfile*` | None | Empty directory listing |
| `.env.example`, `README*`, `CLAUDE.md` | None | Empty directory listing |
| Tests, migrations, CI | None | Empty directory listing |

### Toolchain available on the machine (verified, not guessed)

| Tool | Version | Evidence |
|---|---|---|
| Python | 3.14.7 (`/Library/Frameworks/Python.framework/Versions/3.14`) | `python3 --version` |
| uv | 0.12.5 | `uv --version` |
| Node.js | v26.8.1 | `node --version` |
| npm | 11.19.0 | `npm --version` |
| git | `/usr/bin/git` | `which git` |
| pnpm | not installed | `which pnpm` → not found |
| Docker | not installed | `which docker` → not found |

### Package registry reachability (verified)

PyPI and the npm registry were reachable on 2026-10-22. A scratch environment (outside the repo) installed and imported these on Python 3.14.7: scikit-learn 1.9.1, pandas 3.0.6, numpy 2.5.4, FastAPI 0.159.1, SQLAlchemy 2.1.6, plus alembic, pydantic-settings, uvicorn, httpx, pytest, ruff, mypy. npm reported vite 8.3.5, react 19.3.1, react-router-dom 7.18.4, vitest 5.0.5, @playwright/test 1.64.1, axe-core 4.14.0.

## 3. Directory Map (before work started)

```
~/Desktop/Captone/
├── Web-App/            (empty — target repository)
├── Week1/  Proposal.docx, Week1_Presentation.pptx
├── Week2/  Annotated_Bibliography_IEEE_Revision_02.docx, Week2 presentation .pptx
└── Week3/  CP03_Related_Work_Shravani.docx, Week3 presentation .pptx
```

The reports live **outside** the repository and are read-only inputs. They are not copied into the repo.

## 4. Source Requirements Extracted from the Capstone Reports

Text extracted with `textutil -convert txt` from the three `.docx` files.

| Source statement (paraphrased) | Source | Consequence for the demo |
|---|---|---|
| Problem: reactive, manual, fragmented risk visibility; goal is to flag elevated risk before disruption. | Week1 Proposal §1 | Dashboard + ranked risk + early flags. |
| Combine forecasting, anomaly detection, text/external event signals, and supplier-network models. | Week3 Related Work, Problem Statement | Forecast, anomaly, external-signal, and network modules. |
| Rank risk by supplier or shipment; attach flag / escalate / mitigate grounded in NIST SP 800-161r1; final decision stays with people; no orders, no supplier switching. | Week3 Problem Statement; Week2 Ref [3] | Human review workflow; prohibited autonomous actions. |
| Tree ensembles are strong classical baselines; handle imbalanced data; compare against baselines. | Week3 Lit. Review (refs [6], [9], [10]) | Logistic regression + Random Forest vs. simple baselines; class weighting. |
| Kumar & Sharma's ~99% accuracy is a single-dataset outlier. | Week3 Lit. Review | No accuracy claims; report PR-AUC/F1, not accuracy alone. |
| "This paper reports no results; the evaluation is planned." No cost or time savings claimed. | Week3 Abstract and §1 | Demo must not claim savings, lead-time gains, or real-world accuracy. |
| Planned (future) components include LSTM/Transformer forecasters, NLP/sentiment, GNN. | Week3 Feature List | Out of scope for this demo unless verified; replaced by documented simpler methods (see ADRs). |
| Not in scope: automatic ordering, supplier switching, replacing planners, production deployment, savings claims. | Week3 Feature List | Recorded as Won't-have in PRD. |

## 5. Feature Status

| Feature | Status | Evidence |
|---|---|---|
| All product features (dashboard, suppliers, shipments, scoring, ML, forecast, anomaly, external signals, network, explainability, review workflow, audit, CSV import) | **Missing** | Repository empty |
| Data assets | **None.** No real supplier data exists or is provided. All demo data will be generated synthetic data. | Repository empty; reports state no prototype or data exists (Week3 Feature List "Current") |
| Licenses | No license file present; no third-party datasets in use. | Repository empty |
| Broken features | None (nothing exists) | — |

## 6. Risks, Contradictions, Assumptions

| ID | Type | Description | Resolution |
|---|---|---|---|
| A-01 | Contradiction | Prompt says `~/Web-App`; actual folder is `~/Desktop/Captone/Web-App`. | Use the existing empty folder. ADR-001. |
| A-02 | Risk | Home-directory Git repo would capture personal files if committed. | Nested repo in `Web-App`; never run git commands against the home repo. ADR-001. |
| A-03 | Contradiction | Reports plan LSTM, Transformer, NLP, and GNN; the prompt says not to build these merely for buzzwords. | Use exponential smoothing for trend forecasts, rule/keyword severity for event text, and a documented graph propagation heuristic. Label each honestly. ADR-005, ADR-006, ADR-007. |
| A-04 | Risk | No real data → any metric reflects the synthetic generator, not the real world. | Label every metric "measured on synthetic data"; PRD success metrics are demo-functional, not business claims. |
| A-05 | Risk | Docker absent. | Local-first stack (Python venv via uv + npm). No Docker required. ADR-002. |
| A-06 | Risk | Python 3.14 is recent; some packages may lack wheels. | Verified the required set installs on 3.14.7 (§2). Versions locked by `uv.lock`. |
| A-07 | Assumption | A single local user runs the demo; no real authentication needed. | Demo persona header with role checks, clearly labelled as non-production. ADR-008. |
| A-08 | Risk | Playwright browser download may fail offline. | Recorded as a possible blocker; fallback is a scripted rehearsal through the in-app browser. |

## 7. Recommended Demo Architecture

A local, offline-capable, two-tier application:

- **Backend:** Python 3.14 + FastAPI + SQLAlchemy 2 + Alembic + SQLite, with scikit-learn for ML. It serves the REST API and, in demo mode, the built frontend.
- **Frontend:** React 19 + TypeScript + Vite single-page app, with API types generated from the backend OpenAPI contract.
- **ML:** time-split, point-in-time features; a heuristic baseline and a dummy baseline, compared with logistic regression and Random Forest; metadata and an evaluation report saved as JSON artifacts.
- **External signals:** an adapter interface whose default provider reads a fixture file; an optional live weather adapter sits behind a feature flag and falls back to fixtures.

Full rationale: `docs/DECISIONS.md` and `docs/SDD.md`.
