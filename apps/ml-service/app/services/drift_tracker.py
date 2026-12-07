"""Rolling in-memory drift tracker + training-set baseline."""
from __future__ import annotations

import logging
from collections import deque
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

_WINDOW = 1000
# Ten bins need roughly ten observations each; below that, sampling noise
# alone pushes PSI past the usual 0.25 drift threshold.
_PSI_MIN_SAMPLES = 100
DATA_PATH = Path(__file__).parent.parent.parent / "data" / "synthetic.csv"


def population_stability_index(baseline: np.ndarray, observed: np.ndarray) -> float | None:
    """Compare bin proportions using baseline deciles with open-ended tails."""
    if baseline.size == 0 or observed.size == 0:
        return None

    cuts = np.unique(np.quantile(baseline, np.linspace(0, 1, 11)[1:-1]))
    if baseline.min() == baseline.max():
        # Keep an exact-value bin when all the baseline observations are tied.
        cuts = np.array([cuts[0], np.nextafter(cuts[0], np.inf)])
    edges = np.concatenate(([-np.inf], cuts, [np.inf]))
    expected = np.histogram(baseline, bins=edges)[0] / baseline.size
    actual = np.histogram(observed, bins=edges)[0] / observed.size
    expected = np.maximum(expected, 1e-6)
    actual = np.maximum(actual, 1e-6)
    return float(np.sum((actual - expected) * np.log(actual / expected)))


class FeatureWindow:
    """Online stats for a single feature using Welford's algorithm."""

    def __init__(self, maxlen: int = _WINDOW) -> None:
        self._buf: deque[float] = deque(maxlen=maxlen)
        self._n = 0
        self._mean = 0.0
        self._M2 = 0.0

    def push(self, value: float) -> None:
        if len(self._buf) == self._buf.maxlen:
            # Evict old — approximate: just rebuild stats periodically
            pass
        self._buf.append(value)
        self._n += 1
        delta = value - self._mean
        self._mean += delta / self._n
        self._M2 += delta * (value - self._mean)

    def stats(self, baseline: np.ndarray | None = None) -> dict:
        arr = np.array(self._buf)
        n = len(arr)
        if n == 0:
            return {"n": 0, "mean": 0.0, "std": 0.0, "p50": 0.0, "p99": 0.0}
        return {
            "n": n,
            "mean": float(np.mean(arr)),
            "std": float(np.std(arr)),
            "p50": float(np.percentile(arr, 50)),
            "p99": float(np.percentile(arr, 99)),
            "psi": (
                population_stability_index(baseline, arr)
                if baseline is not None and n >= _PSI_MIN_SAMPLES
                else None
            ),
        }


class DriftTracker:
    def __init__(self) -> None:
        self._windows: dict[str, FeatureWindow] = {}
        self._baseline: dict[str, dict] = {}
        self._baseline_samples: dict[str, np.ndarray] = {}

    def push(self, features: dict[str, float]) -> None:
        for k, v in features.items():
            if k not in self._windows:
                self._windows[k] = FeatureWindow()
            try:
                self._windows[k].push(float(v))
            except (TypeError, ValueError):
                pass

    def stats(self, feature: str) -> Optional[dict]:
        w = self._windows.get(feature)
        if w is None:
            return None
        return w.stats(self._baseline_samples.get(feature))

    def known_features(self) -> list[str]:
        return list(self._windows.keys())

    def load_baseline(self) -> None:
        """Compute training distribution from synthetic CSV."""
        if not DATA_PATH.exists():
            logger.warning("Synthetic data not found at %s — no baseline", DATA_PATH)
            return
        try:
            import pandas as pd  # type: ignore
            df = pd.read_csv(DATA_PATH)
            for col in df.select_dtypes(include="number").columns:
                arr = df[col].dropna().values
                self._baseline_samples[col] = arr
                self._baseline[col] = {
                    "n": int(len(arr)),
                    "mean": float(np.mean(arr)),
                    "std": float(np.std(arr)),
                    "p50": float(np.percentile(arr, 50)),
                    "p99": float(np.percentile(arr, 99)),
                    "source": "training",
                }
            logger.info("Drift baseline loaded from %s (%d features)", DATA_PATH, len(self._baseline))
        except Exception as exc:
            logger.warning("Baseline load failed: %s", exc)

    def baseline(self, feature: str) -> Optional[dict]:
        return self._baseline.get(feature)


_tracker = DriftTracker()


def get_tracker() -> DriftTracker:
    return _tracker
