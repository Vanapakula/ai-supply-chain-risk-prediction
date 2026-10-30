"""Evaluation metrics (MLR-006/007/008)."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

THRESHOLD_GRID = np.round(np.arange(0.05, 0.951, 0.01), 2)


def best_f1_threshold(y: np.ndarray, p: np.ndarray) -> float:
    """Threshold on the grid that maximises F1 (ties → lowest threshold)."""
    best_t, best_f = 0.5, -1.0
    for t in THRESHOLD_GRID:
        f = f1_score(y, (p >= t).astype(int), zero_division=0)
        if f > best_f + 1e-12:
            best_t, best_f = float(t), float(f)
    return best_t


def classification_metrics(y: np.ndarray, p: np.ndarray, threshold: float) -> dict[str, Any]:
    pred = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    two_classes = len(np.unique(y)) == 2
    return {
        "pr_auc": round(float(average_precision_score(y, p)), 4) if two_classes else None,
        "roc_auc": round(float(roc_auc_score(y, p)), 4) if two_classes else None,
        "brier": round(float(brier_score_loss(y, np.clip(p, 0, 1))), 4),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
        "accuracy": round(float(accuracy_score(y, pred)), 4),
        "threshold": round(threshold, 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def reliability_bins(y: np.ndarray, p: np.ndarray, n_bins: int = 10) -> list[dict[str, Any]]:
    edges = np.linspace(0, 1, n_bins + 1)
    out = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (p >= lo) & ((p < hi) if i < n_bins - 1 else (p <= hi))
        count = int(mask.sum())
        out.append(
            {
                "bin_low": round(float(lo), 2),
                "bin_high": round(float(hi), 2),
                "count": count,
                "mean_predicted": round(float(p[mask].mean()), 4) if count else None,
                "observed_rate": round(float(y[mask].mean()), 4) if count else None,
            }
        )
    return out
