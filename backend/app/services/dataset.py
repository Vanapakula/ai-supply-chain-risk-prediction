"""Dataset provenance and dataset packs (DR-001, DR-007).

A *dataset pack* is a folder that replaces the synthetic seed with another dataset:

    manifest.json        {name, source_label, license, is_synthetic, as_of_date,
                          delay_threshold_days?, attribution?, notes?}
    suppliers.csv        id,name,tier,country,region,category,criticality,baseline_lead_time_days
    shipments.csv        shipment_id,supplier_id,origin_region,destination,product_category,
                         transport_mode,order_date,expected_date,actual_date,status,quantity,is_cold_chain
    relationships.csv    (optional) source_supplier_id,target_supplier_id,relation_type,weight
    observations.csv     (optional) shipment_id,supplier_id,observed_at,metric,value
    events.json          (optional) {"events": [{id,event_date,end_date,region,event_type,severity,
                                                  title,description,source_label}]}

Packs are validated row by row before anything is written; a pack with any error is rejected
whole. The active dataset's as-of date drives every "today" calculation (``effective_settings``).
"""

from __future__ import annotations

import csv
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import (
    DISCLAIMER,
    Criticality,
    EventType,
    RelationType,
    ShipmentStatus,
    TransportMode,
)
from app.models import (
    DatasetInfo,
    ExternalEvent,
    Observation,
    Shipment,
    Supplier,
    SupplierRelationship,
)
from app.services import audit

MANIFEST = "manifest.json"
SUPPLIER_COLUMNS = (
    "id",
    "name",
    "tier",
    "country",
    "region",
    "category",
    "criticality",
    "baseline_lead_time_days",
)
SHIPMENT_COLUMNS = (
    "shipment_id",
    "supplier_id",
    "origin_region",
    "destination",
    "product_category",
    "transport_mode",
    "order_date",
    "expected_date",
    "actual_date",
    "status",
    "quantity",
    "is_cold_chain",
)
RELATIONSHIP_COLUMNS = ("source_supplier_id", "target_supplier_id", "relation_type", "weight")
OBSERVATION_COLUMNS = ("shipment_id", "supplier_id", "observed_at", "metric", "value")
ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9_-]{1,31}$")
REGION_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{0,7}$")
BOOL = {"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False}
MAX_ERRORS = 200
SOURCE = "dataset_pack"


class PackError(Exception):
    def __init__(self, errors: list[str]) -> None:
        super().__init__(f"{len(errors)} problem(s) in dataset pack")
        self.errors = errors[:MAX_ERRORS]


@dataclass
class Manifest:
    name: str
    source_label: str
    license: str
    is_synthetic: bool
    as_of_date: date
    delay_threshold_days: int | None = None  # None → the app's DELAY_THRESHOLD_DAYS setting
    attribution: str = ""
    notes: str = ""


@dataclass
class ParsedPack:
    manifest: Manifest
    suppliers: list[dict[str, Any]] = field(default_factory=list)
    shipments: list[dict[str, Any]] = field(default_factory=list)
    relationships: list[dict[str, Any]] = field(default_factory=list)
    observations: list[dict[str, Any]] = field(default_factory=list)
    events: list[dict[str, Any]] = field(default_factory=list)

    def counts(self) -> dict[str, int]:
        return {
            "suppliers": len(self.suppliers),
            "relationships": len(self.relationships),
            "shipments": len(self.shipments),
            "observations": len(self.observations),
            "events": len(self.events),
        }


# ----------------------------------------------------------------------------- provenance


def active_dataset(session: Session) -> DatasetInfo | None:
    return session.scalars(select(DatasetInfo).where(DatasetInfo.is_active.is_(True))).first()


def effective_settings(session: Session, settings: Settings) -> Settings:
    """Settings whose as-of date follows the active dataset (synthetic seed keeps the default)."""
    ds = active_dataset(session)
    if ds is None:
        return settings
    update: dict[str, object] = {}
    if ds.as_of_date != settings.demo_as_of_date:
        update["demo_as_of_date"] = ds.as_of_date
    if (
        ds.delay_threshold_days is not None
        and ds.delay_threshold_days != settings.delay_threshold_days
    ):
        update["delay_threshold_days"] = ds.delay_threshold_days
    return settings.model_copy(update=update) if update else settings


def disclaimer_for(ds: DatasetInfo | None) -> str:
    if ds is None or ds.is_synthetic:
        return DISCLAIMER
    return (
        f"Public dataset: {ds.name} ({ds.license}) · Educational decision support · "
        "No autonomous actions — every response is decided by a person."
    )


def record_dataset(
    session: Session,
    *,
    name: str,
    source_label: str,
    license: str,
    is_synthetic: bool,
    as_of: date,
    counts: dict[str, int],
    delay_threshold_days: int | None = None,
) -> DatasetInfo:
    session.execute(update(DatasetInfo).values(is_active=False))
    row = DatasetInfo(
        name=name[:120],
        source_label=source_label[:200],
        license=license[:120],
        is_synthetic=is_synthetic,
        as_of_date=as_of,
        delay_threshold_days=delay_threshold_days,
        loaded_at=datetime.now(UTC).replace(tzinfo=None, microsecond=0),
        counts=counts,
        is_active=True,
    )
    session.add(row)
    session.flush()
    return row


# ----------------------------------------------------------------------------- validation


def _read_csv(path: Path, columns: tuple[str, ...], errors: list[str]) -> list[dict[str, str]]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        errors.append(f"{path.name}: cannot read ({exc})")
        return []
    reader = csv.DictReader(text.splitlines())
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in columns if c not in header]
    if missing:
        errors.append(f"{path.name}: missing columns {', '.join(missing)}")
        return []
    return [{k.strip(): (v or "").strip() for k, v in r.items() if k} for r in reader]


