"""CSV shipment import with row-level validation (FR-017, ADR-013, TSD §8)."""

from __future__ import annotations

import csv
import io
import re
import uuid
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.constants import PRODUCT_CATEGORIES, REGIONS, ShipmentStatus, TransportMode
from app.models import ImportBatch, Shipment, Supplier
from app.services import audit

REQUIRED_COLUMNS = (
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
OPTIONAL_COLUMNS = ("data_label",)
ID_RE = re.compile(r"^[A-Z0-9][A-Z0-9-]{2,31}$")
PRINTABLE_RE = re.compile(r"^[^\x00-\x1f\x7f]{1,80}$")
BOOL_VALUES = {"true": True, "1": True, "yes": True, "false": False, "0": False, "no": False}
MAX_KEPT_ERRORS = 1000
MAX_RETURNED_ERRORS = 200
SAMPLES_DIR = Path(__file__).resolve().parents[2] / "data" / "samples"
SAMPLE_FILES = {
    "valid": "shipments_valid_sample.csv",
    "malformed": "shipments_malformed_sample.csv",
    "template": "shipments_template.csv",
}


class ImportFileError(Exception):
    def __init__(self, status_code: int, code: str, detail: str) -> None:
        super().__init__(detail)
        self.status_code, self.code, self.detail = status_code, code, detail


@dataclass
class RowError:
    row: int
    column: str
    value: str
    message: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "row": self.row,
            "column": self.column,
            "value": self.value,
            "message": self.message,
        }


@dataclass
class ParsedImport:
    total_rows: int
    valid_rows: list[dict[str, Any]] = field(default_factory=list)
    errors: list[RowError] = field(default_factory=list)  # capped at MAX_KEPT_ERRORS
    rejected_rows: int = 0


def safe_filename(name: str | None) -> str:
    base = Path(name or "upload.csv").name
    return re.sub(r"[^A-Za-z0-9._-]", "_", base)[:120] or "upload.csv"


def escape_cell(value: str) -> str:
    """Neutralise spreadsheet formula injection (THREAT_MODEL, TSD §8)."""
    return "'" + value if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def decode(raw: bytes, settings: Settings, filename: str | None) -> str:
    if not (filename or "").lower().endswith(".csv"):
        raise ImportFileError(415, "unsupported_file_type", "Upload a .csv file.")
    if len(raw) > settings.max_upload_bytes:
        raise ImportFileError(
            413, "file_too_large", f"File exceeds {settings.max_upload_bytes} bytes."
        )
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ImportFileError(415, "invalid_encoding", "The file must be UTF-8 encoded.") from exc


