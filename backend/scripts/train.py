"""Retrain on current data and re-score. Usage: uv run python -m scripts.train"""

from __future__ import annotations

import json

from app.config import get_settings
from app.db import get_session_factory
from app.ml.train import train_and_register
from app.services.scoring import rescore_all


def main() -> None:
    settings = get_settings()
    session = get_session_factory()()
    try:
        result = train_and_register(session, settings)
        summary = rescore_all(session, settings, actor="cli")
        session.commit()
    finally:
        session.close()
    models = result.report["models"]
    print(
        json.dumps(
            {
                "version": result.version,
                "champion": result.champion,
                "test_pr_auc": {k: v["pr_auc"] for k, v in models.items()},
                "alerts_created": summary.alerts_created,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
