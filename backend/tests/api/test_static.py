"""T-API-024 — the backend serves the built single-page app (TASK-P8-01, FR-022/NFR-010)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import FRONTEND_DIST

needs_build = pytest.mark.skipif(
    not (FRONTEND_DIST / "index.html").is_file(), reason="frontend not built (run `make build`)"
)


@needs_build
def test_t_api_024_spa_routes_serve_index(client: TestClient) -> None:
    for path in ("/", "/suppliers/SUP-007", "/alerts/5", "/no-such-route"):
        r = client.get(path)
        assert r.status_code == 200, path
        assert r.headers["content-type"].startswith("text/html")
        assert '<div id="root"' in r.text or 'id="root"' in r.text
        assert "default-src 'self'" in r.headers["content-security-policy"]


@needs_build
def test_t_api_024_assets_and_head(client: TestClient) -> None:
    index = (FRONTEND_DIST / "index.html").read_text()
    asset = next(p for p in index.split('"') if p.startswith("/assets/") and p.endswith(".js"))
    assert client.get(asset).status_code == 200
    assert client.head("/").status_code == 200


def test_t_api_024_api_never_falls_through_to_spa(client: TestClient) -> None:
    r = client.get("/api/does-not-exist")
    assert r.status_code == 404 and r.json()["code"] == "not_found"


@needs_build
def test_t_api_024_no_path_traversal(client: TestClient) -> None:
    for path in ("/%2e%2e/pyproject.toml", "/../pyproject.toml", "/assets/../../pyproject.toml"):
        r = client.get(path)
        assert "[project]" not in r.text, path
