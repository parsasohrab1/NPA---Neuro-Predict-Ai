"""Train and evaluate a subject-level ds004504 EEG baseline classifier.

Run from backend/:
    python -m app.services.eeg.train --data-dir ../data/external/on004504
"""

from __future__ import annotations

import argparse
import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from app.services.eeg.dataset import CLASS_NAMES, discover_recordings
from app.services.eeg.features import extract_spectral_features

LOGGER = logging.getLogger("neuropredict.eeg")


def build_dataset(data_dir: Path) -> tuple[np.ndarray, np.ndarray, list[str], list[str]]:
    recordings = discover_recordings(data_dir)
    features: list[np.ndarray] = []
    labels: list[str] = []
    subjects: list[str] = []
    feature_names: list[str] | None = None

    for recording in recordings:
        LOGGER.info("Extracting %s (%s)", recording.subject_id, recording.label)
        vector, names = extract_spectral_features(recording.path)
        if feature_names is None:
            feature_names = names
        elif names != feature_names:
            raise RuntimeError("Feature schema changed between recordings")
        features.append(vector)
        labels.append(recording.label)
        subjects.append(recording.subject_id)

    return np.vstack(features), np.asarray(labels), subjects, feature_names or []


def main() -> int:
    parser = argparse.ArgumentParser(description="Train an EEG research baseline on NEMAR on004504")
    parser.add_argument("--data-dir", type=Path, default=Path("../data/external/on004504"))
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/eeg_ds004504"))
    parser.add_argument("--test-size", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if not 0.1 <= args.test_size <= 0.4:
        parser.error("--test-size must be between 0.1 and 0.4")

    X, y, subjects, feature_names = build_dataset(args.data_dir)
    unique, counts = np.unique(y, return_counts=True)
    if len(unique) < 2 or np.min(counts) < 2:
        raise SystemExit(f"Not enough subjects per class for a stratified holdout: {dict(zip(unique, counts))}")

    indices = np.arange(len(y))
    train_idx, test_idx = train_test_split(
        indices, test_size=args.test_size, random_state=args.seed, stratify=y
    )
    # Each participant contributes exactly one row (enforced by discover_recordings),
    # so splitting rows is also a subject-level split.
    model = Pipeline([
        ("scale", StandardScaler()),
        ("classifier", SVC(kernel="rbf", class_weight="balanced", probability=True, random_state=args.seed)),
    ])
    model.fit(X[train_idx], y[train_idx])
    predictions = model.predict(X[test_idx])

    metrics = {
        "dataset": "NEMAR on004504 / OpenNeuro ds004504",
        "status": "research_baseline_not_clinically_validated",
        "trained_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_subjects_total": int(len(y)),
        "n_subjects_train": int(len(train_idx)),
        "n_subjects_test": int(len(test_idx)),
        "class_counts": {str(k): int(v) for k, v in zip(unique, counts)},
        "test_accuracy": float(accuracy_score(y[test_idx], predictions)),
        "test_macro_f1": float(f1_score(y[test_idx], predictions, average="macro")),
        "classification_report": classification_report(
            y[test_idx], predictions, labels=list(CLASS_NAMES), output_dict=True, zero_division=0
        ),
        "confusion_matrix_labels": list(CLASS_NAMES),
        "confusion_matrix": confusion_matrix(y[test_idx], predictions, labels=list(CLASS_NAMES)).tolist(),
        "test_subject_ids": [subjects[i] for i in test_idx],
        "feature_names": feature_names,
        "random_seed": args.seed,
        "split_method": "stratified_subject_level_holdout",
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": model, "feature_names": feature_names, "classes": list(model.classes_),
         "dataset": "on004504", "clinical_use": False},
        args.output_dir / "eeg_model.joblib",
    )
    (args.output_dir / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    LOGGER.info("Saved model and metrics to %s", args.output_dir)
    LOGGER.info("Holdout accuracy=%.3f macro-F1=%.3f", metrics["test_accuracy"], metrics["test_macro_f1"])
    LOGGER.warning("This small public dataset is research-only; results are not clinical performance estimates.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
