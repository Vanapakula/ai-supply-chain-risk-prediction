"""Append-only audit writer (FR-016). Only allow-listed, non-sensitive detail keys are stored."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import AuditEvent

SAFE_DETAIL_KEYS = frozenset(
    {
        "changes",
        "recommended_action",
        "band",
        "risk_index",
        "assessment_id",
        "note_id",
        "batch_id",
        "dry_run",
        "accepted_rows",
        "rejected_rows",
        "total_rows",
        "filename",
        "model_version",
        "champion",
        "enabled",
        "status",
        "fetched",
        "upserted",
        "counts",
        "duration_seconds",
        "suppliers",
        "shipments",
        "alerts_created",
        "alerts_reassessed",
        "reason",
        "fallback_active",
        "mode",
    }
)


def now_utc() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None, microsecond=0)


def record(
    session: Session,
    *,
    actor: str,
    action: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> AuditEvent:
    safe = {k: v for k, v in (details or {}).items() if k in SAFE_DETAIL_KEYS}
    event = AuditEvent(
        occurred_at=now_utc(),
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=safe,
        request_id=request_id,
    )
    session.add(event)
    session.flush()
    return event
