"""Export a SYNTHETIC dataset pack from the generator (different seeds give different worlds).

Usage (from backend/):
    uv run python -m scripts.export_dataset ../datasets/synthetic-seed42 --seed 42
    uv run python -m scripts.export_dataset ../datasets/synthetic-seed7  --seed 7 --as-of 2026-09-30

The pack can be loaded back with scripts.load_dataset and is clearly labelled synthetic.
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import date
from pathlib import Path
from typing import Any

from app.seed.generator import generate
from app.services.dataset import (
    OBSERVATION_COLUMNS,
    RELATIONSHIP_COLUMNS,
    SHIPMENT_COLUMNS,
    SUPPLIER_COLUMNS,
)
from app.services.signals.fixture import FixtureSignalProvider


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(columns)
        for r in rows:
            writer.writerow(["" if r.get(c) is None else r[c] for c in columns])


def export(out: Path, seed: int, as_of: date) -> dict[str, int]:
    events = FixtureSignalProvider().fetch_events(as_of)
    data = generate(seed, as_of, events)
    out.mkdir(parents=True, exist_ok=True)
    suppliers = [dict(s) for s in data.suppliers]
    shipments = [{**s, "shipment_id": s["id"]} for s in data.shipments]
    _write_csv(out / "suppliers.csv", SUPPLIER_COLUMNS, suppliers)
    _write_csv(out / "shipments.csv", SHIPMENT_COLUMNS, shipments)
    _write_csv(out / "relationships.csv", RELATIONSHIP_COLUMNS, data.relationships)
    _write_csv(
        out / "observations.csv",
        OBSERVATION_COLUMNS,
        [{**o, "observed_at": o["observed_at"].isoformat()} for o in data.observations],
    )
    (out / "events.json").write_text(
        json.dumps(
            {
                "label": "SYNTHETIC fixture events",
                "events": [
                    {
                        "id": e.id,
                        "event_date": e.event_date.isoformat(),
                        "end_date": e.end_date.isoformat() if e.end_date else None,
                        "region": e.region,
                        "event_type": e.event_type,
                        "severity": e.severity,
                        "title": e.title,
                        "description": e.description,
                        "source_label": e.source_label,
                    }
                    for e in events
                ],
            },
            indent=2,
        )
        + "\n"
    )
    counts = {
        "suppliers": len(suppliers),
        "shipments": len(shipments),
        "relationships": len(data.relationships),
        "observations": len(data.observations),
        "events": len(events),
    }
    (out / "manifest.json").write_text(
        json.dumps(
            {
                "name": f"Synthetic supply-chain world (seed {seed})",
                "source_label": "Deterministic synthetic generator — backend/app/seed/generator.py",
                "license": "Synthetic; no licence restrictions",
                "is_synthetic": True,
                "as_of_date": as_of.isoformat(),
                "attribution": (
                    "Generated for the CS 687 capstone demo; no real companies or people."
                ),
                "notes": (
                    "Delay process documented in the generator docstring. "
                    "Load with scripts.load_dataset."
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
    parser.add_argument("out", help="output folder for the pack")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date(2026, 9, 30))
    args = parser.parse_args()
    print(json.dumps(export(Path(args.out), args.seed, args.as_of)))


if __name__ == "__main__":
    main()
