"""Model artifact loading and caching (TSD §10.3).

Artifacts are joblib (pickle) files. They are only ever loaded from ARTIFACTS_DIR and only when
the file was produced by this application's own training run (the DB records the version), so
no third-party pickle is ever deserialised (THREAT_MODEL: tampering/elevation).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import ModelVersion

ARTIFACT_NAME = "model.joblib"
METADATA_NAME = "model_metadata.json"
REPORT_NAME = "evaluation_report.json"


class ModelNotAvailableError(Exception):
    """No trained model, or the artifact does not match the active DB version."""


@dataclass
class LoadedModel:
    version: str
    model_type: str
    trained_at: datetime
    threshold: float
    feature_names: list[str]
    reference_values: dict[str, float]
    estimator: Any

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        probs = self.estimator.predict_proba(X[self.feature_names])[:, 1]
        return np.asarray(probs, dtype=float)


_cache: dict[str, LoadedModel] = {}


def clear_cache() -> None:
    _cache.clear()


def active_version(session: Session) -> ModelVersion | None:
    return session.scalars(select(ModelVersion).where(ModelVersion.is_active.is_(True))).first()


def load_active_model(session: Session, settings: Settings) -> LoadedModel:
    mv = active_version(session)
    if mv is None:
        raise ModelNotAvailableError("No trained model. Run `make reset` or `make train`.")
    if mv.version in _cache:
        return _cache[mv.version]
    path = settings.artifacts_path / ARTIFACT_NAME
    if not path.is_file():
        raise ModelNotAvailableError("Model artifact missing. Run `make train`.")
    payload = joblib.load(path)
    if payload.get("version") != mv.version:
        raise ModelNotAvailableError("Model artifact does not match the active version.")
    loaded = LoadedModel(
        version=mv.version,
        model_type=mv.model_type,
        trained_at=mv.trained_at,
        threshold=float(payload["threshold"]),
        feature_names=list(payload["feature_names"]),
        reference_values=dict(payload["reference_values"]),
        estimator=payload["estimator"],
    )
    _cache.clear()
    _cache[mv.version] = loaded
    return loaded


def report_path(settings: Settings) -> Path:
    return settings.artifacts_path / REPORT_NAME
