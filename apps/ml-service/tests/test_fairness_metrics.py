import pytest

from app.routes import fairness
from app.routes.fairness import _summarize_cohorts
from app.services.persona_classifier import PersonaClassifier
from app.services.risk_scorer import RiskScorer


def test_fairness_report_has_mixed_approval_rates(monkeypatch):
    monkeypatch.setattr(fairness, "get_risk_scorer", RiskScorer)
    monkeypatch.setattr(fairness, "get_persona_classifier", PersonaClassifier)

    report = fairness.fairness_report()
    rates = [*report.by_employment.values(), *report.by_age_bucket.values()]
    impacts = [*report.disparate_impact_by_employment.values(), *report.disparate_impact_by_age_bucket.values()]

    assert len(rates) == len(impacts) == 8
    assert all(0 < rate < 1 for rate in rates)
    assert report.disparate_impact_ratio == 1.0
    assert all(not impact.flagged for impact in impacts)
    assert fairness.fairness_report() == report


def test_disparate_impact_uses_highest_cohort_approval_rate():
    rates, impacts = _summarize_cohorts({
        "highest": [True] * 3 + [False],
        "at_threshold": [True] * 3 + [False] * 2,
        "below_threshold": [True] + [False] * 3,
        "no_approvals": [False] * 4,
    })

    assert rates == {"highest": 0.75, "at_threshold": 0.6, "below_threshold": 0.25, "no_approvals": 0.0}
    assert impacts["highest"].disparate_impact_ratio == 1.0
    assert not impacts["highest"].flagged
    assert impacts["at_threshold"].disparate_impact_ratio == 0.8
    assert not impacts["at_threshold"].flagged
    assert impacts["below_threshold"].disparate_impact_ratio == pytest.approx(1 / 3)
    assert impacts["below_threshold"].flagged
    assert impacts["no_approvals"].disparate_impact_ratio == 0.0
    assert impacts["no_approvals"].flagged


def test_disparate_impact_is_undefined_without_any_approvals():
    _, impacts = _summarize_cohorts({"cohort": [False]})
    assert impacts["cohort"].disparate_impact_ratio is None
    assert not impacts["cohort"].flagged