def _date(value: str) -> date | None:
    try:
        return date.fromisoformat(value) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) else None
    except ValueError:
        return None


def _datetime(value: str) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "")).replace(tzinfo=None)
    except ValueError:
        return None


def _reporter(errors: list[str], prefix: str) -> Callable[[str], None]:
    def report(message: str) -> None:
        errors.append(f"{prefix}: {message}")

    return report


def read_manifest(pack_dir: Path, errors: list[str]) -> Manifest | None:
    path = pack_dir / MANIFEST
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        errors.append(f"{MANIFEST}: cannot read ({exc})")
        return None
    problems = []
    for key in ("name", "source_label", "license", "as_of_date"):
        if not isinstance(raw.get(key), str) or not raw[key].strip():
            problems.append(f"{MANIFEST}: '{key}' must be a non-empty string")
    if not isinstance(raw.get("is_synthetic"), bool):
        problems.append(f"{MANIFEST}: 'is_synthetic' must be true or false")
    as_of = _date(str(raw.get("as_of_date", "")))
    if as_of is None:
        problems.append(f"{MANIFEST}: 'as_of_date' must be YYYY-MM-DD")
    thr = raw.get("delay_threshold_days")
    if thr is not None and (
        not isinstance(thr, int) or isinstance(thr, bool) or not 0 <= thr <= 30
    ):
        problems.append(f"{MANIFEST}: 'delay_threshold_days' must be an integer 0–30 when given")
    if problems or as_of is None:
        errors.extend(problems)
        return None
    return Manifest(
        name=raw["name"].strip(),
        source_label=raw["source_label"].strip(),
        license=raw["license"].strip(),
        is_synthetic=raw["is_synthetic"],
        as_of_date=as_of,
        delay_threshold_days=thr,
        attribution=str(raw.get("attribution", "")).strip(),
        notes=str(raw.get("notes", "")).strip(),
    )


