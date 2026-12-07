import logging
import os
from importlib.util import find_spec
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select

from app.db.models import Decision, DecisionSnapshot
from app.db.session import SessionLocal, engine
from app.deps import get_fraud_scorer, get_risk_scorer
from app.main import app
from app.schemas import OfferRequest


@pytest.mark.integration
def test_unmodified_replay_matches_postgres_offer(caplog):
    if find_spec("tensorflow") is None:
        pytest.skip("TensorFlow is required for Keras decision replay")
    if "DATABASE_URL" not in os.environ:
        pytest.skip("Set DATABASE_URL to a PostgreSQL test database for decision replay")
    assert engine.dialect.name == "postgresql"
    with engine.connect():
        pass

    session_id = f"replay-test-{uuid4()}"
    payload = {
        "session_id": session_id,
        "form_data": {
            "name": "Replay Test Applicant",
            "employment_type": "salaried",
            "monthly_income": 85_000,
            "loan_amount_requested": 500_000,
            "purpose": "home",
            "declared_age": 30,
        },
        "cv_signals_summary": {
            "avg_age_estimate": 30,
            "avg_liveness": 0.94,
            "min_liveness": 0.82,
            "face_present_ratio": 1.0,
        },
        "device_fingerprint": {"canvas_hash_cohort_size": 12, "session_age_sec": 30},
    }

    with TestClient(app) as client, SessionLocal() as db:
        assert get_risk_scorer().is_loaded, "The live risk model must use Keras"
        assert get_fraud_scorer().is_loaded, "The live fraud model must use Keras"
        try:
            response = client.post("/offer", json=payload)
            assert response.status_code == 200, response.text
            offer = response.json()
            assert offer["eligible"] and offer["reason_codes"]
            assert all(offer[field] > 0 for field in ("amount", "interest_rate", "tenure_months", "emi"))

            decision = db.scalars(select(Decision).where(Decision.session_id == session_id)).one()
            snapshot = db.scalars(
                select(DecisionSnapshot).where(DecisionSnapshot.decision_id == decision.id)
            ).one()
            assert snapshot.input_snapshot == OfferRequest.model_validate(payload).model_dump()
            assert snapshot.output_snapshot["offer"] == offer
            assert snapshot.model_versions_at_decision == offer["model_versions"]

            response = client.post(f"/decisions/{decision.id}/replay", json={})
            assert response.status_code == 200, response.text
            replay = response.json()
            assert replay["exact_model_match"] is True
            assert replay["model_version_used"] == offer["model_versions"]["risk"]
            assert replay["original"] == snapshot.output_snapshot
            assert replay["replayed"]["risk_score"] == decision.risk_score
            assert replay["replayed"]["policy_passed"] == decision.policy_passed
            assert replay["replayed"]["failed_rules"] == decision.failed_rules
            assert {
                k: v for k, v in replay["replayed"]["offer"].items() if k != "generated_at"
            } == {k: v for k, v in offer.items() if k != "generated_at"}
            assert replay["diff"] == []
            assert not [
                record.message for record in caplog.records
                if record.name in {"app.services.risk_scorer", "app.services.fraud_scorer"}
                and record.levelno >= logging.WARNING
            ], "Keras inference must complete without falling back to a heuristic"
        finally:
            db.rollback()
            db.execute(delete(DecisionSnapshot).where(DecisionSnapshot.session_id == session_id))
            db.execute(delete(Decision).where(Decision.session_id == session_id))
            db.commit()
