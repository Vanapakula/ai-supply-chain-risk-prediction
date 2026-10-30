# AI Supply Chain Risk Prediction — Capstone Demo

**Predictive analytics for early detection of supplier and logistics disruption.**
CS 687 Capstone, City University of Seattle — Shravani Vanapakula (advisor: Sivakumar Visweswaran).

> **Synthetic demo data · Educational decision support · No autonomous actions.**
> Every supplier, shipment, sensor reading and external event in this app is generated. Model metrics
> describe the demo generator, not real supply chains. The system recommends *flag*, *escalate* or
> *mitigate*; a person always decides. It never places orders, switches suppliers, pays, or changes contracts.

## What it does
- Ranks **suppliers** and **open shipments** by a composite risk index (0–100) built from:
  - a calibrated ML probability of a > 2-day delay;
  - cold-chain and lead-time **anomalies**;
  - **external events** (offline fixture by default);
  - a **supplier-network** propagation score (a heuristic, not a GNN).
- Explains each score: top factors (occlusion attribution), evidence, model version, horizon and limitations.
- Routes elevated risk to an **alert review workflow**: action, owner, status and notes, with optimistic locking and a full **audit trail**.
- Shows an **evaluation page** comparing the champion model with two baselines on a time-ordered held-out slice.
- Imports shipments from **CSV**, with row-level validation and a downloadable, injection-safe error report.
- Keeps working **offline**. A simulated external outage switches to fixtures with a visible banner.

## Quick start (macOS; Python 3.14 via uv, Node 26)
```bash
make setup     # uv sync --locked + npm ci
make reset     # migrate, seed synthetic data, train, score, create alerts (~2 s)
make run       # build the frontend and serve everything at http://localhost:8000
```
Developer mode, with hot reload on :5173 and the API on :8000:
```bash
make dev
```

## Verify
```bash
make verify    # format, lint, types, backend+frontend tests, build, E2E, scans
```
Individual gates: `make test-backend`, `make test-frontend`, `make e2e`, `make lint`, `make typecheck`, `make scan`.
`make test-postgres` runs the same backend suite against a local PostgreSQL 17 (optional; SQLite is the default engine — ADR-015).
Recorded results are in [`docs/VERIFICATION_REPORT.md`](docs/VERIFICATION_REPORT.md).

## Layout
| Path | Contents |
|---|---|
| `backend/app` | FastAPI app: `api/` routers, `services/` (scoring, anomaly, forecast, network, alerts, CSV, signals), `ml/` (features, training, explain), `seed/` |
| `backend/migrations` | Alembic migrations (schema source: `app/models.py`) |
| `backend/data/fixtures` | Synthetic external-event fixture |
| `backend/data/samples` | CSV template, valid and malformed synthetic samples |
| `backend/tests` | unit, ML-validity, API and contract tests |
| `frontend/src` | React + TypeScript SPA; API types generated from `docs/openapi.json` |
| `frontend/e2e` | Playwright critical-path and accessibility tests |
| `docs/` | PRD, SDD, TSD, decisions, traceability, test strategy, threat model, demo script, security findings, verification report |
| `datasets/` | Loadable dataset packs: three synthetic worlds and the public DataCo dataset (CC BY 4.0, converted); see `datasets/README.md` |

## Demo personas (not real authentication)
Choose a persona in the header. It is sent as `X-Demo-User` and recorded in the audit log.
`planner`, `analyst` and `risk_manager` review alerts. `demo_admin` resets data, imports CSV and simulates outages. With no persona selected, the app is read-only.

## Other datasets
The app can load a *dataset pack* in place of the synthetic seed (`docs/TSD.md` §17):
```bash
cd backend && uv run python -m scripts.load_dataset ../datasets/dataco   # real public data, CC BY 4.0
```
The banner, About page and as-of date then follow the loaded dataset; `make reset` returns to the synthetic seed.

## Configuration
Copy `.env.example` to `backend/.env` to override defaults (weights, band cut-offs, as-of date, signal mode). No secrets are needed. Live weather (Open-Meteo) is optional (`EXTERNAL_SIGNALS_MODE=live`) and falls back to fixtures on any failure.

## Limitations
These are the honest caveats about the data, the models and the setup:
- Synthetic data only. No claims are made about real-world accuracy, warning lead time or savings.
- Classical ML: logistic regression and Random Forest against a dummy baseline and a supplier-history baseline. The LSTM, Transformer, NLP and GNN components in the capstone proposal are future work.
- The composite index is a configurable heuristic, not a probability. Factor attributions are approximate.
- Single-user local demo: SQLite, persona header, no production deployment.

See `docs/PRD.md` §12 for the prohibited actions and `docs/DECISIONS.md` for every design decision.
