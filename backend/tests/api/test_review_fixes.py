"""Regression tests for the 2026-10-29 code-review findings (see docs/BLOCKERS.md D-08…)."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import db as db_module
from app.config import Settings
from app.ml import registry
from app.models import Alert, ModelVersion
from app.services.scoring import rescore_all
from tests.conftest import PERSONA_HEADERS as H

SAMPLES = Path(__file__).resolve().parents[2] / "data" / "samples"


def _alert(client: TestClient, **params: str) -> dict:
    return client.get("/api/alerts", params={"page_size": 1, **params}).json()["items"][0]


def test_h1_cannot_escalate_and_close_in_one_save(client: TestClient) -> None:
    a = _alert(client, entity_type="supplier")
    url = f"/api/alerts/{a['id']}"
    r = client.patch(
        url,
        headers=H["analyst"],
        json={"version": a["version"], "action": "escalate", "status": "resolved"},
    )
    assert r.status_code == 403
    r = client.patch(
        url, headers=H["analyst"], json={"version": a["version"], "action": "escalate"}
    )
    assert r.status_code == 200
    v = r.json()["alert"]["version"]
    # once escalated, non-risk-managers may not change the action away from escalate nor close it
    assert (
        client.patch(url, headers=H["planner"], json={"version": v, "action": "flag"}).status_code
        == 403
    )
    assert (
        client.patch(
            url, headers=H["planner"], json={"version": v, "status": "dismissed", "note": "x"}
        ).status_code
        == 403
    )
    assert (
        r.json()["allowed_actions"] == []
        or client.get(url, headers=H["planner"]).json()["allowed_actions"] == []
    )
    ok = client.patch(url, headers=H["risk_manager"], json={"version": v, "status": "resolved"})
    assert ok.status_code == 200
    # closed alerts: no action changes for non-risk-managers
    assert client.get(url, headers=H["analyst"]).json()["allowed_actions"] == []


def test_h2_optimistic_lock_is_enforced_in_the_database(
    client: TestClient, settings: Settings
) -> None:
    a = _alert(client, entity_type="supplier")
    factory = db_module.get_session_factory()
    s1, s2 = factory(), factory()
    a1, a2 = s1.get(Alert, a["id"]), s2.get(Alert, a["id"])
    assert a1 is not None and a2 is not None and a1.version == a2.version
    a1.status, a1.version = "in_review", a1.version + 1
    s1.commit()
    a2.owner, a2.version = "planner", a2.version + 1
    try:
        from sqlalchemy.orm.exc import StaleDataError

        try:
            s2.commit()
            raised = False
        except StaleDataError:
            raised = True
            s2.rollback()
        assert raised, "second writer must get StaleDataError"
    finally:
        s1.close()
        s2.close()
    assert client.get(f"/api/alerts/{a['id']}").json()["alert"]["status"] == "in_review"


def test_m1_reopen_when_another_alert_is_active_gives_409(
    client: TestClient, db: Session, settings: Settings
) -> None:
    a = _alert(client, entity_type="supplier")
    url = f"/api/alerts/{a['id']}"
    r = client.patch(
        url, headers=H["risk_manager"], json={"version": a["version"], "status": "resolved"}
    )
    assert r.status_code == 200
    rescore_all(db, settings)  # creates a new open alert for the same entity
    db.commit()
    newer = db.scalars(
        select(Alert).where(Alert.entity_id == a["entity_id"], Alert.status == "open")
    ).first()
    assert newer is not None and newer.id != a["id"]
    r = client.patch(
        url,
        headers=H["risk_manager"],
        json={"version": r.json()["alert"]["version"], "status": "open"},
    )
    assert r.status_code == 409 and r.json()["code"] == "active_alert_exists"


def test_m5_tampered_artifact_is_refused(client: TestClient, settings: Settings) -> None:
    path = settings.artifacts_path / "model.joblib"
    path.write_bytes(path.read_bytes() + b"\x00")
    registry.clear_cache()
    r = client.get("/api/ready")
    assert r.status_code == 503 and r.json()["checks"] == {
        "database": True,
        "model": False,
        "signals": True,
    }


def test_m7_threshold_mismatch_is_refused(
    client: TestClient, db: Session, settings: Settings
) -> None:
    mv = db.scalars(select(ModelVersion).where(ModelVersion.is_active.is_(True))).one()
    assert mv.metadata_json["delay_threshold_days"] == settings.delay_threshold_days
    mv.metadata_json = {**mv.metadata_json, "delay_threshold_days": 9}
    db.commit()
    registry.clear_cache()
    assert client.get("/api/ready").json()["checks"]["model"] is False


def test_m2_request_id_and_headers_on_500(
    client: TestClient, settings: Settings, monkeypatch
) -> None:
    from app.api import system

    def boom(*_a, **_k):
        raise RuntimeError("synthetic failure")

    monkeypatch.setattr(system.views, "supplier_items", boom)
    r = client.get("/api/dashboard/summary", headers={"X-Request-ID": "trace-500"})
    assert r.status_code == 500
    body = r.json()
    assert body["code"] == "internal_error" and body["request_id"] == "trace-500"
    assert r.headers["x-request-id"] == "trace-500" and "content-security-policy" in r.headers
    assert "synthetic failure" not in r.text


def test_m4_routing_errors_use_the_envelope(client: TestClient) -> None:
    r = client.delete("/api/alerts/1")
    assert r.status_code == 405
    assert r.json()["code"] == "method_not_allowed" and r.json()["request_id"]
    r = client.get("/api/no-such-route")
    assert r.status_code == 404 and r.json()["code"] == "not_found"
    r = client.post("/api/no-such-route")  # the SPA catch-all exists for GET/HEAD only
    assert r.status_code == 405 and r.json()["code"] == "method_not_allowed"


def test_l6_health_needs_no_persona_and_viewer_is_accepted(client: TestClient) -> None:
    assert client.get("/api/health", headers={"X-Demo-User": "nobody"}).status_code == 200
    assert client.get("/api/ready", headers={"X-Demo-User": "nobody"}).status_code == 200
    assert client.get("/api/meta", headers={"X-Demo-User": "viewer"}).status_code == 200
    assert client.get("/api/meta", headers={"X-Demo-User": "nobody"}).status_code == 401


def test_l1_malformed_csv_is_422_not_500(client: TestClient) -> None:
    header = (SAMPLES / "shipments_template.csv").read_text().splitlines()[0]
    body = (header + "\n" + '"' + "A" * 200_000 + "\n").encode()
    r = client.post(
        "/api/imports/shipments",
        headers=H["analyst"],
        files={"file": ("m.csv", body, "text/csv")},
        data={"confirm_synthetic": "true"},
    )
    assert r.status_code == 422 and r.json()["code"] == "malformed_csv"


def test_m2_import_counts_add_up_beyond_the_error_cap(
    client: TestClient, settings: Settings
) -> None:
    header = (SAMPLES / "shipments_template.csv").read_text().splitlines()[0]
    bad = ",".join(
        [
            "BAD-ROW",
            "SUP-999",
            "XX",
            "d",
            "c",
            "boat",
            "x",
            "y",
            "",
            "nope",
            "-1",
            "maybe",
            "synthetic",
        ]
    )
    body = (header + "\n" + "\n".join([bad] * 1500)).encode()
    r = client.post(
        "/api/imports/shipments?dry_run=true",
        headers=H["analyst"],
        files={"file": ("m.csv", body, "text/csv")},
        data={"confirm_synthetic": "true"},
    )
    j = r.json()
    assert (
        r.status_code == 200
        and j["total_rows"] == 1500
        and j["rejected_rows"] == 1500
        and j["accepted_rows"] == 0
    )
    assert j["errors_truncated"] is True


def test_l3_corrupt_evaluation_report_is_404(client: TestClient, settings: Settings) -> None:
    (settings.artifacts_path / "evaluation_report.json").write_text("{not json")
    r = client.get("/api/model/evaluation")
    assert r.status_code == 404 and r.json()["code"] == "evaluation_not_available"


def test_dashboard_counts_human_decision_first(client: TestClient) -> None:
    a = _alert(client, entity_type="supplier")
    before = client.get("/api/dashboard/summary").json()["open_alerts_by_action"]
    client.patch(
        f"/api/alerts/{a['id']}",
        headers=H["planner"],
        json={"version": a["version"], "action": "flag"},
    )
    after = client.get("/api/dashboard/summary").json()["open_alerts_by_action"]
    assert after.get("flag", 0) == before.get("flag", 0) + 1
    listed = client.get(
        "/api/alerts", params={"action": "flag", "status": ["open", "in_review"], "page_size": 100}
    ).json()["total"]
    assert listed == after["flag"]


def test_meta_reports_active_dataset(client: TestClient) -> None:
    meta = client.get("/api/meta").json()
    assert meta["data_mode"] == "synthetic" and meta["dataset"]["is_synthetic"] is True
    assert meta["dataset"]["counts"]["suppliers"] == 40
    report = json.loads(json.dumps(client.get("/api/model/evaluation").json()))
    assert set(report["models"]["champion_calibrated"]) >= {
        "pr_auc",
        "brier",
        "confusion_matrix",
        "role",
    }
