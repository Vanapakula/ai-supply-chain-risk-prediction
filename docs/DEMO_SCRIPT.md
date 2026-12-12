# Demo Script — AI Supply Chain Risk Prediction (Capstone)

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Draft — to be rehearsed and confirmed in Phase 8 (T-E2E-001…003) |
| Owner | Shravani Vanapakula |
| Last updated | 2026-10-22 |
| Duration | ~10–12 minutes |
| Related | `docs/PRD.md` §5 journeys, master prompt §11, `docs/TEST_STRATEGY.md` §6 |

> **Numbers rule:** every number in this demo (risk index, probability, PR-AUC, counts) must be **read from the screen; do not quote fixed values**. All numbers come from synthetic data and say nothing about real supply chains.

## Pre-Demo Checklist (do 15 minutes before)
- [ ] `cd ~/Desktop/Captone/Web-App && git status` — clean or known state.
- [ ] `make setup` has been run on this machine (dependencies installed from lockfiles).
- [ ] `make reset` completed without errors (reseed + retrain + rescore). Note the run time.
- [ ] `make run` is serving on http://localhost:8000; `curl -s http://localhost:8000/api/health` → `{"status":"ok"}` and `/api/ready` → 200.
- [ ] Browser zoom at 100–125%; one tab open at http://localhost:8000; window wide enough (≥ 1280 px).
- [ ] Wi-Fi may be off: the demo runs in fixture mode (`EXTERNAL_SIGNALS_MODE=fixture`).
- [ ] Have `backend/data/samples/shipments_malformed_sample.csv` and `shipments_valid_sample.csv` easy to find in the file picker.
- [ ] Persona switcher set to **planner** to start.
- [ ] Fallback: a recent `make e2e` pass, and a screen recording of a rehearsal in case the laptop fails.

## Commands
```bash
cd ~/Desktop/Captone/Web-App
make setup          # first time only: installs backend (uv) and frontend (npm) from lockfiles, builds frontend
make reset          # deterministic synthetic seed + model training + scoring + alert generation
make run            # serves API + built UI on http://localhost:8000
```
Open **http://localhost:8000**.

---

## Step 1 — Reset and seed (≈ 1 min) · Persona: demo_admin
- **Do:** Show the terminal output of `make reset` (or click **Data → Reset demo** as `demo_admin`). Show `/api/health` returning ok.
- **Say:** "I'm starting from a clean, reproducible state. Everything you'll see is **synthetic data** produced by a seeded generator. The as-of date is fixed at 30 September 2026, so the demo gives the same results every time."
- **Expect:** Reset finishes; the dashboard loads; the banner reads "Synthetic demo data · Educational decision support · No autonomous actions".
- **Fallback:** If the UI reset fails, run `make reset` in the terminal and refresh. If that fails, use the backup recording and say so.

## Step 2 — Dashboard: current exposure (≈ 1 min) · Persona: planner
- **Do:** Point to the band distribution, open alert count, the share of open shipments at high/critical, the top at-risk suppliers, recent alerts, and the 12-week trend of the observed delay rate and shipment volume. Point out the "View as table" option.
- **Say:** "This is the planner's morning view. The index ranks where to look first. It's an index from 0 to 100, **not a probability**, and these figures describe synthetic data — I'm not claiming results for any real company."
- **Expect:** Charts and tables render; risk bands show text labels as well as colour.
- **Fallback:** If a section shows an error, click **Retry**. The other sections still work.

## Step 3 — Drill into a high-risk supplier (≈ 1 min) · Persona: planner
- **Do:** Click **Northwind Components (synthetic)** (SUP-007) from the top at-risk list, or go to **Suppliers**, sort by risk, and open it.
- **Say:** "Let's look at the highest-ranked supplier. Note the 'synthetic' tag on the record."
- **Expect:** The supplier detail page shows band **critical** (read the index from the screen) and profile details (tier, region, criticality).
- **Fallback:** If SUP-007 is not first, search "SUP-007". The scenario is seeded deterministically, so if it is missing, rerun `make reset`.

## Step 4 — Trend, anomaly, external event, network context (≈ 2 min) · Persona: planner
- **Do:**
  1. **Trend panel:** observed weekly lead time vs expected, plus the 4-week forecast with its interval.
  2. **Anomalies panel:** the cold-chain temperature anomaly (value outside 2–8 °C, or a high robust z-score). Click through to the shipment to show the temperature chart with the 2–8 °C band.
  3. **External events panel:** the port-congestion event in the supplier's region, marked **fixture**.
  4. **Upstream suppliers panel:** on the same supplier page, show the upstream suppliers with their bands, and the "Upstream network (heuristic)" component in the explanation. The evidence list names the upstream supplier with the highest own risk (read the name and value from the screen; in the seeded data it is a tier-2 supplier at roughly 60% own risk, while the heavily weighted Harbor Polymer Works sits in the low band). The dedicated Network page was removed on 2026-11-10 (DECISIONS).
- **Say:** "Four kinds of evidence point the same way: lead times are drifting above expected, a refrigerated shipment had a temperature excursion, there's a port-congestion event in the region — that's a stored fixture, not a live feed — and one of its upstream tier-2 suppliers is itself high risk. The network score is a **graph propagation heuristic, not a graph neural network**; a GNN is future work."
- **Expect:** Each panel has data. The forecast shows an interval band. The event is labelled fixture/synthetic. The upstream list shows band text.
- **Fallback:** Use the "View as table" alternatives if a chart doesn't render.

