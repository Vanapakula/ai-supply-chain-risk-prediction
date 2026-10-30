"""T-ML-001…013: target, leakage, split, metrics, calibration, explanations, determinism."""

from __future__ import annotations

import json
import random
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.ml import features as F
from app.ml.explain import occlusion_factors
from app.ml.metrics import best_f1_threshold
from app.ml.registry import load_active_model
from app.ml.train import time_split, train_and_register
from app.models import ExternalEvent, Shipment, Supplier, SupplierRelationship


@pytest.fixture
def report(settings: Settings) -> dict[str, Any]:
    return json.loads((settings.artifacts_path / "evaluation_report.json").read_text())


def test_t_ml_001_target_and_censoring(db: Session, settings: Settings) -> None:
    labeled = F.labeled_shipments(db, settings.demo_as_of_date, settings.delay_threshold_days)
    thr, as_of = settings.delay_threshold_days, settings.demo_as_of_date
    for s, label, known in labeled:
        assert s.status != "cancelled"
        assert known <= as_of
        if s.actual_date is not None:
            assert label == int((s.actual_date - s.expected_date).days > thr)
        else:  # still in transit past expected + threshold → late by definition
            assert label == 1 and s.expected_date + timedelta(days=thr + 1) <= as_of
    open_unknown = db.scalars(
        select(Shipment).where(
            Shipment.status == "in_transit", Shipment.expected_date >= as_of - timedelta(days=thr)
        )
    ).all()
    labeled_ids = {s.id for s, _, _ in labeled}
    assert open_unknown and not ({s.id for s in open_unknown} & labeled_ids)


def _truncated_context(db: Session, settings: Settings, d: date) -> F.FeatureContext:
    """Rebuild the world as it was known on date d (future facts removed)."""
    suppliers = {s.id: s for s in db.scalars(select(Supplier))}
    upstream: dict[str, list[str]] = {}
    for r in db.scalars(select(SupplierRelationship)):
        upstream.setdefault(r.target_supplier_id, []).append(r.source_supplier_id)
    visible = []
    for s in db.scalars(
        select(Shipment).where(Shipment.status != "cancelled", Shipment.order_date <= d)
    ):
        clone = Shipment(
            **{
                c: getattr(s, c)
                for c in (
                    "id",
                    "supplier_id",
                    "order_date",
                    "expected_date",
                    "transport_mode",
                    "quantity",
                    "is_cold_chain",
                    "origin_region",
                    "status",
                )
            }
        )
        clone.actual_date = (
            s.actual_date if s.actual_date is not None and s.actual_date < d else None
        )
        visible.append(clone)
    events: dict[str, list[ExternalEvent]] = {}
    for e in db.scalars(
        select(ExternalEvent)
        .where(ExternalEvent.event_date <= d)
        .order_by(ExternalEvent.event_date)
    ):
        events.setdefault(e.region, []).append(e)
    return F._context_from_rows(settings.delay_threshold_days, suppliers, upstream, visible, events)


def test_t_ml_002_point_in_time_features(db: Session, settings: Settings) -> None:
    full = F.build_context(db, settings.delay_threshold_days)
    labeled = [
        s
        for s, _, _ in F.labeled_shipments(
            db, settings.demo_as_of_date, settings.delay_threshold_days
        )
    ]
    for s in random.Random(0).sample(labeled, 12):
        a = F.shipment_features(full, [s])
        b = F.shipment_features(_truncated_context(db, settings, s.order_date), [s])
        pd.testing.assert_frame_equal(a, b, check_exact=False, rtol=1e-12)


def test_t_ml_003_no_outcome_features() -> None:
    banned = {"actual_date", "status", "delay_days", "is_delayed", "label"}
    assert not banned & set(F.FEATURE_NAMES)


def test_t_ml_004_time_split_order_and_embargo(
    db: Session, settings: Settings, report: dict[str, Any]
) -> None:
    labeled = F.labeled_shipments(db, settings.demo_as_of_date, settings.delay_threshold_days)
    orders = [s.order_date for s, _, _ in labeled]
    known = [k for _, _, k in labeled]
    split = time_split(orders, known)
    c1, c2 = split.boundaries
    assert max(orders[i] for i in split.train) < c1 <= min(orders[i] for i in split.val)
    assert max(orders[i] for i in split.val) < c2 <= min(orders[i] for i in split.test)
    assert all(known[i] < c1 for i in split.train) and all(known[i] < c2 for i in split.val)
    n = len(orders)
    assert abs(len(split.test) / n - 0.2) < 0.03
    assert report["split"]["boundaries"] == [c1.isoformat(), c2.isoformat()]


