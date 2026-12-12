"""Signals status/refresh, model evaluation, CSV imports and demo admin (FR-008, 011, 017…019)."""

from __future__ import annotations

import json
from typing import Annotated, Any, Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, Request, UploadFile
from fastapi.responses import PlainTextResponse, Response

from app import schemas, views
from app.api.deps import RequestIdDep, SessionDep, SettingsDep, UserDep
from app.config import get_settings
from app.constants import Persona
from app.ml.registry import ModelNotAvailableError, report_path
from app.models import ImportBatch
from app.security import require_roles
from app.services import csv_import, demo
from app.services.scoring import rescore_all
from app.services.signals import service as signals

router = APIRouter(prefix="/api", tags=["data"])
ERRS: dict[int | str, dict[str, Any]] = {
    code: {"model": schemas.ErrorResponse} for code in (401, 403, 404, 413, 415, 422, 500, 503)
}
_need_import = require_roles(Persona.ANALYST, Persona.DEMO_ADMIN)
_need_admin = require_roles(Persona.DEMO_ADMIN)
_need_persona = require_roles(*[p.value for p in Persona])


@router.get("/signals/status", response_model=schemas.SignalStatus, operation_id="getSignalStatus")
def signal_status(session: SessionDep, settings: SettingsDep) -> schemas.SignalStatus:
    return schemas.SignalStatus(**signals.status_dict(session, settings))


@router.post(
    "/signals/refresh",
    response_model=schemas.SignalRefreshResult,
    responses=ERRS,
    operation_id="refreshSignals",
)
def refresh_signals(
    session: SessionDep, settings: SettingsDep, user: UserDep, rid: RequestIdDep
) -> schemas.SignalRefreshResult:
    _need_persona(user)
    fetched, upserted = signals.refresh(session, settings, actor=user.persona, request_id=rid)
    session.commit()
    return schemas.SignalRefreshResult(
        status=schemas.SignalStatus(**signals.status_dict(session, settings)),
        fetched=fetched,
        upserted=upserted,
    )


@router.post(
    "/admin/signals/outage",
    response_model=schemas.SignalStatus,
    responses=ERRS,
    operation_id="setSignalOutage",
)
def set_outage(
    body: schemas.OutageToggle,
    session: SessionDep,
    settings: SettingsDep,
    user: UserDep,
    rid: RequestIdDep,
) -> schemas.SignalStatus:
    _need_admin(user)
    signals.set_outage(session, body.enabled, actor=user.persona, request_id=rid)
    session.commit()
    return schemas.SignalStatus(**signals.status_dict(session, settings))


@router.get(
    "/model/current",
    response_model=schemas.ModelSummary,
    responses=ERRS,
    operation_id="getCurrentModel",
)
def current_model(session: SessionDep) -> schemas.ModelSummary:
    summary = views.model_summary(session)
    if summary is None:
        raise HTTPException(
            404,
            "No trained model. Run a demo reset.",
            headers={"X-Error-Code": "model_not_trained"},
        )
    return summary


@router.get(
    "/model/evaluation",
    response_model=schemas.ModelReport,
    responses=ERRS,
    operation_id="getModelEvaluation",
)
def model_evaluation(session: SessionDep, settings: SettingsDep) -> schemas.ModelReport:
    path = report_path(settings)
    active = views.model_summary(session)
    if active is None or not path.is_file():
        raise HTTPException(
            404,
            "Evaluation not available — run training.",
            headers={"X-Error-Code": "evaluation_not_available"},
        )
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise HTTPException(
            404,
            "Evaluation report unreadable — run training.",
            headers={"X-Error-Code": "evaluation_not_available"},
        ) from exc
    if not isinstance(report, dict) or report.get("model_version") != active.version:
        raise HTTPException(
            404,
            "Evaluation report does not match the active model.",
            headers={"X-Error-Code": "evaluation_not_available"},
        )
    return schemas.ModelReport(**report)


def _import_result(batch: ImportBatch) -> schemas.ImportResult:
    errors = batch.errors[: csv_import.MAX_RETURNED_ERRORS]
    return schemas.ImportResult(
        batch_id=batch.id,
        filename=batch.filename,
        dry_run=batch.dry_run,
        status=batch.status,
        total_rows=batch.total_rows,
        accepted_rows=batch.accepted_rows,
        rejected_rows=batch.rejected_rows,
        errors=[schemas.RowErrorOut(**e) for e in errors],
        errors_truncated=len(batch.errors) > len(errors),
        rescored=batch.rescored,
    )


