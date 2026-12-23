"""Subject-level baseline training and inference for EEG research features."""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

def train_evaluate(
    feature_table: pd.DataFrame,
    output_dir: str | Path,
    test_size: float = 0.25,
    random_state: int = 42,
) -> dict:
    """Train a scaled logistic-regression baseline using participant-level rows."""
    required = {"subject_id", "label"}
    if not required.issubset(feature_table.columns):
        raise ValueError(f"Feature table must contain columns: {sorted(required)}")
    if feature_table["subject_id"].duplicated().any():
        raise ValueError("Expected one row per participant; duplicate subject_id would cause leakage")
    feature_columns = [c for c in feature_table.columns if c not in required]
    if not feature_columns:
        raise ValueError("No EEG features found")
    if feature_table[feature_columns].isna().any().any():
        raise ValueError("EEG feature table contains missing values")
    labels = feature_table["label"].astype(str)
    counts = labels.value_counts()
    if len(counts) < 2 or int(counts.min()) < 2:
        raise ValueError("At least two diagnosis classes with two or more participants each are required")
    if not 0.1 <= test_size <= 0.5:
        raise ValueError("test_size must be between 0.1 and 0.5")
    test_count = int(np.ceil(len(feature_table) * test_size))
    if test_count < len(counts) or len(feature_table) - test_count < len(counts):
        raise ValueError("Not enough participants for a stratified train/test split")
    train_frame, test_frame = train_test_split(
        feature_table, test_size=test_size, random_state=random_state,
        stratify=labels,
    )
    x_train = train_frame[feature_columns].to_numpy(dtype=np.float64)
    x_test = test_frame[feature_columns].to_numpy(dtype=np.float64)
    y_train = train_frame["label"].astype(str).to_numpy()
    y_test = test_frame["label"].astype(str).to_numpy()
    estimator = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", LogisticRegression(
            max_iter=3000, class_weight="balanced", random_state=random_state,
        )),
    ])
    estimator.fit(x_train, y_train)
    predicted = estimator.predict(x_test)
    class_names = sorted(labels.unique().tolist())
    metrics = {
        "n_subjects": int(len(feature_table)),
        "n_train_subjects": int(len(train_frame)),
        "n_test_subjects": int(len(test_frame)),
        "classes": class_names,
        "accuracy": float(accuracy_score(y_test, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(y_test, predicted)),
        "macro_f1": float(f1_score(y_test, predicted, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_test, predicted, labels=class_names).tolist(),
        "classification_report": classification_report(
            y_test, predicted, labels=class_names, output_dict=True, zero_division=0,
        ),
        "split": "stratified participant-level holdout",
        "random_state": int(random_state),
        "test_subject_ids": sorted(test_frame["subject_id"].astype(str).tolist()),
        "train_subject_ids": sorted(train_frame["subject_id"].astype(str).tolist()),
        "research_only": True,
    }
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": estimator,
        "feature_columns": feature_columns,
        "classes": class_names,
        "dataset": "NEMAR on004504 / OpenNeuro ds004504",
        "research_only": True,
    }
    joblib.dump(artifact, destination / "eeg_on004504_logreg.joblib")
    (destination / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8",
    )
    return metrics

def predict_feature_row(model_path: str | Path, features: dict[str, float]) -> dict:
    """Predict a single already-extracted participant feature row."""
    artifact = joblib.load(model_path)
    columns = artifact["feature_columns"]
    missing = [name for name in columns if name not in features]
    if missing:
        raise ValueError(f"Missing EEG features: {missing}")
    values = np.asarray([[features[name] for name in columns]], dtype=np.float64)
    if not np.isfinite(values).all():
        raise ValueError("Prediction features must be finite")
    model = artifact["model"]
    probabilities = model.predict_proba(values)[0]
    return {
        "predicted_class": str(model.classes_[int(np.argmax(probabilities))]),
        "probabilities": {str(name): float(value) for name, value in zip(model.classes_, probabilities)},
        "research_only": True,
    }
