#!/usr/bin/env python
"""Internal evaluation of the Parkinson vs control demographic baseline."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/raw/parkinson_ds005892/participants.tsv"
OUT = ROOT / "models/validation/parkinson_internal_evaluation.json"
SOURCE_SHA256 = "e82591daf4bfc74264e0b3bf261299563523bc2570e0abefda3454247c0fc8ff"
LABELS = {"HC": 0, "Control": 0, "PD-NC": 1, "PD-MCI": 1}
REPEATS = 10
FOLDS = 5


def summarize(y, scores):
    """Use one mean out-of-fold score per participant, never 10 independent rows."""
    if len(y) == 0:
        return {"n": 0}
    tn, fp, fn, tp = confusion_matrix(y, scores >= 0.5, labels=[0, 1]).ravel()
    bins = []
    for lower, upper in [(0, 1 / 3), (1 / 3, 2 / 3), (2 / 3, 1)]:
        mask = (scores >= lower) & ((scores < upper) if upper < 1 else (scores <= 1))
        if mask.any():
            bins.append(
                {
                    "lower": lower,
                    "upper": upper,
                    "n": int(mask.sum()),
                    "mean_score": float(scores[mask].mean()),
                    "observed_fraction": float(y[mask].mean()),
                }
            )
    return {
        "n": len(y),
        "cases": int(y.sum()),
        "controls": int(len(y) - y.sum()),
        "sensitivity": float(tp / (tp + fn)) if tp + fn else None,
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "auc": float(roc_auc_score(y, scores)) if len(np.unique(y)) == 2 else None,
        "brier": float(brier_score_loss(y, scores, pos_label=1)),
        "mean_score": float(scores.mean()),
        "observed_fraction": float(y.mean()),
        "calibration_bins": bins,
    }


def evaluate(df):
    ids = df.participant_id.astype("string").str.strip()
    if ids.isna().any() or ids.eq("").any() or ids.duplicated().any():
        raise ValueError("A unique, nonempty ID is required for every participant")
    y = df.group.map(LABELS)
    if y.isna().any() or y.nunique() != 2 or y.value_counts().min() < FOLDS:
        raise ValueError("Unknown group or insufficient support for stratification")
    if not df.sex.isin(["F", "M"]).all() or not df.age.between(0, 120).all():
        raise ValueError("Unexpected age or sex in this release")
    y = y.to_numpy(dtype=int)
    features = df[["age", "sex"]]
    model = make_pipeline(
        ColumnTransformer(
            [
                ("age", StandardScaler(), ["age"]),
                ("sex", OneHotEncoder(handle_unknown="ignore"), ["sex"]),
            ]
        ),
        LogisticRegression(max_iter=2000, class_weight="balanced"),
    )
    splitter = RepeatedStratifiedKFold(n_splits=FOLDS, n_repeats=REPEATS, random_state=42)
    held_out = np.full((REPEATS, len(y)), np.nan)
    for index, (train, test) in enumerate(splitter.split(features, y)):
        if set(ids.iloc[train]).intersection(ids.iloc[test]):
            raise ValueError("Participant overlap between training and test")
        model.fit(features.iloc[train], y[train])
        held_out[index // FOLDS, test] = model.predict_proba(features.iloc[test])[:, 1]
    if not np.isfinite(held_out).all():
        raise ValueError("Missing out-of-fold predictions")
    scores = held_out.mean(axis=0)
    groups = {"age_under_65": df.age < 65, "age_65_plus": df.age >= 65, "sex_F": df.sex == "F", "sex_M": df.sex == "M"}
    return {
        "overall": summarize(y, scores),
        "subgroups": {name: summarize(y[mask], scores[mask]) for name, mask in groups.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SRC)
    args = parser.parse_args()
    if hashlib.sha256(args.source.read_bytes()).hexdigest() != SOURCE_SHA256:
        raise SystemExit("Expected the unmodified ds005892 v1.0.0 participants.tsv")
    report = {
        "dataset": "OpenNeuro ds005892 v1.0.0",
        "doi": "10.18112/openneuro.ds005892.v1.0.0",
        "sha256": SOURCE_SHA256,
        "license": "CC0-1.0",
        "sklearn": sklearn.__version__,
        "task": "PD-NC or PD-MCI versus healthy control",
        "model": "Balanced logistic regression using age and sex only",
        "validation": "Internal only. Mean of 10 out-of-fold scores per participant, 5 folds, seed 42.",
        "threshold": 0.5,
        "warning": "Small case-control sample. No external validation or clinical risk calibration.",
        **evaluate(pd.read_csv(args.source, sep="\t")),
    }
    OUT.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
