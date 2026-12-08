"""Tests for versioned model loading used by decision replay."""
from struct import unpack_from
from unittest.mock import Mock

import numpy as np
import pytest

from app.models.fraud_mlp.features import FRAUD_FEATURE_NAMES
from app.models.risk_mlp.features import FEATURE_NAMES
from app.schemas import CVSignalsSummary, FormData
from app.services import model_loader
from app.services.fraud_scorer import VERSION as FRAUD_VERSION
from app.services.risk_scorer import VERSION as RISK_VERSION
from app.services.model_loader import (
    RISK_ARCHIVE,
    fraud_scorer_for_version,
    risk_scorer_for_version,
)

FORM = FormData(
    name="Rahul Sharma",
    employment_type="salaried",
    monthly_income=85_000,
    loan_amount_requested=500_000,
    purpose="home renovation",
    declared_age=28,
)
CV = CVSignalsSummary(avg_age_estimate=29, avg_liveness=0.94, min_liveness=0.82, face_present_ratio=1.0)
BUREAU = {"cibil_score_proxy": 760, "existing_loans": 0, "default_history": False}


@pytest.mark.parametrize(("model", "scaler_name", "feature_count"), [
    ("risk", "scaler_params.npz", len(FEATURE_NAMES)),
    ("fraud", "fraud_scaler.npz", len(FRAUD_FEATURE_NAMES)),
])
def test_replay_requires_valid_archived_scaler(monkeypatch, tmp_path, model, scaler_name, feature_count):
    version = "test-version"
    archive = tmp_path / version
    archive.mkdir()
    scaler_path = archive / scaler_name
    archived = Mock(is_loaded=True)
    current = Mock()
    select_scorer = getattr(model_loader, f"{model}_scorer_for_version")
    monkeypatch.setattr(model_loader, f"{model.upper()}_ARCHIVE", tmp_path)
    monkeypatch.setattr(model_loader, f"_load_archived_{model}", Mock(return_value=archived))
    monkeypatch.setattr(model_loader, f"get_{model}_scorer", Mock(return_value=current))

    assert select_scorer(version) == (current, False)

    np.savez(scaler_path, mean=np.zeros(feature_count), scale=np.zeros(feature_count))
    assert select_scorer(version) == (current, False)

    np.savez_compressed(scaler_path, mean=np.zeros(feature_count), scale=np.ones(feature_count))
    assert select_scorer(version) == (archived, True)

    damaged = bytearray(scaler_path.read_bytes())
    # The first ZIP member's compressed data follows its 30-byte header, filename, and extra field.
    filename_size, extra_size = unpack_from("<HH", damaged, 26)
    compressed_offset = 30 + filename_size + extra_size
    # Set the first DEFLATE block type to the reserved value (3).
    damaged[compressed_offset] |= 0b110
    scaler_path.write_bytes(damaged)
    assert select_scorer(version) == (current, False)


def test_current_version_is_exact_match():
    pytest.importorskip("tensorflow")  # an exact match means the archived Keras model loaded
    scorer, exact = risk_scorer_for_version(RISK_VERSION)
    assert exact is True
    assert scorer is not None


def test_unknown_version_falls_back_and_flags():
    scorer, exact = risk_scorer_for_version("9.9.9-does-not-exist")
    assert exact is False  # fell back to current production model
    assert scorer is not None


def test_none_version_is_not_exact():
    _scorer, exact = risk_scorer_for_version(None)
    assert exact is False


def test_current_risk_version_is_archived_on_disk():
    # The shipped version must be archived so its decisions stay replayable.
    assert (RISK_ARCHIVE / RISK_VERSION).exists()


def test_archived_risk_model_loads_and_scores():
    # Load straight from the archive dir and confirm it produces a valid score.
    from app.services.risk_scorer import RiskScorer

    scorer = RiskScorer(model_dir=RISK_ARCHIVE / RISK_VERSION)
    scorer.load()
    out = scorer.score(FORM, CV, BUREAU, geo_tier=2)
    assert 0.0 <= out.risk_score <= 1.0
    assert out.risk_band in ("low", "medium", "high")
    assert out.feature_importance  # non-empty


def test_fraud_current_version_exact():
    pytest.importorskip("tensorflow")  # an exact match means the archived Keras model loaded
    scorer, exact = fraud_scorer_for_version(FRAUD_VERSION)
    assert exact is True
    assert scorer is not None


def test_fraud_unknown_version_fallback():
    _scorer, exact = fraud_scorer_for_version("0.0.0-nope")
    assert exact is False