def test_t_ml_005_preprocessing_fit_on_train_only(db: Session, settings: Settings) -> None:
    model = load_active_model(db, settings)
    pipe = model.estimator.estimator.estimator  # Calibrated → Frozen → Pipeline
    if "scale" not in pipe.named_steps:
        pytest.skip("champion has no scaler")
    labeled = F.labeled_shipments(db, settings.demo_as_of_date, settings.delay_threshold_days)
    ctx = F.build_context(db, settings.delay_threshold_days)
    X = F.shipment_features(ctx, [s for s, _, _ in labeled])
    split = time_split([s.order_date for s, _, _ in labeled], [k for _, _, k in labeled])
    np.testing.assert_allclose(
        pipe.named_steps["scale"].mean_, X.iloc[split.train].mean().to_numpy(), rtol=1e-9
    )


def test_t_ml_006_007_report_models_and_metric_schema(report: dict[str, Any]) -> None:
    assert {
        "baseline_dummy",
        "baseline_supplier_history",
        "logistic_regression",
        "random_forest",
        "champion_calibrated",
    } <= set(report["models"])
    for m in report["models"].values():
        for key in (
            "precision",
            "recall",
            "f1",
            "pr_auc",
            "roc_auc",
            "brier",
            "accuracy",
            "threshold",
        ):
            assert 0 <= m[key] <= 1, key
        assert set(m["confusion_matrix"]) == {"tn", "fp", "fn", "tp"}
        assert sum(m["confusion_matrix"].values()) == report["split"]["test"]["rows"]
    assert len(report["calibration"]["after"]) == 10
    assert 0 < report["base_rate_test"] < 1
    assert report["data_label"] == "synthetic"


def test_t_ml_006_champion_beats_dummy_on_pr_auc(report: dict[str, Any]) -> None:
    # Reported honestly either way; this guards against a broken pipeline, not a claim.
    assert (
        report["models"]["champion_calibrated"]["pr_auc"]
        > report["models"]["baseline_dummy"]["pr_auc"]
    )


def test_t_ml_008_threshold_chosen_on_validation(
    db: Session, settings: Settings, report: dict[str, Any]
) -> None:
    labeled = F.labeled_shipments(db, settings.demo_as_of_date, settings.delay_threshold_days)
    ctx = F.build_context(db, settings.delay_threshold_days)
    X = F.shipment_features(ctx, [s for s, _, _ in labeled])
    y = np.array([lbl for _, lbl, _ in labeled])
    split = time_split([s.order_date for s, _, _ in labeled], [k for _, _, k in labeled])
    model = load_active_model(db, settings)
    assert (
        best_f1_threshold(y[split.val], model.predict_proba(X.iloc[split.val]))
        == report["threshold"]
    )


def test_t_ml_009_calibration_reported(report: dict[str, Any]) -> None:
    champ = report["models"]["champion_calibrated"]
    uncal = report["models"][report["champion"]]
    assert "brier" in champ and "brier" in uncal
    assert report["calibration"]["method"].startswith("sigmoid")


def test_t_ml_010_occlusion_properties(db: Session, settings: Settings) -> None:
    model = load_active_model(db, settings)
    ref = model.reference_values
    X = pd.DataFrame([ref], columns=model.feature_names)
    factors = occlusion_factors(model.predict_proba, X, ref)[0]
    assert all(abs(f["contribution"]) < 1e-9 for f in factors)  # nothing differs from reference
    ctx = F.build_context(db, settings.delay_threshold_days)
    Xs = pd.DataFrame([F.reference_order_features(ctx, "SUP-007", settings.demo_as_of_date)])
    top = occlusion_factors(model.predict_proba, Xs[model.feature_names], ref)[0]
    mags = [abs(f["contribution"]) for f in top]
    assert len(top) == 5 and mags == sorted(mags, reverse=True)


def test_t_ml_011_metadata_complete(settings: Settings) -> None:
    md = json.loads((settings.artifacts_path / "model_metadata.json").read_text())
    assert re.fullmatch(r"v\d{8}-[0-9a-f]{8}", md["model_version"])
    for key in (
        "seed",
        "features",
        "split",
        "dataset_sha256",
        "library_versions",
        "trained_at",
        "threshold",
        "champion",
    ):
        assert md[key] not in (None, "", [])


def test_t_ml_012_training_is_deterministic(
    db: Session, settings: Settings, report: dict[str, Any]
) -> None:
    again = train_and_register(db, settings).report
    strip = lambda r: {k: v for k, v in r.items() if k != "generated_at"}  # noqa: E731
    assert json.dumps(strip(again), sort_keys=True) == json.dumps(strip(report), sort_keys=True)


def test_t_ml_013_limitations_mention_synthetic(report: dict[str, Any]) -> None:
    assert report["limitations"] and any("synthetic" in s.lower() for s in report["limitations"])
    assert any("not a graph neural network" in s for s in report["limitations"])


def test_artifact_path_is_inside_artifacts_dir(settings: Settings, workdir: Path) -> None:
    """T-SEC-008: the model is only read from the configured ARTIFACTS_DIR."""
    assert settings.artifacts_path == (workdir / "artifacts").resolve()
    assert (settings.artifacts_path / "model.joblib").is_file()
