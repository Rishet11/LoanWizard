# LoanWizard model card

## Models and labels

Both Keras models train on synthetic data. They use no observed borrower defaults or fraud cases.

- **Risk score regressor.** The generator clips loan-to-income and credit-score penalties, assigns employment-specific penalties, and uses one minus liveness. It adds weighted terms for prior default, estimated age mismatch, and loan purpose. It adds Gaussian noise and clips the result to the unit interval. The trainer fits that continuous target with mean squared error. The generator defines the exact weights, bounds, and noise. [Label generator](scripts/generate_synthetic_data.py) · [Risk trainer](scripts/train_risk_model.py)
- **Fraud classifier.** The trainer adds weighted binary flags for a large device cohort, low liveness paired with high face presence, a rushed submission, and a declared age sufficiently above the estimated age. It adds Gaussian noise, clips the result to the unit interval, and labels it positive only above the label cutoff. The trainer defines the exact weights, cutoffs, and noise, and fits the label with binary cross-entropy. [Fraud trainer and label generator](scripts/train_fraud_model.py)

## Intended use and limits

Use these models to exercise the prototype's scoring, offer, and audit paths. Evaluation measures how well the models approximate the synthetic labeling rules. It cannot establish default prediction, fraud detection, calibration, or fairness for real applicants. The risk score has no empirical default probability behind it. Keep these models out of real lending and identity decisions.

Neither the training nor evaluation draws trigger the low-liveness or age-gap fraud rules. The reported fraud metrics do not cover those two rules.

## Metrics

Run `python scripts/evaluate_models.py` from the ML service directory. The script loads the committed Keras models and their saved scalers. The training scripts did not save their random validation splits, so evaluation uses fresh synthetic draws with separate fixed seeds. The script prints a table and writes `models/metrics.json`. CI uploads that file as `synthetic-model-metrics`. [Evaluator](scripts/evaluate_models.py) · [CI workflow](../../.github/workflows/ci.yml)
