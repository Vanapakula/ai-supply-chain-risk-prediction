"""Timing check for NFR-003 (T-PERF-001/002). Usage: uv run python -m scripts.perf_check"""

from __future__ import annotations

import statistics
import time

from fastapi.testclient import TestClient

from app.config import get_settings
from app.db import get_session_factory
from app.main import create_app
from app.services.demo import reset_demo

ENDPOINTS = [
    "/api/dashboard/summary",
    "/api/suppliers",
    "/api/suppliers/SUP-007",
    "/api/suppliers/SUP-007/trend",
    "/api/shipments",
    "/api/alerts",
    "/api/network",
    "/api/model/evaluation",
    "/api/audit",
]


def main() -> None:
    session = get_session_factory()()
    start = time.perf_counter()
    reset_demo(session, get_settings(), actor="perf")
    session.commit()
    session.close()
    print(f"reset_seconds={time.perf_counter() - start:.2f} (budget 60)")
    client = TestClient(create_app())
    worst = 0.0
    for path in ENDPOINTS:
        times = []
        for _ in range(50):
            t = time.perf_counter()
            assert client.get(path).status_code == 200, path
            times.append((time.perf_counter() - t) * 1000)
        p95 = statistics.quantiles(times, n=20)[18]
        worst = max(worst, p95)
        print(f"{path:36s} p50={statistics.median(times):7.1f} ms  p95={p95:7.1f} ms")
    print(f"worst_p95_ms={worst:.1f} (budget 300) -> {'PASS' if worst < 300 else 'FAIL'}")


if __name__ == "__main__":
    main()
