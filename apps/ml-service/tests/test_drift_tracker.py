import numpy as np
import pytest

from app.services.drift_tracker import FeatureWindow, population_stability_index


def test_window_withholds_psi_until_it_has_enough_samples():
    baseline = np.random.default_rng(0).normal(size=10_000)
    window = FeatureWindow()
    for value in baseline[:99]:
        window.push(float(value))
    assert window.stats(baseline)["psi"] is None
    window.push(float(baseline[99]))
    assert window.stats(baseline)["psi"] is not None


def test_psi_is_zero_for_identical_distributions():
    baseline = np.arange(100)
    assert population_stability_index(baseline, np.repeat(baseline, 2)) == pytest.approx(0)


def test_psi_detects_a_shift():
    baseline = np.arange(100)
    assert population_stability_index(baseline, baseline + 100) > 0.25


def test_psi_handles_a_constant_baseline():
    baseline = np.ones(20)
    assert population_stability_index(baseline, baseline) == pytest.approx(0)
    assert population_stability_index(baseline, baseline - 1) > 0.25
    assert population_stability_index(baseline, baseline + 1) > 0.25
