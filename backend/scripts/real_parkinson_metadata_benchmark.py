#!/usr/bin/env python
"""Exploratory real-cohort metadata benchmark; not a diagnostic model."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RepeatedStratifiedKFold
from sklearn.metrics import balanced_accuracy_score, f1_score, roc_auc_score, confusion_matrix

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "data/raw/parkinson_ds005892/participants.tsv"
OUT = ROOT / "models/validation/real_parkinson_metadata_benchmark.json"
df = pd.read_csv(SRC, sep="\t").replace({"group": {"HC": "Control"}})
if df.participant_id.duplicated().any():
    raise SystemExit("Duplicate participant IDs; refusing non-independent split")

tasks = {
    "parkinson_vs_control": (df.copy(), {"Control": 0, "PD-NC": 1, "PD-MCI": 1}),
    "pd_mci_vs_pd_nc": (df[df.group.isin(["PD-NC", "PD-MCI"])].copy(), {"PD-NC": 0, "PD-MCI": 1}),
}
results = {}
for name, (part, mapping) in tasks.items():
    part["target"] = part.group.map(mapping)
    X, y = part[["age", "sex"]], part.target.astype(int).to_numpy()
    if len(np.unique(y)) != 2 or np.bincount(y).min() < 5:
        results[name] = {"status": "insufficient_class_support", "n": int(len(part))}
        continue
    prep = ColumnTransformer([
        ("age", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), ["age"]),
        ("sex", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), ["sex"]),
    ])
    model = Pipeline([("prep", prep), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced"))])
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=42)
    rows = []
    for tr, te in cv.split(X, y):
        model.fit(X.iloc[tr], y[tr])
        prob = model.predict_proba(X.iloc[te])[:, 1]
        pred = (prob >= .5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y[te], pred, labels=[0, 1]).ravel()
        rows.append({
            "balanced_accuracy": float(balanced_accuracy_score(y[te], pred)),
            "f1": float(f1_score(y[te], pred, zero_division=0)),
            "auc": float(roc_auc_score(y[te], prob)) if len(np.unique(y[te])) == 2 else None,
            "sensitivity": float(tp/(tp+fn)) if tp+fn else None,
            "specificity": float(tn/(tn+fp)) if tn+fp else None,
        })
    metrics = {}
    for key in rows[0]:
        vals = [r[key] for r in rows if r[key] is not None]
        metrics[key] = {"mean": float(np.mean(vals)), "std": float(np.std(vals, ddof=1))}
    results[name] = {
        "n": int(len(part)),
        "class_counts": {str(k): int(v) for k, v in part.group.value_counts().items()},
        "features": ["age", "sex"],
        "validation": "10x repeated stratified 5-fold cross-validation",
        "metrics": metrics,
    }

payload = {
    "dataset": "OpenNeuro ds005892",
    "doi": "10.18112/openneuro.ds005892.v1.0.0",
    "license": "CC0-1.0",
    "data_type": "real participant metadata",
    "n_participants": int(len(df)),
    "group_counts": {str(k): int(v) for k, v in df.group.value_counts().items()},
    "limitations": [
        "Exploratory single-cohort benchmark; small sample.",
        "Features are age and sex only; no MRI image features or biomarkers.",
        "Not a clinical diagnostic model and not evidence of TRL 5.",
        "Repeated CV folds overlap; metrics are descriptive, not external validation."
    ],
    "tasks": results,
}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(payload, indent=2), encoding="utf-8")
print(json.dumps(payload, indent=2))