## Step 5 — Score, band, horizon, model version, top factors (≈ 1.5 min) · Persona: planner
- **Do:** Open the **Explanation** panel on SUP-007.
- **Say:** "The model gives an **estimated probability** that a shipment from this supplier will be more than two days late, scored as of order date through the expected delivery date. Here are the top contributing factors and their direction. These are approximate attributions, computed by swapping each feature for a typical value. This is the model version and when it was trained. The composite index combines the ML probability with the anomaly, external, and network components using configurable weights. The model can be wrong, and the limitations are listed here."
- **Expect:** Probability, index, band, horizon, model version and timestamp, top 5 factors, evidence items, and limitations text are all visible.
- **Fallback:** If the explanation is unavailable, show `/api/suppliers/SUP-007` JSON and explain the fields.

## Step 6 — Compare with a simple baseline (≈ 1.5 min) · Persona: any
- **Do:** Open **Model Evaluation**.
- **Say:** "This is a reproducible evaluation on a **time-ordered held-out slice** — the model never saw the future during training. I compare the champion against a prior-only dummy and a simple supplier-history heuristic. Because risk events are rare, I look at PR-AUC, precision, recall, F1, and calibration, not just accuracy. These numbers are measured on **synthetic data only**." Read the champion's and the baseline's PR-AUC from the screen. If the champion does **not** beat the baseline, say so plainly.
- **Expect:** A metrics table, confusion matrix, calibration table, split dates, seed, the forecast MAE vs naive, and limitations.
- **Fallback:** Open `backend/artifacts/evaluation_report.json`.

## Step 7 — Review the alert: escalate → mitigate (≈ 2 min) · Personas: planner, then risk_manager
- **Do:**
  1. From SUP-007, open the linked **alert**. Show "Recommended: mitigate — requires human review".
  2. As **planner**: choose **escalate**, set owner **risk_manager**, add the note "Temperature excursion + port congestion; requesting risk review." → **Save**.
  3. Switch persona to **risk_manager** (point out the "not real authentication" note). Open the alert, choose **mitigate**, and enter the plan note "Contact supplier for recovery plan; review alternate sources." → set status **resolved** → **Save**.
- **Say:** "The system only **recommends**, and it never closes an alert on its own. A person decides. 'Mitigate' records a plan — the system doesn't place orders, switch suppliers, or contact anyone."
- **Expect:** A success message after each save; status and owner update.
- **Fallback:** On a 409 conflict, click **Reload** and repeat. On a 403, check the persona.

## Step 8 — Audit history (≈ 0.5 min) · Persona: risk_manager
- **Do:** Show the alert's **Audit history**, then the global **Audit** page.
- **Say:** "Every change is recorded with who made it and when: the planner's escalation and the risk manager's mitigation. The audit log is append-only through the API."
- **Expect:** Entries attributed to `planner` then `risk_manager`, with before/after values.

## Step 9 — Malformed CSV upload (≈ 1 min) · Persona: demo_admin
- **Do:** Go to **Data → Import shipments**. Tick "I confirm this file contains only synthetic, non-confidential data" (required). Upload `shipments_malformed_sample.csv`. Show the accepted/rejected counts and the row-level error table. Click **Download error report**. Optionally upload `shipments_valid_sample.csv` and note that the affected suppliers are re-scored.
- **Say:** "Bad data is rejected row by row with the reason — a missing column, a bad date, an unknown supplier — and valid rows still go in. The error report is protected against spreadsheet formula injection."
- **Expect:** Error rows with row number, column, and message; the CSV downloads.

## Step 10 — Graceful external-service failure (≈ 1 min) · Persona: demo_admin
- **Do:** On **Data → External signals**, turn on **Simulate outage**, then click **Refresh signals**. Open SUP-007 again.
- **Say:** "If the external feed fails, the app says so — status is 'degraded, using fixtures' — and everything keeps working from the last good data."
- **Expect:** A degraded banner; events are still shown. Turn the outage **off** → status returns to healthy.

## Step 11 — Limitations, provenance, prohibited actions (≈ 1 min) · Persona: any
- **Do:** Open **About**.
- **Say:** "To be clear about scope: all data is synthetic, and metrics describe only this generator. The composite index is not a probability. The network score is a heuristic, not a GNN. The LSTM, Transformer, and NLP components from my literature review are future work. This is educational decision support. It never places orders, switches suppliers, pays, or changes contracts — people make every decision, and the audit log proves it."
- **Expect:** The About page lists limitations, data provenance, and prohibited actions.

---

## Timing Summary
| Step | Minutes |
|---|---|
| 1 Reset | 1 |
| 2 Dashboard | 1 |
| 3 Drill-in | 1 |
| 4 Evidence | 2 |
| 5 Explanation | 1.5 |
| 6 Evaluation | 1.5 |
| 7 Review | 2 |
| 8 Audit | 0.5 |
| 9 CSV | 1 |
| 10 Outage | 1 |
| 11 Limitations | 1 |
| **Total** | **≈ 12.5** (trim Step 4 or 9 to reach 10) |

## Phrases to Avoid
- "The model predicts X **will** be late" → say "estimated likelihood".
- "This saves N days / $X" → no savings claims.
- "Our accuracy is …" → report PR-AUC/F1 on synthetic data, with that label.
- "The GNN shows …" → "graph propagation heuristic".
- "The system mitigates …" → "a person records a mitigation plan".
