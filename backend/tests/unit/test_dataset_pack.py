"""T-DATA-001…006 — dataset packs: validation, loading, provenance, DataCo conversion."""

from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import DatasetInfo, ExternalEvent, Shipment, Supplier
from app.services import dataset
from scripts.convert_dataco import REQUIRED, convert
from scripts.export_dataset import export

AS_OF = date(2026, 9, 30)


def _write(path: Path, header: list[str], rows: list[list[object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)


def tiny_pack(tmp_path: Path, **manifest_overrides: object) -> Path:
    pack = tmp_path / "pack"
    pack.mkdir(parents=True)
    manifest = {
        "name": "Tiny test pack",
        "source_label": "unit test",
        "license": "CC0",
        "is_synthetic": True,
        "as_of_date": AS_OF.isoformat(),
    }
    manifest.update(manifest_overrides)
    (pack / "manifest.json").write_text(json.dumps(manifest))
    _write(
        pack / "suppliers.csv",
        list(dataset.SUPPLIER_COLUMNS),
        [
            ["S1", "Alpha Parts", 1, "Testland", "T-N", "widgets", "high", 10],
            ["S2", "Beta Materials", 2, "Testland", "T-S", "raw", "low", 7],
        ],
    )
    ships = []
    for i in range(40):
        od = date(2026, 1, 1) + timedelta(days=(i * 6) % 250)
        late = i % 3 == 0
        sup = "S1" if i % 2 else "S2"
        expected = (od + timedelta(days=8)).isoformat()
        actual = (od + timedelta(days=12 if late else 8)).isoformat()
        ships.append(
            [
                f"SH{i:03d}",
                sup,
                "T-N",
                "Plant A",
                "widgets",
                "road",
                od.isoformat(),
                expected,
                actual,
                "delivered",
                100 + i,
                "false",
            ]
        )
    ships.append(
        [
            "SH900",
            "S1",
            "T-N",
            "Plant A",
            "widgets",
            "air",
            "2026-09-20",
            "2026-10-05",
            "",
            "in_transit",
            5,
            "true",
        ]
    )
    _write(pack / "shipments.csv", list(dataset.SHIPMENT_COLUMNS), ships)
    _write(
        pack / "relationships.csv",
        list(dataset.RELATIONSHIP_COLUMNS),
        [["S2", "S1", "supplies_material", 0.7]],
    )
    _write(
        pack / "observations.csv",
        list(dataset.OBSERVATION_COLUMNS),
        [["SH900", "S1", "2026-09-21T08:00:00", "temperature_c", 5.5]],
    )
    (pack / "events.json").write_text(
        json.dumps(
            {
                "events": [
                    {
                        "id": "E1",
                        "event_date": "2026-09-15",
                        "end_date": "2026-09-30",
                        "region": "T-N",
                        "event_type": "weather",
                        "severity": 3,
                        "title": "Storm",
                        "description": "test",
                    }
                ]
            }
        )
    )
    return pack


def test_t_data_001_valid_pack_parses(tmp_path: Path) -> None:
    parsed = dataset.validate_pack(tiny_pack(tmp_path))
    assert parsed.counts() == {
        "suppliers": 2,
        "relationships": 1,
        "shipments": 41,
        "observations": 1,
        "events": 1,
    }
    assert all(s["source"] == "dataset_pack" for s in parsed.shipments)


@pytest.mark.parametrize(
    ("mutate", "fragment"),
    [
        (lambda p: (p / "manifest.json").write_text("{}"), "manifest.json: 'name'"),
        (lambda p: (p / "suppliers.csv").write_text("id,name\nS1,x\n"), "missing columns"),
        (
            lambda p: _append(
                p / "shipments.csv",
                [
                    "SHX",
                    "S9",
                    "T-N",
                    "d",
                    "c",
                    "road",
                    "2026-02-01",
                    "2026-02-05",
                    "",
                    "in_transit",
                    1,
                    "no",
                ],
            ),
            "supplier_id not in suppliers.csv",
        ),
        (
            lambda p: _append(
                p / "shipments.csv",
                [
                    "SHY",
                    "S1",
                    "T-N",
                    "d",
                    "c",
                    "boat",
                    "2026-02-01",
                    "2026-02-05",
                    "",
                    "in_transit",
                    1,
                    "no",
                ],
            ),
            "transport_mode",
        ),
        (
            lambda p: _append(
                p / "shipments.csv",
                [
                    "SHZ",
                    "S1",
                    "T-N",
                    "d",
                    "c",
                    "road",
                    "2026-02-09",
                    "2026-02-05",
                    "",
                    "in_transit",
                    1,
                    "no",
                ],
            ),
            "expected_date is before order_date",
        ),
        (
            lambda p: _append(
                p / "shipments.csv",
                [
                    "SHW",
                    "S1",
                    "T-N",
                    "d",
                    "c",
                    "road",
                    "2026-12-01",
                    "2026-12-05",
                    "",
                    "in_transit",
                    1,
                    "no",
                ],
            ),
            "after the manifest as_of_date",
        ),
        (
            lambda p: _append(p / "relationships.csv", ["S1", "S1", "supplies_material", 0.5]),
            "cannot supply itself",
        ),
        (
            lambda p: _append(
                p / "observations.csv", ["SH900", "S1", "not-a-time", "temperature_c", 1]
            ),
            "observed_at",
        ),
    ],
)
def test_t_data_002_invalid_packs_rejected(tmp_path: Path, mutate: object, fragment: str) -> None:
    pack = tiny_pack(tmp_path)
    mutate(pack)  # type: ignore[operator]
    with pytest.raises(dataset.PackError) as exc:
        dataset.validate_pack(pack)
    assert any(fragment in e for e in exc.value.errors), exc.value.errors


def _append(path: Path, row: list[object]) -> None:
    with path.open("a", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerow(row)


def test_t_data_003_load_pack_replaces_data_and_records_provenance(
    db: Session, settings: Settings, tmp_path: Path
) -> None:
    before_sup = db.scalar(select(func.count()).select_from(Supplier))
    assert before_sup == 40
    dataset.load_pack(db, tiny_pack(tmp_path, as_of_date="2026-10-15"), actor="test")
    assert db.scalar(select(func.count()).select_from(Supplier)) == 2
    assert db.scalar(select(func.count()).select_from(Shipment)) == 41
    assert db.get(ExternalEvent, "E1") is not None
    ds = dataset.active_dataset(db)
    assert (
        ds is not None
        and ds.name == "Tiny test pack"
        and ds.is_active
        and ds.as_of_date == date(2026, 10, 15)
    )
    eff = dataset.effective_settings(db, settings)
    assert eff.demo_as_of_date == date(2026, 10, 15) and eff.delay_threshold_days == 2
    dataset.load_pack(db, tiny_pack(tmp_path / "b", delay_threshold_days=0), actor="test")
    assert dataset.effective_settings(db, settings).delay_threshold_days == 0
    assert settings.demo_as_of_date == AS_OF  # base settings untouched
    assert (
        db.scalar(
            select(func.count()).select_from(DatasetInfo).where(DatasetInfo.is_active.is_(True))
        )
        == 1
    )


def test_t_data_004_invalid_pack_writes_nothing(db: Session, tmp_path: Path) -> None:
    pack = tiny_pack(tmp_path)
    _append(
        pack / "shipments.csv",
        [
            "BAD",
            "S9",
            "T-N",
            "d",
            "c",
            "road",
            "2026-02-01",
            "2026-02-05",
            "",
            "in_transit",
            1,
            "no",
        ],
    )
    with pytest.raises(dataset.PackError):
        dataset.load_pack(db, pack)
    assert db.scalar(select(func.count()).select_from(Supplier)) == 40  # untouched


def test_t_data_005_export_roundtrip_is_loadable(tmp_path: Path) -> None:
    counts = export(tmp_path / "exported", 7, AS_OF)
    parsed = dataset.validate_pack(tmp_path / "exported")
    assert parsed.counts()["suppliers"] == counts["suppliers"] == 40
    assert parsed.counts()["shipments"] == counts["shipments"]
    assert parsed.manifest.is_synthetic is True


def test_t_data_006_dataco_converter(tmp_path: Path) -> None:
    src = tmp_path / "DataCoSupplyChainDataset.csv"
    header = [*REQUIRED, "Customer Email", "Customer Password", "Customer Fname"]
    rows = []
    for i in range(30):
        rows.append(
            [
                4 if i % 4 else 6,
                4,
                "Late delivery" if i % 4 == 0 else "Shipping on time",
                "Fan Shop",
                "Europe",
                "Francia",
                "Western Europe",
                "Fishing",
                2,
                1000 + i,
                5000 + i,
                "COMPLETE" if i != 5 else "CANCELED",
                f"1/{(i % 27) + 1}/2017 10:00",
                "Standard Class",
                "secret@example.com",
                "p4ss",
                "Jane",
            ]
        )
    with src.open("w", newline="", encoding="latin-1") as fh:
        csv.writer(fh).writerow(header)
        csv.writer(fh).writerows(rows)
    counts = convert(src, tmp_path / "dataco")
    assert counts == {"suppliers": 1, "shipments": 30, "skipped_rows": 0}
    pack_text = (tmp_path / "dataco" / "shipments.csv").read_text() + (
        tmp_path / "dataco" / "suppliers.csv"
    ).read_text()
    assert (
        "secret@example.com" not in pack_text
        and "p4ss" not in pack_text
        and "Jane" not in pack_text
    )
    parsed = dataset.validate_pack(tmp_path / "dataco")
    assert parsed.manifest.is_synthetic is False and parsed.manifest.license == "CC BY 4.0"
    cancelled = [s for s in parsed.shipments if s["status"] == "cancelled"]
    assert len(cancelled) == 1 and cancelled[0]["actual_date"] is None
    late = [
        s
        for s in parsed.shipments
        if s["actual_date"] and (s["actual_date"] - s["expected_date"]).days == 2
    ]
    assert len(late) == 8  # every 4th row (i = 0, 4, …, 28) ships in 6 days vs 4 scheduled
