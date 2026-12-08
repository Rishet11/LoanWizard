"""Evaluate the committed Keras models on a separate synthetic test split.

Both trainers used unseeded permutations and saved no validation row indices.
The original splits cannot be recovered. The entire test split is generated
with different fixed seeds, using the same generators as training.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    auc,
    brier_score_loss,
    confusion_matrix,
    mean_absolute_error,
    precision_recall_curve,
    r2_score,
    roc_auc_score,
)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.event_emitter import FRAUD_ALERT_THRESHOLD
from app.services.offer_builder import FRAUD_SURCHARGE_THRESHOLD, HIGH_FRAUD_SURCHARGE_THRESHOLD
from scripts.generate_synthetic_data import generate_risk_data
from scripts.train_fraud_model import (
    MODEL_PATH as FRAUD_MODEL,
    SCALER_PATH as FRAUD_SCALER,
    generate_fraud_data,
)
from scripts.train_risk_model import (
    FEATURE_COLS,
    MODEL_DIR as RISK_DIR,
    SCALER_PATH as RISK_SCALER,
    TARGET_COL,
)

RISK_TEST_SEED = 1042
FRAUD_TEST_SEED = 1099
OUTPUT = ROOT / "models" / "metrics.json"


def predict(model_path: Path, scaler_path: Path, features: np.ndarray) -> np.ndarray:
    from tensorflow import keras

    model = keras.models.load_model(str(model_path), compile=False)
    with np.load(scaler_path) as scaler:
        features = (features - scaler["mean"]) / (scaler["scale"] + 1e-9)
    return model.predict(features, batch_size=256, verbose=0).reshape(-1)


def fraud_metrics(labels: np.ndarray, scores: np.ndarray) -> dict:
    precision, recall, _ = precision_recall_curve(labels, scores)
    # The service rounds the score before applying the strict decision cutoffs.
    decision_scores = np.array([round(float(score), 4) for score in scores])
    tables = {}
    for name, threshold in (
        ("any_offer_surcharge", FRAUD_SURCHARGE_THRESHOLD),
        ("higher_offer_surcharge", HIGH_FRAUD_SURCHARGE_THRESHOLD),
        ("fraud_alert", FRAUD_ALERT_THRESHOLD),
    ):
        tn, fp, fn, tp = confusion_matrix(labels, decision_scores > threshold, labels=[0, 1]).ravel()
        tables[name] = {"threshold": threshold, "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)}
    return {
        "roc_auc": float(roc_auc_score(labels, scores)),
        "pr_auc": float(auc(recall, precision)),
        "brier_score": float(brier_score_loss(labels, scores)),
        "positive_rate": float(labels.mean()),
        "confusion_matrices": tables,
    }


def main() -> None:
    risk = generate_risk_data(seed=RISK_TEST_SEED)
    target = risk[TARGET_COL]
    risk_features = risk[FEATURE_COLS].to_numpy(np.float32)
    risk_scores = predict(RISK_DIR / "keras_model.keras", RISK_SCALER, risk_features)
    fraud_features, fraud_labels = generate_fraud_data(seed=FRAUD_TEST_SEED)
    fraud_scores = predict(FRAUD_MODEL, FRAUD_SCALER, fraud_features)
    metrics = {
        "test_split": "independent synthetic draws",
        "risk": {
            "seed": RISK_TEST_SEED,
            "rows": len(risk),
            "mae": float(mean_absolute_error(target, risk_scores)),
            "r_squared": float(r2_score(target, risk_scores)),
            "spearman": float(target.rank().corr(pd.Series(risk_scores).rank())),
        },
        "fraud": {
            "seed": FRAUD_TEST_SEED,
            "rows": len(fraud_labels),
            **fraud_metrics(fraud_labels, fraud_scores),
        },
    }

    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(json.dumps(metrics, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print("Held-out synthetic data")
    print(f"{'Model':<7} {'Metric':<26} Value")
    for name in ("risk", "fraud"):
        for metric, value in metrics[name].items():
            if metric != "confusion_matrices":
                print(f"{name:<7} {metric:<26} {value:.6g}")
    print(f"{'Fraud decision':<24} {'Cutoff':>6} {'TN':>6} {'FP':>6} {'FN':>6} {'TP':>6}")
    for name, counts in metrics["fraud"]["confusion_matrices"].items():
        print(
            f"{name:<24} {counts['threshold']:>6g} "
            f"{counts['tn']:>6} {counts['fp']:>6} {counts['fn']:>6} {counts['tp']:>6}"
        )


if __name__ == "__main__":
    main()
