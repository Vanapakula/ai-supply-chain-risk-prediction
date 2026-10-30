# Datasets for the demo

Every folder here is a **dataset pack** that the app can load in place of its default synthetic seed
(format: `docs/TSD.md` §17). Load one from `backend/`:

```bash
uv run python -m scripts.load_dataset ../datasets/synthetic-seed7          # replace data, retrain, re-score
uv run python -m scripts.load_dataset ../datasets/synthetic-seed7 --check  # validate only
```
`make reset` always returns to the default synthetic seed (seed 42).

## Packs shipped in this repository
| Pack | What it is | Why it is useful |
|---|---|---|
| `dataco/` | **Real public data**: the DataCo Smart Supply Chain dataset (Constante, Silva & Pereira 2019, Mendeley, **CC BY 4.0**), converted on 2026-10-29 from `DataCoSupplyChainDataset.csv` (SHA-256 prefix `fa6d022ed437155e`): 180,519 orders 2015–2018 → 38 fulfilment lanes ("suppliers"), 22.9 MB. No customer personal data is included. | Shows the pipeline on real delay patterns; the app's banner and About page switch to "Public dataset (CC BY 4.0)". |

### Synthetic packs
| Pack | What it is | Why it is useful |
|---|---|---|
| `synthetic-seed42/` | The default demo world exported as a pack (40 suppliers, ~3,500 shipments, reefer readings, 64 fixture events). | Proves the export → validate → load round trip; identical to `make reset`. |
| `synthetic-seed7/` | A different random world from the same generator. | Checks that the pipeline, scores and UI do not depend on one hand-tuned seed. |
| `synthetic-seed2024/` | A third world with more cold-chain readings. | Larger observation table for anomaly testing. |

Generate more with `uv run python -m scripts.export_dataset ../datasets/<name> --seed <n>`.

## Public (real-world) data — research summary (2026-10-29)
Searched for openly licensed shipment/delivery datasets with supplier, scheduled vs. actual delivery dates and quantities.

| Dataset | Content | Licence (as published) | Verdict |
|---|---|---|---|
| **DataCo Smart Supply Chain for Big Data Analysis** — Constante, Silva & Pereira, Mendeley Data V5 (2019), doi:10.17632/8gx2fvg2k6.5 | ~180k customer orders (2015–2018): order date, scheduled vs real shipping days, shipping mode, market/region, department/category, quantity, delivery status. Includes customer PII columns. | **CC BY 4.0** (stated on the Mendeley record) | **Usable.** Converter provided: `scripts/convert_dataco.py`. It keeps only operational columns (no names, e-mails, passwords, addresses) and treats each *Department × Market* fulfilment lane as a "supplier", because the data describes a retailer's deliveries to customers, not purchases from suppliers. Stated in the pack manifest. |
| USAID "Supply Chain Shipment Pricing Data" / PEPFAR SCMS Delivery History (data.usaid.gov `a3rc-nmf6`) | ~10k health-commodity shipments 2006–2015 with vendor, country, shipment mode, scheduled vs delivered dates, quantities. | Mirrors cite CC BY-ND 4.0 / "CC-BY"; the original host **no longer resolves** (data.usaid.gov is offline as of 2026-10-29). Kaggle mirrors require a login and carry unclear terms. | Not bundled: licence unverifiable at the source and ND would forbid redistributing a converted copy. A converter can be added if you obtain the file and its licence text. |
| Kaggle "Product Backorders" | Inventory/backorder flags per SKU; no shipment dates or suppliers. | Unclear | Not a fit for shipment-delay prediction. |

### Using DataCo
The converted pack is already in `datasets/dataco/`. From `backend/`:
```bash
uv run python -m scripts.load_dataset ../datasets/dataco     # ~180k rows: a few minutes to train and score
```
To rebuild it from the source: download `DataCoSupplyChainDataset.csv` from https://data.mendeley.com/datasets/8gx2fvg2k6 (95.9 MB) and run `uv run python -m scripts.convert_dataco /path/to/DataCoSupplyChainDataset.csv ../datasets/dataco`. The app then shows "Public dataset: DataCo Smart Supply Chain (CC BY 4.0)" in the banner and the About page; the as-of date becomes the last shipping date in the file (2018-02-06). `make reset` returns to the synthetic seed.

The DataCo manifest sets `delay_threshold_days: 0` ("late = any delay", which is how the source defines its own `Late_delivery_risk` flag); with the app default of 2 days almost nothing in DataCo counts as late because its shipping classes are whole-day offsets.

Honesty notes for any public pack: the model's metrics then describe that dataset's delay patterns; the "supplier" framing is a modelling choice; no external-event fixture matches those regions unless you add an `events.json`.

Sources: [Mendeley record (DataCo, CC BY 4.0)](https://data.mendeley.com/datasets/8gx2fvg2k6/5) · [data.gov catalogue entry for the SCMS delivery history](https://catalog.data.gov/dataset/shipment-delivery) · [USAID shipment pricing mirror](https://data.amerigeoss.org/dataset/supply-chain-shipment-pricing-data)
