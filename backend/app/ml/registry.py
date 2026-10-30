"""Model artifact loading and caching (TSD §10.3).

Artifacts are joblib (pickle) files. Before anything is unpickled, the file's SHA-256 must equal
the hash that this application's own training run recorded in the ``model_versions`` row, and the
file must live in ARTIFACTS_DIR. A model trained with a different delay threshold than the
current setting is refused, so probabilities are never described against the wrong target.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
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
    expected_hash = mv.metadata_json.get("artifact_sha256")
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected_hash:
        raise ModelNotAvailableError(
            "Model artifact does not match the hash recorded at training time. Run `make train`."
        )
    trained_thr = mv.metadata_json.get("delay_threshold_days")
    if trained_thr != settings.delay_threshold_days:
        raise ModelNotAvailableError(
            f"Model was trained with DELAY_THRESHOLD_DAYS={trained_thr}; the current setting is "
            f"{settings.delay_threshold_days}. Retrain with `make train`."
        )
    payload = joblib.load(path)
    if payload.get("version") != mv.version:
        raise ModelNotAvailableError("Model artifact does not match the active version.")
    loaded = LoadedModel(
        version=mv.version,
        feature_names=list(payload["feature_names"]),
        reference_values=dict(payload["reference_values"]),
        estimator=payload["estimator"],
    )
    _cache.clear()
    _cache[mv.version] = loaded
    return loaded


def report_path(settings: Settings) -> Path:
    return settings.artifacts_path / REPORT_NAME
