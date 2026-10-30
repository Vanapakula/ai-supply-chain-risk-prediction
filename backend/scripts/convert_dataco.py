"""Convert the public DataCo Smart Supply Chain dataset into a dataset pack.

Source: Constante, F., Silva, F., Pereira, A. (2019). "DataCo SMART SUPPLY CHAIN FOR BIG DATA
ANALYSIS", Mendeley Data, V5, doi:10.17632/8gx2fvg2k6.5 — licence CC BY 4.0.
Download `DataCoSupplyChainDataset.csv` yourself from https://data.mendeley.com/datasets/8gx2fvg2k6
and run (from backend/):

    uv run python -m scripts.convert_dataco /path/to/DataCoSupplyChainDataset.csv ../datasets/dataco

What this does, honestly:
* DataCo is *customer-order* delivery data (a retailer shipping to customers), not supplier data.
  To exercise this app's pipeline we treat each fulfilment lane — ``Department Name`` × ``Market``
  — as a "supplier", with the market as its region. Delay patterns are real; the supplier framing is
  a modelling choice and is stated in the pack manifest.
* Only operational columns are used. Customer names, e-mails, passwords, addresses and
  coordinates present in the source file are NOT read into the pack (DR-007).
* Delay = ``Days for shipping (real)`` − ``Days for shipment (scheduled)``. The pack sets
  ``delay_threshold_days: 0`` (late = any delay), which reproduces the source's own
  ``Late_delivery_risk`` flag without copying it; the label is still derived by the app.
* Orders with status CANCELED/SUSPECTED_FRAUD become cancelled shipments (no delivery date).
* The as-of date is the latest shipping date in the file; orders still "in transit" relative
  to it are kept as open shipments.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import median
from typing import Any

from app.services.dataset import SHIPMENT_COLUMNS, SUPPLIER_COLUMNS

REQUIRED = [
    "Days for shipping (real)",
    "Days for shipment (scheduled)",
    "Delivery Status",
    "Department Name",
    "Market",
    "Order Country",
    "Order Region",
    "Category Name",
    "Order Item Quantity",
    "Order Id",
    "Order Item Id",
    "Order Status",
    "order date (DateOrders)",
    "Shipping Mode",
]
MODE_MAP = {
    "Standard Class": "road",
    "Second Class": "rail",
    "First Class": "air",
    "Same Day": "air",
}
REGION_CODE = {
    "Africa": "AFRICA",
    "Europe": "EUROPE",
    "LATAM": "LATAM",
    "Pacific Asia": "PAC-ASIA",
    "USCA": "USCA",
}
CANCELLED_STATUSES = {"CANCELED", "SUSPECTED_FRAUD"}
DATE_FORMATS = ("%m/%d/%Y %H:%M", "%m/%d/%Y", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d")


def parse_date(value: str) -> date | None:
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def slug(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "-", text.upper()).strip("-")[:20]


def convert(src: Path, out: Path, max_rows: int | None = None) -> dict[str, Any]:
    with src.open(encoding="latin-1", newline="") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            raise SystemExit(f"missing expected DataCo columns: {missing}")
        rows: list[dict[str, str]] = []
        for i, row in enumerate(reader):
            if max_rows is not None and i >= max_rows:
                break
            rows.append(row)

    lanes: dict[tuple[str, str], list[int]] = defaultdict(list)
    parsed: list[dict[str, Any]] = []
    skipped = 0
    for r in rows:
        od = parse_date(r["order date (DateOrders)"])
        try:
            real = int(float(r["Days for shipping (real)"]))
            sched = int(float(r["Days for shipment (scheduled)"]))
            qty = int(float(r["Order Item Quantity"]))
        except ValueError:
            skipped += 1
            continue
        mode = MODE_MAP.get(r["Shipping Mode"].strip())
        region = REGION_CODE.get(r["Market"].strip())
        if od is None or mode is None or region is None or qty < 1 or sched < 0 or real < 0:
            skipped += 1
            continue
        dept = r["Department Name"].strip()
        lane = (dept, region)
        lanes[lane].append(sched)
        parsed.append(
            {
                "lane": lane,
                "order_date": od,
                "sched": sched,
                "real": real,
                "qty": qty,
                "mode": mode,
                "region": region,
                "country": r["Order Country"].strip()[:60],
                "category": r["Category Name"].strip()[:60],
                "dest": (r["Order Region"].strip() or "customer")[:80],
                "cancelled": r["Order Status"].strip().upper() in CANCELLED_STATUSES,
                "item_id": r["Order Item Id"].strip(),
            }
        )
    if not parsed:
        raise SystemExit("no usable rows")

    as_of = max(p["order_date"] + timedelta(days=p["real"]) for p in parsed)
    suppliers: list[dict[str, Any]] = []
    supplier_id: dict[tuple[str, str], str] = {}
    for (dept, region), scheds in sorted(lanes.items()):
        sid = f"{slug(dept)}-{region}"[:32]
        supplier_id[(dept, region)] = sid
        suppliers.append(
            {
                "id": sid,
                "name": f"{dept} fulfilment — {region.replace('-', ' ').title()} (DataCo lane)",
                "tier": 1,
                "country": "various",
                "region": region,
                "category": slug(dept).lower().replace("-", "_") or "general",
                "criticality": "medium",
                "baseline_lead_time_days": max(1, int(median(scheds))),
            }
        )

    shipments: list[dict[str, Any]] = []
    seen: set[str] = set()
    for p in sorted(parsed, key=lambda x: (x["order_date"], x["item_id"])):
        sid = f"DC-{p['item_id']}"
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{1,31}", sid) or sid in seen:
            skipped += 1
            continue
        seen.add(sid)
        expected = p["order_date"] + timedelta(days=p["sched"])
        actual = p["order_date"] + timedelta(days=p["real"])
        if p["cancelled"]:
            status, actual_s = "cancelled", ""
        elif actual <= as_of:
            status, actual_s = "delivered", actual.isoformat()
        else:
            status, actual_s = "in_transit", ""
        shipments.append(
            {
                "shipment_id": sid,
                "supplier_id": supplier_id[p["lane"]],
                "origin_region": p["region"],
                "destination": f"{p['dest']}, {p['country']}"[:80],
                "product_category": p["category"] or "general",
                "transport_mode": p["mode"],
                "order_date": p["order_date"].isoformat(),
                "expected_date": expected.isoformat(),
                "actual_date": actual_s,
                "status": status,
                "quantity": p["qty"],
                "is_cold_chain": "false",
            }
        )

    out.mkdir(parents=True, exist_ok=True)
    for name, columns, data in (
        ("suppliers.csv", SUPPLIER_COLUMNS, suppliers),
        ("shipments.csv", SHIPMENT_COLUMNS, shipments),
    ):
        with (out / name).open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(columns)
            for row in data:
                w.writerow([row[c] for c in columns])
    counts = {"suppliers": len(suppliers), "shipments": len(shipments), "skipped_rows": skipped}
    (out / "manifest.json").write_text(
        json.dumps(
            {
                "name": "DataCo Smart Supply Chain (converted)",
                "source_label": (
                    "Constante, Silva & Pereira (2019), Mendeley Data V5, doi:10.17632/8gx2fvg2k6.5"
                ),
                "license": "CC BY 4.0",
                "is_synthetic": False,
                "as_of_date": as_of.isoformat(),
                "delay_threshold_days": 0,
                "attribution": (
                    "DataCo SMART SUPPLY CHAIN FOR BIG DATA ANALYSIS, Fabian Constante, "
                    "Fernando Silva, "
                    "António Pereira, Mendeley Data, V5 (2019), CC BY 4.0."
                ),
                "notes": (
                    "Customer-order delivery data; each Department × Market fulfilment lane "
                    "is treated "
                    "as a supplier. No customer personal data was copied. Delay = real − scheduled "
                    "shipping days; late = any delay (delay_threshold_days 0), matching the "
                    "source's own Late_delivery_risk flag. Converted by scripts/convert_dataco.py."
                ),
                "counts": counts,
            },
            indent=2,
        )
        + "\n"
    )
    return counts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", help="path to DataCoSupplyChainDataset.csv")
    parser.add_argument("out", help="output pack folder")
    parser.add_argument("--max-rows", type=int, default=None, help="convert only the first N rows")
    args = parser.parse_args()
    print(json.dumps(convert(Path(args.source), Path(args.out), args.max_rows)))


if __name__ == "__main__":
    main()
