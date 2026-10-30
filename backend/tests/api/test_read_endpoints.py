"""T-API-001…007, 014…017, 019, 021, 023 — read endpoints, scoring invariants, offline mode."""

from __future__ import annotations

import socket
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Alert, RiskAssessment, Shipment, Supplier


def test_t_api_001_health_and_ready(client: TestClient) -> None:
    assert client.get("/api/health").json()["status"] == "ok"
    r = client.get("/api/ready")
    assert r.status_code == 200 and r.json()["checks"] == {
        "database": True,
        "model": True,
        "signals": True,
    }


def test_t_api_001_ready_503_without_model(client: TestClient, settings: Settings) -> None:
    (settings.artifacts_path / "model.joblib").unlink()
    r = client.get("/api/ready")
    assert r.status_code == 503 and r.json()["checks"]["model"] is False


def test_t_api_002_meta(client: TestClient) -> None:
    body = client.get("/api/meta").json()
    assert body["data_mode"] == "synthetic" and body["as_of_date"] == "2026-09-30"
    assert "No autonomous actions" in body["disclaimer"]
    assert body["model"]["version"].startswith("v20260930-")
    assert body["band_cutoffs"] == [45.0, 60.0, 75.0]
    assert {p["id"] for p in body["personas"]} == {
        "planner",
        "analyst",
        "risk_manager",
        "demo_admin",
    }


def test_t_api_003_dashboard_matches_db(client: TestClient, db: Session) -> None:
    body = client.get("/api/dashboard/summary").json()
    sup_current = db.scalars(
        select(RiskAssessment).where(
            RiskAssessment.entity_type == "supplier", RiskAssessment.is_current.is_(True)
        )
    ).all()
    assert sum(body["supplier_bands"].values()) == len(sup_current) == 40
    open_alerts = db.scalar(
        select(func.count()).select_from(Alert).where(Alert.status.in_(("open", "in_review")))
    )
    assert body["open_alerts"] == open_alerts
    assert len(body["weekly_trend"]) == 12 and len(body["top_suppliers"]) == 5
    assert body["top_suppliers"][0]["id"] == "SUP-007"
    assert all(
        set(p) == {"week_start", "delivered", "delayed", "delay_rate"} for p in body["weekly_trend"]
    )


def test_t_api_004_supplier_list_filters_sort_pagination(client: TestClient) -> None:
    r = client.get("/api/suppliers", params={"page_size": 5}).json()
    assert r["total"] == 40 and len(r["items"]) == 5
    idx = [i["risk_index"] for i in r["items"]]
    assert idx == sorted(idx, reverse=True)
    assert (
        client.get("/api/suppliers", params={"search": "northwind"}).json()["items"][0]["id"]
        == "SUP-007"
    )
    tier2 = client.get("/api/suppliers", params={"tier": 2, "page_size": 100}).json()["items"]
    assert tier2 and all(i["tier"] == 2 for i in tier2)
    crit = client.get("/api/suppliers", params={"band": "critical"}).json()["items"]
    assert [i["id"] for i in crit] == ["SUP-007"]
    names = [
        i["name"]
        for i in client.get(
            "/api/suppliers", params={"sort": "name", "order": "asc", "page_size": 100}
        ).json()["items"]
    ]
    assert names == sorted(names, key=str.lower)
    page2 = client.get("/api/suppliers", params={"page": 2, "page_size": 30}).json()
    assert len(page2["items"]) == 10
    for bad in ({"page_size": 101}, {"sort": "evil"}, {"tier": 4}, {"page": 0}):
        assert client.get("/api/suppliers", params=bad).status_code == 422


def test_t_api_005_supplier_detail_and_trend(client: TestClient) -> None:
    d = client.get("/api/suppliers/SUP-007").json()
    a = d["assessment"]
    assert a["band"] == "critical" and a["recommended_action"] == "mitigate"
    assert (
        len(a["factors"]) == 5 and a["limitations"] and "not a guarantee" in a["probability_note"]
    )
    kinds = {e["kind"] for e in a["evidence"]}
    assert {"event", "anomaly", "history"} <= kinds
    assert any(e["ref_id"] == "EVT-SCN-CNE-PORT" for e in a["evidence"])
    assert any(u["id"] == "SUP-021" for u in d["upstream"])
    assert d["anomalies"] and d["events"] and d["alerts"]
    t = client.get("/api/suppliers/SUP-007/trend").json()
    assert len(t["points"]) == 26 and len(t["forecast"]) == 4 and t["evaluation"] is not None
    err = client.get("/api/suppliers/SUP-404")
    assert (
        err.status_code == 404
        and err.json()["code"] == "supplier_not_found"
        and err.json()["request_id"]
    )
    assert client.get("/api/suppliers/SUP-007/trend", params={"weeks": 5}).status_code == 422


