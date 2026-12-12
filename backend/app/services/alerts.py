"""Human review workflow for alerts (FR-015, PRD §12, TSD §6 alert transitions)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants import AlertStatus, Band, Persona, ReviewAction
from app.models import Alert, AlertNote
from app.services import audit

REVIEWERS = frozenset({Persona.PLANNER, Persona.ANALYST, Persona.RISK_MANAGER})
MITIGATE_ROLES = frozenset({Persona.PLANNER, Persona.RISK_MANAGER})
ACTIVE = frozenset({AlertStatus.OPEN, AlertStatus.IN_REVIEW})
CLOSED = frozenset({AlertStatus.RESOLVED, AlertStatus.DISMISSED})
BASE_TRANSITIONS: dict[str, set[str]] = {
    AlertStatus.OPEN: {AlertStatus.IN_REVIEW, AlertStatus.RESOLVED, AlertStatus.DISMISSED},
    AlertStatus.IN_REVIEW: {AlertStatus.OPEN, AlertStatus.RESOLVED, AlertStatus.DISMISSED},
    AlertStatus.RESOLVED: {AlertStatus.OPEN},
    AlertStatus.DISMISSED: {AlertStatus.OPEN},
}


class WorkflowError(Exception):
    def __init__(self, status_code: int, code: str, detail: str, **extra: Any) -> None:
        super().__init__(detail)
        self.status_code, self.code, self.detail, self.extra = status_code, code, detail, extra


def allowed_actions(persona: str, alert: Alert | None = None) -> list[str]:
    """Actions this persona may set. Closed alerts and escalated alerts are the risk manager's."""
    if persona not in REVIEWERS:
        return []
    if (
        alert is not None
        and persona != Persona.RISK_MANAGER
        and (alert.status in CLOSED or alert.action == ReviewAction.ESCALATE)
    ):
        return []
    return [
        a.value for a in ReviewAction if a != ReviewAction.MITIGATE or persona in MITIGATE_ROLES
    ]


def closing_allowed(effective_action: str | None, persona: str) -> bool:
    """Only a risk manager resolves or dismisses an alert whose (new or old) action is escalate."""
    return effective_action != ReviewAction.ESCALATE or persona == Persona.RISK_MANAGER


def allowed_transitions(alert: Alert, persona: str) -> list[str]:
    if persona not in REVIEWERS:
        return []
    out = []
    for target in sorted(BASE_TRANSITIONS[alert.status]):
        if alert.status in CLOSED and persona != Persona.RISK_MANAGER:
            continue  # only a risk manager reopens
        if target in CLOSED and not closing_allowed(alert.action, persona):
            continue  # escalated alerts are closed by the risk manager
        out.append(target)
    return out


@dataclass
class AlertChange:
    version: int
    action: str | None = None
    status: str | None = None
    owner: str | None = None
    owner_set: bool = False
    note: str | None = None


def apply_review(
    session: Session, alert: Alert, change: AlertChange, persona: str, request_id: str | None
) -> Alert:
    if persona not in REVIEWERS:
        raise WorkflowError(
            403, "forbidden", "Only planners, analysts and risk managers review alerts."
        )
    if change.version != alert.version:
        raise WorkflowError(
            409,
            "version_conflict",
            "This alert was changed by someone else. Reload it and apply your change again.",
            current_version=alert.version,
        )
    note = (change.note or "").strip() or None
    changes: dict[str, list[Any]] = {}
    effective_action = change.action if change.action is not None else alert.action
    if change.action is not None and change.action != alert.action:
        if change.action not in allowed_actions(persona, alert):
            raise WorkflowError(
                403, "forbidden", f"Your role cannot set the action '{change.action}'."
            )
        if change.action == ReviewAction.MITIGATE and note is None:
            raise WorkflowError(
                422,
                "note_required",
                "Describe the mitigation plan in a note. The system only records it.",
            )
        changes["action"] = [alert.action, change.action]
    if change.status is not None and change.status != alert.status:
        if change.status not in BASE_TRANSITIONS[alert.status]:
            raise WorkflowError(
                422,
                "invalid_transition",
                f"Cannot move an alert from {alert.status} to {change.status}.",
            )
        if change.status not in allowed_transitions(alert, persona) or (
            change.status in CLOSED and not closing_allowed(effective_action, persona)
        ):
            raise WorkflowError(403, "forbidden", "Your role cannot make this status change.")
        if change.status in ACTIVE and alert.status in CLOSED:
            other = session.scalars(
                select(Alert).where(
                    Alert.entity_type == alert.entity_type,
                    Alert.entity_id == alert.entity_id,
                    Alert.status.in_(tuple(ACTIVE)),
                    Alert.id != alert.id,
                )
            ).first()
            if other is not None:
                raise WorkflowError(
                    409,
                    "active_alert_exists",
                    f"Alert {other.id} is already open for this entity; review that one instead.",
                )
        if (
            change.status == AlertStatus.DISMISSED
            and alert.band in {Band.HIGH, Band.CRITICAL}
            and note is None
        ):
            raise WorkflowError(
                422, "note_required", "Explain why a high or critical alert is dismissed."
            )
        changes["status"] = [alert.status, change.status]
    if change.owner_set and change.owner != alert.owner:
        changes["owner"] = [alert.owner, change.owner]  # values are restricted by the schema
    if not changes and note is None:
        raise WorkflowError(422, "no_changes", "Nothing to update.")

    now = audit.now_utc()
    if changes:
        for field, (_before, after) in changes.items():
            setattr(alert, field, after)
        alert.version += 1
        alert.updated_at = now
        audit.record(
            session,
            actor=persona,
            action="alert.updated",
            entity_type="alert",
            entity_id=str(alert.id),
            details={"changes": changes, "recommended_action": alert.recommended_action},
            request_id=request_id,
        )
    if note is not None:
        add_note(session, alert, note, persona, request_id, bump=not changes)
    session.flush()
    return alert


def add_note(
    session: Session,
    alert: Alert,
    body: str,
    persona: str,
    request_id: str | None,
    bump: bool = True,
) -> AlertNote:
    if persona not in REVIEWERS:
        raise WorkflowError(
            403, "forbidden", "Only planners, analysts and risk managers add notes."
        )
    body = body.strip()
    if not 1 <= len(body) <= 2000:
        raise WorkflowError(422, "invalid_note", "A note must be 1–2000 characters.")
    note = AlertNote(alert_id=alert.id, author=persona, body=body, created_at=audit.now_utc())
    session.add(note)
    session.flush()
    if bump:
        alert.version += 1
        alert.updated_at = note.created_at
    audit.record(
        session,
        actor=persona,
        action="alert.note_added",
        entity_type="alert",
        entity_id=str(alert.id),
        details={"note_id": note.id},
        request_id=request_id,
    )
    return note
