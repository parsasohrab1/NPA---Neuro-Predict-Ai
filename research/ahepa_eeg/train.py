"""Explore clinical variables from AHEPA without mixing cohorts or EEG epochs."""
import argparse
import importlib.util
import json
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, balanced_accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("ahepa_loader", ROOT / "data/external/ahepa_eeg/load.py")
loader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loader)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "models/research_ahepa")
    args = parser.parse_args()
    data = loader.load()
    # Stratify the original three groups, then evaluate AD vs the other groups.
    fit, test = train_test_split(np.arange(len(data)), test_size=.25,
                                 stratify=data.source_group, random_state=42)
    y = data.alzheimer_label.to_numpy()
    results = {}
    for name, columns in [("demographics", ["age", "gender_encoded"]),
                          ("with_mmse_exploratory", ["age", "gender_encoded", "mmse_score"])]:
        pipeline = make_pipeline(StandardScaler(), LogisticRegression(C=.1, max_iter=5000, random_state=42))
        x = data[columns].to_numpy(dtype=float)
        pipeline.fit(x[fit], y[fit])
        prob = pipeline.predict_proba(x[test])[:, 1]
        scaler, estimator = pipeline.steps[0][1], pipeline.steps[1][1]
        reconstructed = 1 / (1 + np.exp(-(((x[test] - scaler.mean_) / scaler.scale_) @ estimator.coef_[0] + estimator.intercept_[0])))
        np.testing.assert_allclose(prob, reconstructed, rtol=1e-10)
        results[name] = dict(features=columns, scaler_mean=scaler.mean_.tolist(),
                             scaler_scale=scaler.scale_.tolist(), coefficient=estimator.coef_[0].tolist(),
                             intercept=float(estimator.intercept_[0]),
                             heldout_auc=float(roc_auc_score(y[test], prob)),
                             heldout_balanced_accuracy=float(balanced_accuracy_score(y[test], prob >= .5)))
    report = dict(research_only=True, source_doi="10.18112/openneuro.ds004504.v1.0.8",
                  target="AD versus FTD or healthy control", fit_count=len(fit), test_count=len(test),
                  warning="MMSE may contribute to diagnostic labels and inflate performance. No MRI is paired with this cohort.",
                  models=results)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "experiment.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(json.dumps({k: {m: v[m] for m in ("heldout_auc", "heldout_balanced_accuracy")}
                      for k,v in results.items()}, indent=2))


if __name__ == "__main__":
    main()
