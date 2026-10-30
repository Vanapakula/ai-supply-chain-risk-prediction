"""Alert queue, review workflow, notes and audit log (FR-014…016, FR-024)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app import schemas, views
from app.api.deps import PAGE_SIZE_MAX, RequestIdDep, SessionDep, UserDep
from app.models import Alert, AlertNote, AuditEvent, RiskAssessment
from app.services import alerts as workflow

router = APIRouter(prefix="/api", tags=["alerts"])
StatusQ = Literal["open", "in_review", "resolved", "dismissed"]
ERRS: dict[int | str, dict[str, Any]] = {
    401: {"model": schemas.ErrorResponse},
    403: {"model": schemas.ErrorResponse},
    404: {"model": schemas.ErrorResponse},
    409: {"model": schemas.ErrorResponse},
    422: {"model": schemas.ErrorResponse},
}


def _get_alert(session: Session, alert_id: int) -> Alert:
    alert = session.get(Alert, alert_id)
    if alert is None:
        raise HTTPException(
            status_code=404, detail="Alert not found.", headers={"X-Error-Code": "alert_not_found"}
        )
    return alert


def _detail(session: Session, alert: Alert, persona: str) -> schemas.AlertDetail:
    ra = session.get(RiskAssessment, alert.assessment_id)
    if ra is None:  # FK guarantees this; guard explicitly rather than with assert
        raise HTTPException(status_code=500, detail="Alert has no assessment.")
    notes = session.scalars(
        select(AlertNote)
        .where(AlertNote.alert_id == alert.id)
        .order_by(AlertNote.created_at, AlertNote.id)
    )
    audit = session.scalars(
        select(AuditEvent)
        .where(AuditEvent.entity_type == "alert", AuditEvent.entity_id == str(alert.id))
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
    )
    return schemas.AlertDetail(
        alert=views.alert_item(alert, views.supplier_names(session)),
        assessment=views.assessment_out(session, ra),
        notes=[schemas.NoteOut.model_validate(n) for n in notes],
        audit=[schemas.AuditEventOut.model_validate(a) for a in audit],
        allowed_transitions=workflow.allowed_transitions(alert, persona),
        allowed_actions=workflow.allowed_actions(persona, alert),
    )


def _raise(err: workflow.WorkflowError) -> HTTPException:
    headers = {"X-Error-Code": err.code}
    if "current_version" in err.extra:
        headers["X-Current-Version"] = str(err.extra["current_version"])
    return HTTPException(status_code=err.status_code, detail=err.detail, headers=headers)


@router.get("/alerts", response_model=schemas.AlertPage, operation_id="listAlerts")
def list_alerts(
    session: SessionDep,
    status: Annotated[list[StatusQ] | None, Query()] = None,
    action: Literal["flag", "escalate", "mitigate", "monitor"] | None = None,
    band: Literal["low", "medium", "high", "critical"] | None = None,
    owner: Literal["planner", "analyst", "risk_manager"] | None = None,
    entity_type: Literal["supplier", "shipment"] | None = None,
    sort: Literal["risk_index", "updated_at", "created_at"] = "risk_index",
    order: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=PAGE_SIZE_MAX)] = 25,
) -> schemas.AlertPage:
    stmt = select(Alert)
    if status:
        stmt = stmt.where(Alert.status.in_(status))
    if action:
        # "action" filters the human choice when set, otherwise the recommendation.
        stmt = stmt.where(
            (Alert.action == action)
            | ((Alert.action.is_(None)) & (Alert.recommended_action == action))
        )
    if band:
        stmt = stmt.where(Alert.band == band)
    if owner:
        stmt = stmt.where(Alert.owner == owner)
    if entity_type:
        stmt = stmt.where(Alert.entity_type == entity_type)
    col = {
        "risk_index": Alert.risk_index,
        "updated_at": Alert.updated_at,
        "created_at": Alert.created_at,
    }[sort]
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    ordered = stmt.order_by(col.desc() if order == "desc" else col.asc(), Alert.id)
    rows = session.scalars(ordered.offset((page - 1) * page_size).limit(page_size))
    names = views.supplier_names(session)
    return schemas.AlertPage(
        items=[views.alert_item(a, names) for a in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/alerts/{alert_id}",
    response_model=schemas.AlertDetail,
    responses=ERRS,
    operation_id="getAlert",
)
def get_alert(alert_id: int, session: SessionDep, user: UserDep) -> schemas.AlertDetail:
    return _detail(session, _get_alert(session, alert_id), user.persona)


@router.patch(
    "/alerts/{alert_id}",
    response_model=schemas.AlertDetail,
    responses=ERRS,
    operation_id="reviewAlert",
)
def review_alert(
    alert_id: int, body: schemas.AlertUpdate, session: SessionDep, user: UserDep, rid: RequestIdDep
) -> schemas.AlertDetail:
    alert = _get_alert(session, alert_id)
    change = workflow.AlertChange(
        version=body.version,
        action=body.action,
        status=body.status,
        owner=body.owner,
        owner_set="owner" in body.model_fields_set,
        note=body.note,
    )
    try:
        workflow.apply_review(session, alert, change, user.persona, rid)
        session.commit()
    except workflow.WorkflowError as err:
        session.rollback()
        raise _raise(err) from err
    except StaleDataError as err:
        session.rollback()
        raise HTTPException(
            409,
            "This alert was changed by someone else. Reload it and apply your change again.",
            headers={"X-Error-Code": "version_conflict"},
        ) from err
    return _detail(session, alert, user.persona)


@router.post(
    "/alerts/{alert_id}/notes",
    response_model=schemas.NoteOut,
    status_code=201,
    responses=ERRS,
    operation_id="addAlertNote",
)
def add_note(
    alert_id: int, body: schemas.NoteCreate, session: SessionDep, user: UserDep, rid: RequestIdDep
) -> schemas.NoteOut:
    alert = _get_alert(session, alert_id)
    try:
        note = workflow.add_note(session, alert, body.body, user.persona, rid)
        session.commit()
    except workflow.WorkflowError as err:
        session.rollback()
        raise _raise(err) from err
    except StaleDataError as err:
        session.rollback()
        raise HTTPException(
            409,
            "This alert was changed by someone else. Reload it and try again.",
            headers={"X-Error-Code": "version_conflict"},
        ) from err
    return schemas.NoteOut.model_validate(note)


@router.get("/audit", response_model=schemas.AuditPage, operation_id="listAuditEvents")
def list_audit(
    session: SessionDep,
    entity_type: Annotated[str | None, Query(max_length=20)] = None,
    entity_id: Annotated[str | None, Query(max_length=64)] = None,
    actor: Annotated[str | None, Query(max_length=20)] = None,
    action_prefix: Annotated[str | None, Query(max_length=40)] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=PAGE_SIZE_MAX)] = 25,
) -> schemas.AuditPage:
    stmt = select(AuditEvent)
    if entity_type:
        stmt = stmt.where(AuditEvent.entity_type == entity_type)
    if entity_id:
        stmt = stmt.where(AuditEvent.entity_id == entity_id)
    if actor:
        stmt = stmt.where(AuditEvent.actor == actor)
    if action_prefix:
        stmt = stmt.where(AuditEvent.action.startswith(action_prefix, autoescape=True))
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = session.scalars(
        stmt.order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return schemas.AuditPage(
        items=[schemas.AuditEventOut.model_validate(a) for a in rows],
        total=total,
        page=page,
        page_size=page_size,
    )