@router.get(
    "/imports/template.csv", response_class=PlainTextResponse, operation_id="getImportTemplate"
)
def import_template() -> Response:
    return _sample_response("template")


@router.get(
    "/imports/samples/{name}",
    response_class=PlainTextResponse,
    responses=ERRS,
    operation_id="getImportSample",
)
def import_sample(name: Literal["valid", "malformed"]) -> Response:
    return _sample_response(name)


def _sample_response(name: str) -> Response:
    filename = csv_import.SAMPLE_FILES[name]
    content = (csv_import.SAMPLES_DIR / filename).read_text(encoding="utf-8")
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/imports/shipments",
    response_model=schemas.ImportResult,
    responses=ERRS,
    operation_id="importShipments",
)
def import_shipments(
    request: Request,
    session: SessionDep,
    settings: SettingsDep,
    user: UserDep,
    rid: RequestIdDep,
    file: Annotated[UploadFile, File(description="CSV file of synthetic shipments")],
    confirm_synthetic: Annotated[str, Form()] = "false",
    dry_run: Annotated[bool, Query()] = False,
) -> schemas.ImportResult:
    _need_import(user)
    if confirm_synthetic.lower() != "true":
        raise HTTPException(
            422,
            "Confirm that the file contains only synthetic or non-confidential data.",
            headers={"X-Error-Code": "confirmation_required"},
        )
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > settings.max_upload_bytes + 65_536:
        raise HTTPException(413, "Upload too large.", headers={"X-Error-Code": "file_too_large"})
    raw = file.file.read(settings.max_upload_bytes + 1)
    try:
        batch = csv_import.import_shipments(
            session,
            settings,
            raw=raw,
            filename=file.filename,
            dry_run=dry_run,
            actor=user.persona,
            request_id=rid,
        )
        if batch.accepted_rows and not dry_run:
            try:
                rescore_all(session, settings, actor=user.persona, request_id=rid)
                batch.rescored = True
            except ModelNotAvailableError:
                batch.rescored = False
    except csv_import.ImportFileError as err:
        session.rollback()
        raise HTTPException(
            err.status_code, err.detail, headers={"X-Error-Code": err.code}
        ) from err
    session.commit()
    return _import_result(batch)


@router.get(
    "/imports/{batch_id}",
    response_model=schemas.ImportResult,
    responses=ERRS,
    operation_id="getImportBatch",
)
def get_import(batch_id: str, session: SessionDep) -> schemas.ImportResult:
    batch = session.get(ImportBatch, batch_id)
    if batch is None:
        raise HTTPException(
            404, "Import batch not found.", headers={"X-Error-Code": "import_not_found"}
        )
    return _import_result(batch)


@router.get(
    "/imports/{batch_id}/errors.csv",
    response_class=PlainTextResponse,
    responses=ERRS,
    operation_id="getImportErrorsCsv",
)
def get_import_errors(batch_id: str, session: SessionDep) -> Response:
    batch = session.get(ImportBatch, batch_id)
    if batch is None:
        raise HTTPException(
            404, "Import batch not found.", headers={"X-Error-Code": "import_not_found"}
        )
    return Response(
        content=csv_import.errors_csv(batch),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="import-{batch.id[:8]}-errors.csv"'},
    )


@router.post(
    "/admin/reset", response_model=schemas.ResetResult, responses=ERRS, operation_id="resetDemo"
)
def reset(session: SessionDep, user: UserDep, rid: RequestIdDep) -> schemas.ResetResult:
    _need_admin(user)
    try:  # always resets to the synthetic seed with the base as-of date, whatever pack is loaded
        result = demo.reset_demo(session, get_settings(), actor=user.persona, request_id=rid)
    except Exception as exc:
        session.rollback()
        raise HTTPException(
            500,
            "Reset failed; the previous data was kept.",
            headers={"X-Error-Code": "reset_failed"},
        ) from exc
    session.commit()
    return schemas.ResetResult(**result.__dict__)
