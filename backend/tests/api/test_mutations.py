"""T-API-008…013, 016, 018, 020, 022 and T-SEC-005/006/009 — workflow, audit, imports, admin, schema."""

from __future__ import annotations

from pathlib import Path

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.ml import registry
from app.models import Alert, AuditEvent, Shipment
from app.services.scoring import rescore_all
from tests.conftest import PERSONA_HEADERS as H

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _top_supplier_alert(client: TestClient) -> dict:
    items = client.get("/api/alerts", params={"entity_type": "supplier", "page_size": 1}).json()[
        "items"
    ]
    return items[0]


def _audit_count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(AuditEvent)) or 0


def test_t_api_008_scoring_without_model_is_503(
    client: TestClient, db: Session, settings: Settings
) -> None:
    (settings.artifacts_path / "model.joblib").unlink()
    registry.clear_cache()
    with pytest.raises(registry.ModelNotAvailableError):
        rescore_all(db, settings)
    r = client.post(
        "/api/imports/shipments",
        headers=H["analyst"],
        files={"file": ("v.csv", (SAMPLES / "shipments_valid_sample.csv").read_bytes())},
        data={"confirm_synthetic": "true"},
    )
    assert r.status_code == 200 and r.json()["rescored"] is False


def test_t_api_009_rescoring_is_idempotent_and_keeps_human_choices(
    db: Session, settings: Settings
) -> None:
    alert = db.scalars(select(Alert).where(Alert.entity_id == "SUP-007")).one()
    alert.action, alert.status, alert.owner = "escalate", "in_review", "risk_manager"
    db.flush()
    before = db.scalar(select(func.count()).select_from(Alert))
    s1 = rescore_all(db, settings)
    s2 = rescore_all(db, settings)
    assert s1.alerts_created == 0 and s2.alerts_created == 0
    assert db.scalar(select(func.count()).select_from(Alert)) == before
    db.refresh(alert)
    assert (alert.action, alert.status, alert.owner) == ("escalate", "in_review", "risk_manager")


