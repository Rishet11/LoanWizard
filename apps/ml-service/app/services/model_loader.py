"""Load a scorer for a specific model version, for faithful decision replay.

Decisions are stamped with the model versions that produced them
(``DecisionSnapshot.model_versions_at_decision``). Replay loads the recorded
version's weights and scaler from ``models/<model>/archive/<version>/``. If the
archive cannot be used, replay falls back to the current scorer.
"""
from __future__ import annotations

import zlib
from functools import lru_cache
from pathlib import Path
from zipfile import BadZipFile

import numpy as np

from app.deps import get_fraud_scorer, get_risk_scorer
from app.models.fraud_mlp.features import FRAUD_FEATURE_NAMES
from app.models.risk_mlp.features import FEATURE_NAMES
from app.services.fraud_scorer import FraudScorer
from app.services.risk_scorer import RiskScorer

_MODELS_DIR = Path(__file__).parent.parent / "models"
RISK_ARCHIVE = _MODELS_DIR / "risk_mlp" / "archive"
FRAUD_ARCHIVE = _MODELS_DIR / "fraud_mlp" / "archive"


def _has_valid_scaler(path: Path, feature_count: int) -> bool:
    try:
        with np.load(path, allow_pickle=False) as data:
            mean, scale = data["mean"], data["scale"]
    except (OSError, ValueError, TypeError, KeyError, EOFError, BadZipFile, zlib.error):
        return False

    return bool(
        mean.shape == scale.shape == (feature_count,)
        and mean.dtype.kind in "fiu"
        and scale.dtype.kind in "fiu"
        and np.isfinite(mean).all()
        and np.isfinite(scale).all()
        and (scale > 0).all()
    )


@lru_cache(maxsize=8)
def _load_archived_risk(version: str) -> RiskScorer:
    scorer = RiskScorer(model_dir=RISK_ARCHIVE / version)
    scorer.load()
    return scorer


@lru_cache(maxsize=8)
def _load_archived_fraud(version: str) -> FraudScorer:
    scorer = FraudScorer(model_dir=FRAUD_ARCHIVE / version)
    scorer.load()
    return scorer


def risk_scorer_for_version(version: str | None) -> tuple[RiskScorer, bool]:
    if version and _has_valid_scaler(RISK_ARCHIVE / version / "scaler_params.npz", len(FEATURE_NAMES)):
        scorer = _load_archived_risk(version)
        if scorer.is_loaded:
            return scorer, True
    return get_risk_scorer(), False


def fraud_scorer_for_version(version: str | None) -> tuple[FraudScorer, bool]:
    if version and _has_valid_scaler(FRAUD_ARCHIVE / version / "fraud_scaler.npz", len(FRAUD_FEATURE_NAMES)):
        scorer = _load_archived_fraud(version)
        if scorer.is_loaded:
            return scorer, True
    return get_fraud_scorer(), False