def test_t_api_006_shipments(client: TestClient, db: Session) -> None:
    r = client.get(
        "/api/shipments", params={"status": "in_transit", "sort": "risk_index", "page_size": 100}
    ).json()
    assert r["total"] == db.scalar(
        select(func.count()).select_from(Shipment).where(Shipment.status == "in_transit")
    )
    assert all(i["risk_index"] is not None for i in r["items"])
    open_id = r["items"][0]["id"]
    d = client.get(f"/api/shipments/{open_id}").json()
    assert d["assessment"] is not None and d["assessment_note"] is None
    delivered = client.get("/api/shipments", params={"status": "delivered", "page_size": 1}).json()[
        "items"
    ][0]
    dd = client.get(f"/api/shipments/{delivered['id']}").json()
    assert dd["assessment"] is None and "open (in-transit) shipments only" in dd["assessment_note"]
    assert dd["shipment"]["is_delayed"] in (True, False)
    cold = client.get("/api/shipments", params={"cold_chain": True, "page_size": 100}).json()[
        "items"
    ]
    assert all(i["is_cold_chain"] for i in cold)
    assert client.get("/api/shipments/NOPE-1").status_code == 404


def test_overdue_shipments_are_observed_not_predicted(client: TestClient) -> None:
    items = client.get("/api/shipments", params={"status": "in_transit", "page_size": 100}).json()[
        "items"
    ]
    overdue = [i for i in items if i["is_overdue"]]
    assert overdue
    a = client.get(f"/api/shipments/{overdue[0]['id']}").json()["assessment"]
    assert (
        a["observed_late"] is True
        and a["factors"] == []
        and "observed, not predicted" in a["probability_note"]
    )


def test_t_api_007_one_current_assessment_per_entity(db: Session) -> None:
    rows = db.execute(
        select(RiskAssessment.entity_type, RiskAssessment.entity_id, func.count())
        .where(RiskAssessment.is_current.is_(True))
        .group_by(RiskAssessment.entity_type, RiskAssessment.entity_id)
    ).all()
    assert all(n == 1 for _, _, n in rows)
    n_sup = db.scalar(select(func.count()).select_from(Supplier))
    n_open = db.scalar(
        select(func.count()).select_from(Shipment).where(Shipment.status == "in_transit")
    )
    assert len(rows) == n_sup + n_open


def test_t_api_014_network(client: TestClient) -> None:
    g = client.get("/api/network").json()
    assert "not a GNN" in g["method"]
    ids = {n["id"] for n in g["nodes"]}
    assert "OUR-CO" in ids and len(ids) == 41
    assert all(e["source"] in ids and e["target"] in ids for e in g["edges"])
    assert any(e["source"] == "SUP-021" and e["target"] == "SUP-007" for e in g["edges"])


def test_t_api_015_anomalies(client: TestClient) -> None:
    temp = client.get(
        "/api/anomalies", params={"supplier_id": "SUP-007", "kind": "temperature"}
    ).json()
    assert temp and all(a["kind"] == "temperature" and a["supplier_id"] == "SUP-007" for a in temp)
    assert any(a["value"] > 8 for a in temp)
    assert client.get("/api/anomalies", params={"kind": "other"}).status_code == 422


def test_t_api_016_events_and_status(client: TestClient) -> None:
    ev = client.get("/api/signals/events", params={"region": "CN-E", "limit": 5}).json()
    assert ev and all(e["region"] == "CN-E" and e["is_synthetic"] for e in ev)
    assert client.get("/api/signals/events", params={"region": "XX"}).status_code == 422
    st = client.get("/api/signals/status").json()
    assert st["mode"] == "fixture" and st["status"] == "healthy"


def test_t_api_017_model_endpoints(client: TestClient) -> None:
    cur = client.get("/api/model/current").json()
    ev = client.get("/api/model/evaluation").json()
    assert cur["version"] == ev["model_version"] and ev["data_label"] == "synthetic"
    assert cur["calibrated"] is True and cur["split"]["test"]["rows"] > 100


def test_t_api_017_evaluation_missing(client: TestClient, settings: Settings) -> None:
    (settings.artifacts_path / "evaluation_report.json").unlink()
    r = client.get("/api/model/evaluation")
    assert r.status_code == 404 and r.json()["code"] == "evaluation_not_available"


def test_t_api_019_template_and_samples(client: TestClient) -> None:
    for path in (
        "/api/imports/template.csv",
        "/api/imports/samples/valid",
        "/api/imports/samples/malformed",
    ):
        r = client.get(path)
        assert r.status_code == 200 and r.text.startswith("shipment_id,") and "synthetic" in r.text
        assert "attachment" in r.headers["content-disposition"]
    assert client.get("/api/imports/samples/secret").status_code == 422


def test_t_api_021_provenance_exposed(client: TestClient) -> None:
    sup = client.get("/api/suppliers").json()["items"]
    ship = client.get("/api/shipments").json()["items"]
    assert all(s["is_synthetic"] for s in sup) and all(
        s["is_synthetic"] and s["source"] for s in ship
    )


@pytest.fixture
def no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    def blocked(*args: Any, **kwargs: Any) -> Any:
        raise OSError("network disabled for test")

    monkeypatch.setattr(socket, "create_connection", blocked)
    monkeypatch.setattr(socket.socket, "connect", blocked)


def test_t_api_023_offline_fixture_mode(client: TestClient, no_network: None) -> None:
    for path in (
        "/api/dashboard/summary",
        "/api/suppliers/SUP-007",
        "/api/network",
        "/api/signals/events",
        "/api/model/evaluation",
        "/api/alerts",
    ):
        assert client.get(path).status_code == 200, path
    r = client.post("/api/signals/refresh", headers={"X-Demo-User": "analyst"})
    assert r.status_code == 200 and r.json()["status"]["status"] == "healthy"