def validate_pack(pack_dir: Path) -> ParsedPack:
    errors: list[str] = []
    manifest = read_manifest(pack_dir, errors)
    if manifest is None:
        raise PackError(errors)
    as_of = manifest.as_of_date
    loaded_at = datetime.now(UTC).replace(tzinfo=None, microsecond=0)
    pack = ParsedPack(manifest)

    # suppliers
    sup_ids: set[str] = set()
    for n, row in enumerate(_read_csv(pack_dir / "suppliers.csv", SUPPLIER_COLUMNS, errors), 1):
        before = len(errors)
        err = _reporter(errors, f"suppliers.csv row {n}")
        sid = row["id"]
        if not ID_RE.fullmatch(sid):
            err("id must be 2–32 chars of A–Z, 0–9, '-' or '_'")
        elif sid in sup_ids:
            err("duplicate id")
        sup_ids.add(sid)
        if not 1 <= len(row["name"]) <= 120:
            err("name must be 1–120 characters")
        if row["tier"] not in {"1", "2", "3"}:
            err("tier must be 1, 2 or 3")
        if not 1 <= len(row["country"]) <= 60:
            err("country must be 1–60 characters")
        if not REGION_RE.fullmatch(row["region"]):
            err("region must be a short code (A–Z, 0–9, '-', up to 8 chars)")
        if not 1 <= len(row["category"]) <= 60:
            err("category must be 1–60 characters")
        if row["criticality"] not in {c.value for c in Criticality}:
            err("criticality must be low, medium or high")
        if (
            not row["baseline_lead_time_days"].isdigit()
            or not 1 <= int(row["baseline_lead_time_days"]) <= 365
        ):
            err("baseline_lead_time_days must be 1–365")
        if len(errors) == before:
            pack.suppliers.append(
                {
                    "id": sid,
                    "name": row["name"],
                    "tier": int(row["tier"]) if row["tier"].isdigit() else 1,
                    "country": row["country"],
                    "region": row["region"],
                    "category": row["category"],
                    "criticality": row["criticality"],
                    "baseline_lead_time_days": int(row["baseline_lead_time_days"] or 1),
                    "source": SOURCE,
                    "is_synthetic": manifest.is_synthetic,
                    "created_at": loaded_at,
                }
            )
    if not pack.suppliers and not errors:
        errors.append("suppliers.csv: no rows")

    # shipments
    ship_ids: set[str] = set()
    modes = {m.value for m in TransportMode}
    statuses = {s.value for s in ShipmentStatus}
    for n, row in enumerate(_read_csv(pack_dir / "shipments.csv", SHIPMENT_COLUMNS, errors), 1):
        before = len(errors)
        err = _reporter(errors, f"shipments.csv row {n}")
        sid = row["shipment_id"]
        if not ID_RE.fullmatch(sid):
            err("shipment_id must be 2–32 chars of A–Z, 0–9, '-' or '_'")
        elif sid in ship_ids:
            err("duplicate shipment_id")
        ship_ids.add(sid)
        if row["supplier_id"] not in sup_ids:
            err("supplier_id not in suppliers.csv")
        if not REGION_RE.fullmatch(row["origin_region"]):
            err("origin_region must be a short code")
        if not 1 <= len(row["destination"]) <= 80:
            err("destination must be 1–80 characters")
        if not 1 <= len(row["product_category"]) <= 60:
            err("product_category must be 1–60 characters")
        if row["transport_mode"] not in modes:
            err("transport_mode must be sea, air, road or rail")
        od, ed = _date(row["order_date"]), _date(row["expected_date"])
        ad = _date(row["actual_date"]) if row["actual_date"] else None
        if od is None:
            err("order_date must be YYYY-MM-DD")
        elif od > as_of:
            err("order_date is after the manifest as_of_date")
        if ed is None:
            err("expected_date must be YYYY-MM-DD")
        elif od and ed < od:
            err("expected_date is before order_date")
        if row["actual_date"] and ad is None:
            err("actual_date must be YYYY-MM-DD or empty")
        elif ad and od and ad < od:
            err("actual_date is before order_date")
        elif ad and ad > as_of:
            err("actual_date is after the manifest as_of_date")
        status = row["status"]
        if status not in statuses:
            err("status must be in_transit, delivered or cancelled")
        elif status == "delivered" and ad is None:
            err("delivered shipments need an actual_date")
        elif status != "delivered" and ad is not None:
            err(f"actual_date must be empty when status is {status}")
        qty = int(row["quantity"]) if row["quantity"].isdigit() else 0
        if not 1 <= qty <= 1_000_000:
            err("quantity must be a whole number from 1 to 1,000,000")
        cold = BOOL.get(row["is_cold_chain"].lower())
        if cold is None:
            err("is_cold_chain must be true/false")
        if len(errors) == before and od and ed:
            pack.shipments.append(
                {
                    "id": sid,
                    "supplier_id": row["supplier_id"],
                    "origin_region": row["origin_region"],
                    "destination": row["destination"],
                    "product_category": row["product_category"],
                    "transport_mode": row["transport_mode"],
                    "order_date": od,
                    "expected_date": ed,
                    "actual_date": ad,
                    "status": status,
                    "quantity": qty,
                    "is_cold_chain": bool(cold),
                    "source": SOURCE,
                    "is_synthetic": manifest.is_synthetic,
                    "import_batch_id": None,
                }
            )
    if not pack.shipments and not errors:
        errors.append("shipments.csv: no rows")

    # relationships (optional)
    rel_path = pack_dir / "relationships.csv"
    seen_rel: set[tuple[str, str]] = set()
    if rel_path.is_file():
        rel_types = {r.value for r in RelationType}
        for n, row in enumerate(_read_csv(rel_path, RELATIONSHIP_COLUMNS, errors), 1):
            before = len(errors)
            err = _reporter(errors, f"relationships.csv row {n}")
            s, t = row["source_supplier_id"], row["target_supplier_id"]
            if s not in sup_ids or t not in sup_ids:
                err("both supplier ids must be in suppliers.csv")
            if s == t:
                err("a supplier cannot supply itself")
            if (s, t) in seen_rel:
                err("duplicate relationship")
            seen_rel.add((s, t))
            if row["relation_type"] not in rel_types:
                err(
                    "relation_type must be supplies_component, supplies_material "
                    "or logistics_partner"
                )
            try:
                w = float(row["weight"])
            except ValueError:
                w = -1.0
            if not 0 < w <= 1:
                err("weight must be in (0, 1]")
            if len(errors) == before:
                pack.relationships.append(
                    {
                        "source_supplier_id": s,
                        "target_supplier_id": t,
                        "relation_type": row["relation_type"],
                        "weight": round(w, 4),
                        "source": SOURCE,
                        "is_synthetic": manifest.is_synthetic,
                    }
                )

    # observations (optional)
    obs_path = pack_dir / "observations.csv"
    if obs_path.is_file():
        for n, row in enumerate(_read_csv(obs_path, OBSERVATION_COLUMNS, errors), 1):
            before = len(errors)
            err = _reporter(errors, f"observations.csv row {n}")
            if row["shipment_id"] and row["shipment_id"] not in ship_ids:
                err("shipment_id not in shipments.csv")
            if row["supplier_id"] not in sup_ids:
                err("supplier_id not in suppliers.csv")
            ts = _datetime(row["observed_at"])
            if ts is None:
                err("observed_at must be an ISO datetime")
            if row["metric"] != "temperature_c":
                err("metric must be temperature_c")
            try:
                value = float(row["value"])
            except ValueError:
                value = float("nan")
                err("value must be a number")
            if len(errors) == before and ts is not None:
                pack.observations.append(
                    {
                        "shipment_id": row["shipment_id"] or None,
                        "supplier_id": row["supplier_id"],
                        "observed_at": ts,
                        "metric": "temperature_c",
                        "value": round(value, 3),
                        "source": SOURCE,
                        "is_synthetic": manifest.is_synthetic,
                    }
                )

    # events (optional)
    ev_path = pack_dir / "events.json"
    if ev_path.is_file():
        try:
            raw_events = json.loads(ev_path.read_text(encoding="utf-8")).get("events", [])
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            raw_events = []
            errors.append(f"events.json: cannot read ({exc})")
        types = {e.value for e in EventType}
        seen_ev: set[str] = set()
        for n, ev in enumerate(raw_events, 1):
            before = len(errors)
            err = _reporter(errors, f"events.json event {n}")
            eid = str(ev.get("id", ""))
            if not 1 <= len(eid) <= 64 or eid in seen_ev:
                err("id must be unique and 1–64 characters")
            seen_ev.add(eid)
            d = _date(str(ev.get("event_date", "")))
            end = _date(str(ev.get("end_date"))) if ev.get("end_date") else None
            if d is None:
                err("event_date must be YYYY-MM-DD")
            if ev.get("end_date") and end is None:
                err("end_date must be YYYY-MM-DD or null")
            elif end and d and end < d:
                err("end_date is before event_date")
            if not REGION_RE.fullmatch(str(ev.get("region", ""))):
                err("region must be a short code")
            if ev.get("event_type") not in types:
                err("event_type is not one of the known types")
            sev = ev.get("severity")
            if not isinstance(sev, int) or not 1 <= sev <= 5:
                err("severity must be an integer 1–5")
            if not 1 <= len(str(ev.get("title", ""))) <= 160:
                err("title must be 1–160 characters")
            if len(errors) == before and d is not None:
                pack.events.append(
                    {
                        "id": eid,
                        "event_date": d,
                        "end_date": end,
                        "region": str(ev["region"]),
                        "event_type": str(ev["event_type"]),
                        "severity": int(sev),
                        "title": str(ev["title"])[:160],
                        "description": str(ev.get("description", ""))[:1000],
                        "source_label": str(ev.get("source_label", manifest.source_label))[:120],
                        "source": SOURCE,
                        "is_synthetic": manifest.is_synthetic,
                        "fetched_at": loaded_at,
                    }
                )
    if errors:
        raise PackError(errors)
    return pack


# ----------------------------------------------------------------------------- loading


def load_pack(
    session: Session,
    pack_dir: Path,
    *,
    actor: str = "cli",
    request_id: str | None = None,
) -> ParsedPack:
    """Validate, then replace all data with the pack. Raises PackError without writing."""
    from app.seed.loader import clear_all

    pack = validate_pack(pack_dir)
    clear_all(session)
    session.execute(insert(Supplier), pack.suppliers)
    if pack.relationships:
        session.execute(insert(SupplierRelationship), pack.relationships)
    if pack.events:
        session.execute(insert(ExternalEvent), pack.events)
    session.execute(insert(Shipment), pack.shipments)
    if pack.observations:
        session.execute(insert(Observation), pack.observations)
    m = pack.manifest
    record_dataset(
        session,
        name=m.name,
        source_label=m.source_label,
        license=m.license,
        is_synthetic=m.is_synthetic,
        as_of=m.as_of_date,
        counts=pack.counts(),
        delay_threshold_days=m.delay_threshold_days,
    )
    audit.record(
        session,
        actor=actor,
        action="dataset.loaded",
        entity_type="dataset",
        entity_id=m.name[:64],
        details={"counts": pack.counts(), "reason": m.license},
        request_id=request_id,
    )
    return pack