def test_t_api_010_review_happy_path_and_errors(client: TestClient) -> None:
    a = _top_supplier_alert(client)
    url, v = f"/api/alerts/{a['id']}", a["version"]
    assert client.patch(url, json={"version": v, "action": "flag"}).status_code == 403  # viewer
    assert (
        client.patch(url, headers={"X-Demo-User": "intruder"}, json={"version": v}).status_code
        == 401
    )
    assert (
        client.patch(
            url, headers=H["demo_admin"], json={"version": v, "action": "flag"}
        ).status_code
        == 403
    )
    r = client.patch(
        url,
        headers=H["planner"],
        json={
            "version": v,
            "action": "escalate",
            "owner": "risk_manager",
            "status": "in_review",
            "note": "Port congestion + reefer excursion.",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["alert"]["action"] == "escalate" and body["alert"]["version"] == v + 1
    stale = client.patch(url, headers=H["planner"], json={"version": v, "status": "open"})
    assert stale.status_code == 409 and stale.json()["current_version"] == v + 1
    assert (
        client.patch(
            url, headers=H["analyst"], json={"version": v + 1, "status": "resolved"}
        ).status_code
        == 403
    )
    no_note = client.patch(
        url, headers=H["risk_manager"], json={"version": v + 1, "action": "mitigate"}
    )
    assert no_note.status_code == 422 and no_note.json()["code"] == "note_required"
    ok = client.patch(
        url,
        headers=H["risk_manager"],
        json={
            "version": v + 1,
            "action": "mitigate",
            "status": "resolved",
            "note": "Plan recorded: contact supplier, review alternates.",
        },
    )
    assert ok.status_code == 200 and ok.json()["alert"]["status"] == "resolved"
    assert (
        client.patch(
            url, headers=H["risk_manager"], json={"version": v + 2, "status": "in_review"}
        ).status_code
        == 422
    )
    assert (
        client.patch(url, headers=H["planner"], json={"version": v + 2, "evil": 1}).status_code
        == 422
    )
    assert (
        client.patch("/api/alerts/999999", headers=H["planner"], json={"version": 1}).status_code
        == 404
    )


def test_t_api_011_notes(client: TestClient) -> None:
    a = _top_supplier_alert(client)
    url = f"/api/alerts/{a['id']}/notes"
    assert client.post(url, json={"body": "hi"}).status_code == 403
    assert client.post(url, headers=H["analyst"], json={"body": ""}).status_code == 422
    for text in ("First note", "Second note"):
        assert client.post(url, headers=H["analyst"], json={"body": text}).status_code == 201
    notes = client.get(f"/api/alerts/{a['id']}").json()["notes"]
    assert [n["body"] for n in notes] == ["First note", "Second note"]


def test_t_api_012_each_mutation_writes_one_audit_event(client: TestClient, db: Session) -> None:
    a = _top_supplier_alert(client)
    cases = [
        (
            "patch",
            f"/api/alerts/{a['id']}",
            H["planner"],
            {"json": {"version": a["version"], "status": "in_review"}},
            "alert.updated",
        ),
        (
            "post",
            f"/api/alerts/{a['id']}/notes",
            H["analyst"],
            {"json": {"body": "note"}},
            "alert.note_added",
        ),
        ("post", "/api/signals/refresh", H["analyst"], {}, "signals.refreshed"),
        (
            "post",
            "/api/admin/signals/outage",
            H["demo_admin"],
            {"json": {"enabled": False}},
            "signals.outage_toggled",
        ),
        (
            "post",
            "/api/imports/shipments?dry_run=true",
            H["analyst"],
            {
                "files": {
                    "file": ("m.csv", (SAMPLES / "shipments_malformed_sample.csv").read_bytes())
                },
                "data": {"confirm_synthetic": "true"},
            },
            "import.completed",
        ),
    ]
    for method, url, headers, kwargs, action in cases:
        before = _audit_count(db)
        r = getattr(client, method)(url, headers=headers, **kwargs)
        assert r.status_code == 200 or r.status_code == 201, (url, r.text)
        db.expire_all()
        new = db.scalars(
            select(AuditEvent).order_by(AuditEvent.id.desc()).limit(_audit_count(db) - before)
        ).all()
        assert [e.action for e in new] == [action], url
        assert new[0].actor == headers["X-Demo-User"]
        assert "IMP-M-0001" not in str(new[0].details)  # no raw CSV content


def test_t_api_013_audit_is_append_only(client: TestClient) -> None:
    for method in ("put", "patch", "delete"):
        assert getattr(client, method)("/api/audit").status_code == 405
    page = client.get("/api/audit", params={"action_prefix": "demo.", "page_size": 5}).json()
    assert page["items"] and all(i["action"].startswith("demo.") for i in page["items"])


def test_t_api_016_outage_toggle(client: TestClient) -> None:
    assert (
        client.post(
            "/api/admin/signals/outage", headers=H["analyst"], json={"enabled": True}
        ).status_code
        == 403
    )
    st = client.post(
        "/api/admin/signals/outage", headers=H["demo_admin"], json={"enabled": True}
    ).json()
    assert st["status"] == "degraded" and st["fallback_active"] and st["simulated_outage"]
    ref = client.post("/api/signals/refresh", headers=H["planner"]).json()
    assert ref["fetched"] > 0 and ref["status"]["status"] == "degraded"
    assert client.get("/api/suppliers/SUP-007").status_code == 200  # app keeps working
    st = client.post(
        "/api/admin/signals/outage", headers=H["demo_admin"], json={"enabled": False}
    ).json()
    assert st["status"] == "healthy"
    assert client.post("/api/signals/refresh").status_code == 403  # viewer


def _upload(
    client: TestClient,
    name: str,
    persona: str = "analyst",
    confirm: str = "true",
    dry_run: bool = False,
    content: bytes | None = None,
) -> object:
    data = content if content is not None else (SAMPLES / name).read_bytes()
    return client.post(
        f"/api/imports/shipments?dry_run={str(dry_run).lower()}",
        headers=H[persona],
        files={"file": (name, data, "text/csv")},
        data={"confirm_synthetic": confirm},
    )


def test_t_api_018_imports(client: TestClient, db: Session) -> None:
    assert _upload(client, "shipments_valid_sample.csv", confirm="false").status_code == 422
    assert _upload(client, "shipments_valid_sample.csv", persona="planner").status_code == 403
    dry = _upload(client, "shipments_valid_sample.csv", dry_run=True).json()
    assert dry["accepted_rows"] == 5 and db.get(Shipment, "IMP-V-0001") is None
    ok = _upload(client, "shipments_valid_sample.csv").json()
    assert ok["accepted_rows"] == 5 and ok["rejected_rows"] == 0 and ok["rescored"] is True
    db.expire_all()
    imported = db.get(Shipment, "IMP-V-0001")
    assert (
        imported is not None
        and imported.source == "csv_import"
        and imported.import_batch_id == ok["batch_id"]
    )
    assert client.get("/api/shipments/IMP-V-0001").json()["assessment"] is not None
    bad = _upload(client, "shipments_malformed_sample.csv").json()
    assert (bad["accepted_rows"], bad["rejected_rows"]) == (1, 6)
    assert {e["column"] for e in bad["errors"]} >= {
        "supplier_id",
        "origin_region",
        "expected_date",
        "order_date",
        "quantity",
    }
    csv_text = client.get(f"/api/imports/{bad['batch_id']}/errors.csv").text
    assert "'=1+2" in csv_text and "\n5,shipment_id,=1+2" not in csv_text
    assert client.get(f"/api/imports/{bad['batch_id']}").json()["batch_id"] == bad["batch_id"]
    assert client.get("/api/imports/unknown").status_code == 404


def test_t_sec_007_upload_limits(client: TestClient, settings: Settings) -> None:
    assert _upload(client, "x.txt", content=b"a,b\n1,2\n").status_code == 415
    big = b"shipment_id\n" + b"A" * (settings.max_upload_bytes + 10)
    assert _upload(client, "big.csv", content=big).status_code == 413
    header = (SAMPLES / "shipments_template.csv").read_text().splitlines()[0]
    assert (
        _upload(client, "empty.csv", content=(header + "\n").encode()).json()["code"]
        == "empty_file"
    )
    many = (header + "\n" + "\n".join(["X"] * (settings.max_upload_rows + 1))).encode()
    assert _upload(client, "many.csv", content=many).json()["code"] == "too_many_rows"


def test_t_api_020_reset(client: TestClient) -> None:
    assert client.post("/api/admin/reset", headers=H["planner"]).status_code == 403
    first = client.post("/api/admin/reset", headers=H["demo_admin"])
    assert first.status_code == 200 and first.json()["suppliers"] == 40
    dash1 = client.get("/api/dashboard/summary").json()
    second = client.post("/api/admin/reset", headers=H["demo_admin"]).json()
    dash2 = client.get("/api/dashboard/summary").json()
    assert first.json()["model_version"] == second["model_version"]
    strip = lambda d: {k: v for k, v in d.items() if k not in ("recent_alerts", "model")}  # noqa: E731
    assert strip(dash1) == strip(dash2)


def test_t_api_022_constraints_enforced(db: Session) -> None:
    for stmt in (
        "UPDATE suppliers SET tier = 4 WHERE id = 'SUP-001'",
        "UPDATE external_events SET severity = 6 WHERE id = 'EVT-0001'",
        "UPDATE risk_assessments SET probability = 1.2 WHERE id = (SELECT min(id) FROM risk_assessments)",
        "UPDATE shipments SET expected_date = '2000-01-01' WHERE id = 'SHP-00001'",
    ):
        with pytest.raises(sa.exc.IntegrityError):
            db.execute(sa.text(stmt))
        db.rollback()


def test_t_sec_005_security_headers(client: TestClient) -> None:
    r = client.get("/api/health")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["x-frame-options"] == "DENY" and r.headers["referrer-policy"] == "no-referrer"
    assert r.headers["x-request-id"]


def test_t_sec_006_cors(client: TestClient) -> None:
    ok = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    evil = client.get("/api/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in evil.headers


def test_t_sec_009_errors_have_no_stack_traces(client: TestClient) -> None:
    for r in (
        client.get("/api/suppliers/x"),
        client.get("/api/suppliers?page_size=0"),
        client.patch("/api/alerts/1", headers=H["planner"], json={"version": "x"}),
    ):
        assert "Traceback" not in r.text and set(r.json()) >= {"detail", "code", "request_id"}
