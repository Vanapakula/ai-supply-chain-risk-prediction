"""Training, evaluation and registration (FR-007/008, MLR-003…011, TSD §10)."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.config import Settings
from app.ml import registry
from app.ml.explain import FEATURE_LABELS, reference_values
from app.ml.features import (
    FEATURE_GROUPS,
    FEATURE_NAMES,
    build_context,
    labeled_shipments,
    shipment_features,
)
from app.ml.metrics import best_f1_threshold, classification_metrics, reliability_bins
from app.models import ModelVersion, Supplier
from app.services import audit, forecast

LIMITATIONS = [
    "All metrics are measured on SYNTHETIC data produced by the demo generator; they say nothing "
    "about performance on real suppliers.",
    "The generator includes delay drivers that are unknowable at order time (events during "
    "transit), so perfect prediction is impossible by design.",
    "No drift monitoring is implemented; a real deployment would need periodic re-validation.",
    "Factor attributions use occlusion and are approximate (they ignore feature interactions).",
    "The composite risk index used for bands is a weighted heuristic, not a probability.",
    "The network score is a graph propagation heuristic, not a graph neural network.",
]


class TrainingError(Exception):
    pass


@dataclass
class Split:
    train: np.ndarray
    val: np.ndarray
    test: np.ndarray
    boundaries: tuple[date, date]


def time_split(order_dates: list[date], known_dates: list[date]) -> Split:
    """60/20/20 by order date, with an embargo: a row is used only if its label was known
    before the next slice starts (MLR-003)."""
    ords = np.array([d.toordinal() for d in order_dates])
    known = np.array([d.toordinal() for d in known_dates])
    uniq = np.sort(np.unique(ords))
    c1 = int(np.quantile(ords, 0.6, method="lower"))
    c2 = int(np.quantile(ords, 0.8, method="lower"))
    if c1 == uniq[0] or c2 <= c1:
        raise TrainingError("Not enough distinct order dates to build a time split.")
    train = np.where((ords < c1) & (known < c1))[0]
    val = np.where((ords >= c1) & (ords < c2) & (known < c2))[0]
    test = np.where(ords >= c2)[0]
    return Split(train, val, test, (date.fromordinal(c1), date.fromordinal(c2)))


def _candidates(seed: int) -> dict[str, Pipeline]:
    return {
        "logistic_regression": Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                ("scale", StandardScaler()),
                (
                    "model",
                    LogisticRegression(class_weight="balanced", max_iter=2000, random_state=seed),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                (
                    "model",
                    RandomForestClassifier(
                        n_estimators=300,
                        min_samples_leaf=5,
                        class_weight="balanced_subsample",
                        random_state=seed,
                        n_jobs=1,
                    ),
                ),
            ]
        ),
    }


def _slice_info(dates: list[date], y: np.ndarray, idx: np.ndarray) -> dict[str, Any]:
    sel = [dates[i] for i in idx]
    return {
        "start": min(sel).isoformat(),
        "end": max(sel).isoformat(),
        "rows": len(idx),
        "positives": int(y[idx].sum()),
    }


def grouped_permutation_importance(
    predict: Any, X: pd.DataFrame, y: np.ndarray, seed: int, repeats: int = 5
) -> list[dict[str, Any]]:
    rng = np.random.default_rng(seed)
    base = average_precision_score(y, predict(X))
    out: list[dict[str, Any]] = []
    for group, cols in FEATURE_GROUPS.items():
        drops = []
        for _ in range(repeats):
            perm = rng.permutation(len(X))
            Xp = X.copy()
            Xp[list(cols)] = X[list(cols)].to_numpy()[perm]
            drops.append(base - average_precision_score(y, predict(Xp)))
        out.append(
            {
                "feature": group,
                "label": FEATURE_LABELS[group],
                "importance": round(float(np.mean(drops)), 4),
                "std": round(float(np.std(drops)), 4),
            }
        )
    out.sort(key=lambda r: r["importance"], reverse=True)
    return out


def _dataset_hash(X: pd.DataFrame, y: np.ndarray, seed: int) -> str:
    h = hashlib.sha256()
    h.update(X.round(6).to_csv(index=True).encode())
    h.update(np.asarray(y, dtype=int).tobytes())
    h.update(f"{seed}|{','.join(FEATURE_NAMES)}".encode())
    return h.hexdigest()


def _round(obj: Any) -> Any:
    if isinstance(obj, float):
        return round(obj, 4)
    if isinstance(obj, dict):
        return {k: _round(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_round(v) for v in obj]
    return obj


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text + "\n", encoding="utf-8")
    os.replace(tmp, path)


@dataclass
class TrainResult:
    version: str
    champion: str
    report: dict[str, Any]


def train_and_register(session: Session, settings: Settings) -> TrainResult:
    as_of, seed, thr = settings.demo_as_of_date, settings.seed, settings.delay_threshold_days
    ctx = build_context(session, thr)
    labeled = labeled_shipments(session, as_of, thr)
    if len(labeled) < 200:
        raise TrainingError(f"Only {len(labeled)} labelled shipments; need at least 200.")
    ships = [s for s, _, _ in labeled]
    y = np.array([lbl for _, lbl, _ in labeled], dtype=int)
    X = shipment_features(ctx, ships)
    order_dates = [s.order_date for s in ships]
    split = time_split(order_dates, [k for _, _, k in labeled])
    Xtr, ytr = X.iloc[split.train], y[split.train]
    Xva, yva = X.iloc[split.val], y[split.val]
    Xte, yte = X.iloc[split.test], y[split.test]
    for name, ys in (("train", ytr), ("validation", yva), ("test", yte)):
        if len(np.unique(ys)) < 2:
            raise TrainingError(f"The {name} slice has a single class; cannot evaluate.")

    models: dict[str, dict[str, Any]] = {}
    # Baselines.
    dummy = DummyClassifier(strategy="prior").fit(Xtr, ytr)
    scorers: dict[str, Any] = {
        "baseline_dummy": lambda d: dummy.predict_proba(d)[:, 1],
        "baseline_supplier_history": lambda d: d["supplier_delay_rate_90d"].to_numpy(dtype=float),
    }
    fitted = {}
    for name, pipe in _candidates(seed).items():
        pipe.fit(Xtr, ytr)
        fitted[name] = pipe
        scorers[name] = (lambda p: lambda d: p.predict_proba(d)[:, 1])(pipe)

    val_pr = {n: float(average_precision_score(yva, f(Xva))) for n, f in scorers.items()}
    champion = max(
        ("logistic_regression", "random_forest"),
        key=lambda n: (val_pr[n], n == "logistic_regression"),
    )
    calibrated = CalibratedClassifierCV(FrozenEstimator(fitted[champion]), method="sigmoid")
    calibrated.fit(Xva, yva)

    def champ_predict(d: pd.DataFrame) -> np.ndarray:
        return np.asarray(calibrated.predict_proba(d[list(FEATURE_NAMES)])[:, 1], dtype=float)

    threshold = best_f1_threshold(yva, champ_predict(Xva))
    for name, f in scorers.items():
        role = "baseline" if name.startswith("baseline") else "candidate"
        t = best_f1_threshold(yva, f(Xva))
        m = classification_metrics(yte, f(Xte), t)
        m.update(role=role, val_pr_auc=round(val_pr[name], 4))
        models[name] = m
    champ_metrics = classification_metrics(yte, champ_predict(Xte), threshold)
    champ_metrics.update(
        role="champion", val_pr_auc=round(val_pr[champion], 4), base_model=champion
    )
    models["champion_calibrated"] = champ_metrics

    dataset_hash = _dataset_hash(X, y, seed)
    version = f"v{as_of:%Y%m%d}-{dataset_hash[:8]}"
    trained_at = audit.now_utc()
    supplier_ids = sorted(s.id for s in session.query(Supplier).all())
    report: dict[str, Any] = {
        "model_version": version,
        "generated_at": trained_at.isoformat(),
        "seed": seed,
        "data_label": "synthetic",
        "as_of_date": as_of.isoformat(),
        "target": (
            f"shipment delivered more than {thr} days after its expected date "
            "(or still undelivered past that point)"
        ),
        "prediction_unit": "shipment",
        "horizon": "scored as of the order date; horizon = order date to expected delivery date",
        "base_rate_test": round(float(yte.mean()), 4),
        "split": {
            "method": "time-ordered by order date, 60/20/20, embargo on label-known date",
            "boundaries": [b.isoformat() for b in split.boundaries],
            "train": _slice_info(order_dates, y, split.train),
            "validation": _slice_info(order_dates, y, split.val),
            "test": _slice_info(order_dates, y, split.test),
        },
        "features": list(FEATURE_NAMES),
        "champion": champion,
        "threshold": threshold,
        "models": models,
        "calibration": {
            "method": "sigmoid (Platt) on the validation slice",
            "before": reliability_bins(yte, scorers[champion](Xte)),
            "after": reliability_bins(yte, champ_predict(Xte)),
        },
        "global_importance": grouped_permutation_importance(champ_predict, Xva, yva, seed),
        "forecast": forecast.evaluate_all(session, supplier_ids, as_of, thr),
        "limitations": LIMITATIONS,
        "dataset_sha256": dataset_hash,
        "library_versions": {
            "scikit-learn": sklearn.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }
    report = _round(report)

    out_dir = settings.artifacts_path
    out_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "version": version,
            "estimator": calibrated,
            "feature_names": list(FEATURE_NAMES),
            "reference_values": reference_values(Xtr),
            "threshold": threshold,
        },
        out_dir / registry.ARTIFACT_NAME,
    )
    artifact_sha256 = hashlib.sha256((out_dir / registry.ARTIFACT_NAME).read_bytes()).hexdigest()
    metadata = {
        k: report[k]
        for k in (
            "model_version",
            "seed",
            "split",
            "features",
            "champion",
            "threshold",
            "dataset_sha256",
            "library_versions",
        )
    }
    metadata["trained_at"] = trained_at.isoformat()
    metadata["calibrated"] = True
    metadata["artifact_sha256"] = artifact_sha256
    metadata["delay_threshold_days"] = thr
    _write_atomic(out_dir / registry.METADATA_NAME, json.dumps(metadata, indent=2, sort_keys=True))
    _write_atomic(out_dir / registry.REPORT_NAME, json.dumps(report, indent=2, sort_keys=True))

    session.execute(update(ModelVersion).values(is_active=False))
    existing = session.get(ModelVersion, version)
    if existing is not None:
        session.delete(existing)
        session.flush()
    session.add(
        ModelVersion(
            version=version,
            model_type=f"{champion} (sigmoid-calibrated)",
            trained_at=trained_at,
            seed=seed,
            is_active=True,
            artifact_path=str(out_dir / registry.ARTIFACT_NAME),
            metadata_json=metadata,
        )
    )
    session.flush()
    audit.record(
        session,
        actor="system",
        action="model.trained",
        entity_type="model",
        entity_id=version,
        details={"model_version": version, "champion": champion},
    )
    registry.clear_cache()
    return TrainResult(version=version, champion=champion, report=report)
