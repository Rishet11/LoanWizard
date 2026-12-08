"""GET /fairness/report — approval rates across demographic segments."""
from __future__ import annotations

from fractions import Fraction

from fastapi import APIRouter

from app.schemas import CohortImpact, FairnessReport, FormData, CVSignalsSummary
from app.deps import get_risk_scorer, get_policy_engine, get_persona_classifier, get_offer_builder, get_bureau_mock

router = APIRouter()


def _summarize_cohorts(outcomes: dict[str, list[bool]]) -> tuple[dict[str, float], dict[str, CohortImpact]]:
    rates = {name: Fraction(sum(values), len(values)) if values else Fraction(0) for name, values in outcomes.items()}
    highest = max(rates.values(), default=Fraction(0))
    impacts = {}
    for name, rate in rates.items():
        ratio = rate / highest if highest else None
        impacts[name] = CohortImpact(
            disparate_impact_ratio=float(ratio) if ratio is not None else None,
            flagged=ratio is not None and ratio < Fraction(4, 5),
        )
    return {name: float(rate) for name, rate in rates.items()}, impacts


def _run_cohort() -> FairnessReport:
    risk_scorer = get_risk_scorer()
    policy_engine = get_policy_engine()
    persona_clf = get_persona_classifier()
    offer_builder = get_offer_builder()
    bureau = get_bureau_mock()

    good_cv = CVSignalsSummary(avg_age_estimate=30, avg_liveness=0.93, min_liveness=0.8, face_present_ratio=0.97)

    emp_types = ["salaried", "self_employed", "business_owner", "unemployed", "retired"]
    age_buckets = [(21, 30), (31, 45), (46, 65)]
    income_loan_scenarios = [
        (12_000, 96_000),
        (40_000, 320_000),
        (75_000, 900_000),
        (150_000, 2_400_000),
    ]

    by_employment: dict[str, list[bool]] = {e: [] for e in emp_types}
    by_age: dict[str, list[bool]] = {}

    for emp in emp_types:
        for income, loan_amount in income_loan_scenarios:
            for age_lo, age_hi in age_buckets:
                age = (age_lo + age_hi) // 2
                bucket_label = f"{age_lo}-{age_hi}"
                if bucket_label not in by_age:
                    by_age[bucket_label] = []

                form = FormData(
                    name=f"test_{emp}_{income}_{age}",
                    employment_type=emp,
                    monthly_income=float(income),
                    loan_amount_requested=float(loan_amount),
                    purpose="home",
                    declared_age=age,
                )
                bureau_data = bureau.get(form.name or "x")
                policy = policy_engine.evaluate(form, good_cv, bureau_data)
                risk = risk_scorer.score(form, good_cv, bureau_data)
                persona = persona_clf.classify(form, bureau_data)
                offer = offer_builder.build("fairness", form, policy, risk, persona)

                eligible = offer.eligible
                by_employment[emp].append(eligible)
                by_age[bucket_label].append(eligible)

    emp_rates, emp_impact = _summarize_cohorts(by_employment)
    age_rates, age_impact = _summarize_cohorts(by_age)

    # Preserve the aggregate field for the existing admin client.
    all_rates = list(emp_rates.values()) + list(age_rates.values())
    non_zero = [r for r in all_rates if r > 0]
    disparate_impact = min(non_zero) / max(non_zero) if non_zero else 1.0

    return FairnessReport(
        by_employment=emp_rates,
        by_age_bucket=age_rates,
        disparate_impact_ratio=round(disparate_impact, 4),
        disparate_impact_by_employment=emp_impact,
        disparate_impact_by_age_bucket=age_impact,
    )


@router.get("/fairness/report", response_model=FairnessReport)
def fairness_report() -> FairnessReport:
    return _run_cohort()