def _date(value: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError
    return date.fromisoformat(value)


def parse(text: str, session: Session, settings: Settings) -> ParsedImport:
    reader = csv.DictReader(io.StringIO(text))
    try:
        header = [h.strip() for h in (reader.fieldnames or [])]
        rows = list(reader)
    except csv.Error as exc:
        raise ImportFileError(422, "malformed_csv", f"The CSV could not be parsed: {exc}.") from exc
    if not header:
        raise ImportFileError(422, "empty_file", "The file has no header row.")
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise ImportFileError(
            422, "missing_columns", f"Missing required columns: {', '.join(missing)}."
        )
    if not rows:
        raise ImportFileError(422, "empty_file", "The file has a header but no data rows.")
    if len(rows) > settings.max_upload_rows:
        raise ImportFileError(
            422, "too_many_rows", f"At most {settings.max_upload_rows} rows are allowed."
        )
    as_of = settings.demo_as_of_date
    suppliers = set(session.scalars(select(Supplier.id)))
    existing = set(session.scalars(select(Shipment.id)))
    result = ParsedImport(total_rows=len(rows))
    extra = [c for c in header if c not in REQUIRED_COLUMNS and c not in OPTIONAL_COLUMNS]
    if extra:
        result.errors.append(
            RowError(0, ",".join(extra)[:60], "", "Unknown columns were ignored (warning).")
        )
    seen: set[str] = set()
    modes = {m.value for m in TransportMode}
    statuses = {s.value for s in ShipmentStatus}
    for n, raw_row in enumerate(rows, start=1):
        row = {k.strip(): (v or "").strip() for k, v in raw_row.items() if k is not None}
        errs: list[RowError] = []

        def err(
            col: str, msg: str, row: dict[str, str] = row, errs: list[RowError] = errs, n: int = n
        ) -> None:
            errs.append(RowError(n, col, row.get(col, "")[:60], msg))

        sid = row.get("shipment_id", "")
        if not ID_RE.fullmatch(sid):
            err(
                "shipment_id",
                "Must be 3–32 characters: A–Z, 0–9 and '-', starting with a letter or digit.",
            )
        elif sid in seen:
            err("shipment_id", "Duplicate shipment_id within this file.")
        elif sid in existing:
            err("shipment_id", "A shipment with this id already exists.")
        seen.add(sid)
        if row.get("supplier_id", "") not in suppliers:
            err("supplier_id", "Unknown supplier_id.")
        if row.get("origin_region", "") not in REGIONS:
            err("origin_region", f"Must be one of: {', '.join(REGIONS)}.")
        if not PRINTABLE_RE.fullmatch(row.get("destination", "")):
            err("destination", "Required; 1–80 printable characters.")
        if row.get("product_category", "") not in PRODUCT_CATEGORIES:
            err("product_category", f"Must be one of: {', '.join(PRODUCT_CATEGORIES)}.")
        if row.get("transport_mode", "") not in modes:
            err("transport_mode", "Must be one of: sea, air, road, rail.")
        dates: dict[str, date | None] = {}
        for col, required in (
            ("order_date", True),
            ("expected_date", True),
            ("actual_date", False),
        ):
            v = row.get(col, "")
            if not v:
                dates[col] = None
                if required:
                    err(col, "Required date (YYYY-MM-DD).")
                continue
            try:
                dates[col] = _date(v)
            except ValueError:
                dates[col] = None
                err(col, "Invalid date; use YYYY-MM-DD.")
        od, ed, ad = dates["order_date"], dates["expected_date"], dates["actual_date"]
        if od and od > as_of:
            err("order_date", f"Must be on or before the demo as-of date {as_of.isoformat()}.")
        if od and ed and ed < od:
            err("expected_date", "Must be on or after order_date.")
        if od and ad and ad < od:
            err("actual_date", "Must be on or after order_date.")
        if ad and ad > as_of:
            err("actual_date", f"Must be on or before the demo as-of date {as_of.isoformat()}.")
        status = row.get("status", "")
        if status not in statuses:
            err("status", "Must be one of: in_transit, delivered, cancelled.")
        elif status == "delivered" and not row.get("actual_date"):
            err("actual_date", "Required when status is delivered.")
        elif status != "delivered" and row.get("actual_date"):
            err("actual_date", f"Must be empty when status is {status}.")
        qty_raw = row.get("quantity", "")
        qty = int(qty_raw) if re.fullmatch(r"\d{1,7}", qty_raw) else 0
        if not 1 <= qty <= 1_000_000:
            err("quantity", "Must be a whole number from 1 to 1,000,000.")
        cold = BOOL_VALUES.get(row.get("is_cold_chain", "").lower())
        if cold is None:
            err("is_cold_chain", "Must be true/false, yes/no or 1/0.")
        if errs or od is None or ed is None:
            result.rejected_rows += 1
            if len(result.errors) < MAX_KEPT_ERRORS:
                result.errors.extend(errs[: MAX_KEPT_ERRORS - len(result.errors)])
            continue
        result.valid_rows.append(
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
                "source": "csv_import",
                "is_synthetic": True,
            }
        )
    return result


def import_shipments(
    session: Session,
    settings: Settings,
    *,
    raw: bytes,
    filename: str | None,
    dry_run: bool,
    actor: str,
    request_id: str | None,
) -> ImportBatch:
    text = decode(raw, settings, filename)
    parsed = parse(text, session, settings)
    batch = ImportBatch(
        id=uuid.uuid4().hex,
        filename=safe_filename(filename),
        uploaded_at=audit.now_utc(),
        actor=actor,
        dry_run=dry_run,
        status="completed" if parsed.valid_rows else "rejected",
        total_rows=parsed.total_rows,
        accepted_rows=len(parsed.valid_rows),
        rejected_rows=parsed.rejected_rows,
        errors=[e.as_dict() for e in parsed.errors],
        rescored=False,
    )
    session.add(batch)
    session.flush()
    if parsed.valid_rows and not dry_run:
        for r in parsed.valid_rows:
            r["import_batch_id"] = batch.id
        session.execute(insert(Shipment), parsed.valid_rows)
    audit.record(
        session,
        actor=actor,
        action="import.completed",
        entity_type="import_batch",
        entity_id=batch.id,
        details={
            "batch_id": batch.id,
            "filename": batch.filename,
            "dry_run": dry_run,
            "total_rows": batch.total_rows,
            "accepted_rows": batch.accepted_rows,
            "rejected_rows": batch.rejected_rows,
        },
        request_id=request_id,
    )
    return batch


def errors_csv(batch: ImportBatch) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["row", "column", "value", "message"])
    for e in batch.errors:
        writer.writerow(
            [
                e["row"],
                escape_cell(str(e["column"])),
                escape_cell(str(e["value"])),
                escape_cell(str(e["message"])),
            ]
        )
    return buf.getvalue()
