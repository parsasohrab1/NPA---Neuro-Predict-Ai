#!/usr/bin/env python3
"""Laboratory breadboard for TRL 4.

EU/NASA TRL 4 is component validation in a laboratory, not in a relevant
clinical environment (that is TRL 5). This script runs the integrated
feature schema, patient-level split, deep model, classical baselines,
calibration, subgroup metrics, checkpoint reload, and drift reference on a
controlled synthetic cohort. It does not activate a clinical model and it
must not be cited as clinical performance.
"""
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import roc_auc_score, confusion_matrix
from sklearn.model_selection import GroupShuffleSplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.ai_model_service import MultiModalNeuralNetwork
from app.services.feature_preprocessing import (
    FEATURE_NAMES,
    fit_training_scaler,
    frame_matrix,
    load_preprocessing,
    save_preprocessing,
    transform_vector,
)
from app.services.training.baseline_trainer import BaselineTrainer
from app.services.training.drift_monitor import DriftMonitor
from app.services.training.validator import ClinicalValidator

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("trl4")

DEFAULT_DATA = ROOT / "data" / "synthetic" / "large" / "generated" / "synthetic_patients_complete.csv"
EVIDENCE_PATH = ROOT / "models" / "validation" / "laboratory_trl4.json"
CHECKPOINT = ROOT / "models" / "laboratory" / "trl4_breadboard.pth"
DRIFT_PATH = ROOT / "models" / "laboratory" / "drift_state.json"
REGISTRY = ROOT / "models" / "registry.json"


def _auc(y, p):
    if len(np.unique(y)) < 2:
        return None
    return float(roc_auc_score(y, p))


def _bootstrap_auc_low(y, p, rng, n=400):
    scores = []
    y = np.asarray(y)
    p = np.asarray(p)
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        if len(np.unique(y[idx])) < 2:
            continue
        scores.append(roc_auc_score(y[idx], p[idx]))
    if not scores:
        return None
    return float(np.percentile(scores, 2.5))


def _operating_point(y, p, threshold=0.5):
    pred = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    sens = float(tp / (tp + fn)) if (tp + fn) else 0.0
    spec = float(tn / (tn + fp)) if (tn + fp) else 0.0
    return sens, spec


def _subgroup_gap(y, p, groups):
    aucs = {}
    for name in sorted(set(groups)):
        mask = groups == name
        if mask.sum() < 15 or len(np.unique(y[mask])) < 2:
            continue
        aucs[str(name)] = _auc(y[mask], p[mask])
    if len(aucs) < 2:
        return {"groups": aucs, "gap": None}
    vals = list(aucs.values())
    return {"groups": aucs, "gap": float(max(vals) - min(vals))}


def _train_network(model, x, y_alz, y_park, epochs, batch, seed):
    torch.manual_seed(seed)
    n_pos_a = max(float((y_alz == 1).sum()), 1.0)
    n_neg_a = max(float((y_alz == 0).sum()), 1.0)
    n_pos_p = max(float((y_park == 1).sum()), 1.0)
    n_neg_p = max(float((y_park == 0).sum()), 1.0)
    w_a = n_neg_a / n_pos_a
    w_p = n_neg_p / n_pos_p
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    xt = torch.from_numpy(np.asarray(x, dtype=np.float32))
    ya = torch.from_numpy(np.asarray(y_alz, dtype=np.float32)).unsqueeze(1)
    yp = torch.from_numpy(np.asarray(y_park, dtype=np.float32)).unsqueeze(1)
    model.train()
    for epoch in range(epochs):
        perm = torch.randperm(len(xt))
        total = 0.0
        steps = 0
        for start in range(0, len(xt) - batch + 1, batch):
            idx = perm[start:start + batch]
            opt.zero_grad()
            pred_a, pred_p = model(xt[idx])
            loss = (
                torch.nn.functional.binary_cross_entropy(
                    pred_a, ya[idx], weight=torch.where(ya[idx] == 1, w_a, 1.0)
                )
                + torch.nn.functional.binary_cross_entropy(
                    pred_p, yp[idx], weight=torch.where(yp[idx] == 1, w_p, 1.0)
                )
            )
            loss.backward()
            opt.step()
            total += float(loss.item())
            steps += 1
        logger.info("epoch %s/%s loss %.4f", epoch + 1, epochs, total / max(steps, 1))
    model.eval()


def _predict(model, x):
    model.eval()
    preds_a, preds_p = [], []
    with torch.no_grad():
        xt = torch.from_numpy(np.asarray(x, dtype=np.float32))
        for start in range(0, len(xt), 256):
            a, p = model(xt[start:start + 256])
            preds_a.append(a.squeeze(1).numpy())
            preds_p.append(p.squeeze(1).numpy())
    return np.concatenate(preds_a), np.concatenate(preds_p)


def _disease_block(name, y, deep_p, baseline, subgroups, rng, validator):
    sens, spec = _operating_point(y, deep_p)
    cal = validator.compute_calibration(y, deep_p)
    return {
        "n_test": int(len(y)),
        "n_positive_test": int(y.sum()),
        "auc": _auc(y, deep_p),
        "auc_ci_low": _bootstrap_auc_low(y, deep_p, rng),
        "sensitivity": sens,
        "specificity": spec,
        "ece": cal.get("expected_calibration_error"),
        "baseline_auc": {
            key: value["auc_roc"] for key, value in baseline.items()
        },
        "subgroup": {
            "sex": _subgroup_gap(y, deep_p, subgroups["sex"]),
            "age_band": _subgroup_gap(y, deep_p, subgroups["age_band"]),
        },
    }


def run(data_path: Path, rows: int, epochs: int, seed: int) -> dict:
    df = pd.read_csv(data_path)
    if len(df) > rows:
        df = df.sample(n=rows, random_state=seed).reset_index(drop=True)
    df["gender"] = df["gender"].astype(str).str.lower()
    diagnosis = df["diagnosis"].astype(str).str.lower()
    y_alz = (diagnosis == "alzheimer").to_numpy(dtype=np.float32)
    y_park = (diagnosis == "parkinson").to_numpy(dtype=np.float32)
    patient_ids = df["patient_id"].astype(str).to_numpy()
    raw = frame_matrix(df)

    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    train_idx, test_idx = next(gss.split(raw, y_alz, groups=patient_ids))
    leakage = not set(patient_ids[train_idx]).isdisjoint(set(patient_ids[test_idx]))
    if leakage:
        raise RuntimeError("Patient leakage between laboratory train and test")

    scaler, scaled = fit_training_scaler(raw, train_idx)
    x_train, x_test = scaled[train_idx], scaled[test_idx]
    age_band = np.where(df["age"].to_numpy()[test_idx] >= 65, "65_plus", "under_65")
    subgroups = {"sex": df["gender"].to_numpy()[test_idx], "age_band": age_band}

    model = MultiModalNeuralNetwork(input_dim=len(FEATURE_NAMES))
    _train_network(
        model,
        x_train,
        y_alz[train_idx],
        y_park[train_idx],
        epochs=epochs,
        batch=64,
        seed=seed,
    )
    deep_alz, deep_park = _predict(model, x_test)

    baselines = BaselineTrainer(random_seed=seed)
    base_alz = baselines.fit_and_evaluate(
        x_train, y_alz[train_idx].astype(int), x_test, y_alz[test_idx].astype(int), "alzheimer"
    )
    base_park = baselines.fit_and_evaluate(
        x_train, y_park[train_idx].astype(int), x_test, y_park[test_idx].astype(int), "parkinson"
    )
    validator = ClinicalValidator()
    rng = np.random.default_rng(seed)
    diseases = {
        "alzheimer": _disease_block("alzheimer", y_alz[test_idx], deep_alz, base_alz, subgroups, rng, validator),
        "parkinson": _disease_block("parkinson", y_park[test_idx], deep_park, base_park, subgroups, rng, validator),
    }

    CHECKPOINT.parent.mkdir(parents=True, exist_ok=True)
    torch.save(model.state_dict(), CHECKPOINT)
    save_preprocessing(CHECKPOINT, scaler)
    reloaded = MultiModalNeuralNetwork(input_dim=len(FEATURE_NAMES))
    reloaded.load_state_dict(torch.load(CHECKPOINT, map_location="cpu", weights_only=True))
    reloaded.eval()
    center_scale = load_preprocessing(CHECKPOINT)
    smoke_vec = transform_vector(raw[test_idx[0]], center_scale)
    with torch.no_grad():
        smoke_a, smoke_p = reloaded(torch.from_numpy(smoke_vec).unsqueeze(0))
    smoke_ok = bool(torch.isfinite(smoke_a).all() and torch.isfinite(smoke_p).all())

    version = "trl4-laboratory-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    drift = DriftMonitor(DRIFT_PATH)
    ref_n = min(500, len(train_idx))
    drift.set_reference_distribution(
        model_version=version,
        features=x_train[:ref_n],
        feature_names=list(FEATURE_NAMES),
        baseline_metrics={
            "alzheimer_auc": diseases["alzheimer"]["auc"],
            "parkinson_auc": diseases["parkinson"]["auc"],
            "scope": "laboratory",
        },
    )

    registry = {"models": [], "current_model": None}
    if REGISTRY.exists():
        registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    registry["laboratory_model"] = {
        "version": version,
        "scope": "laboratory",
        "data_source": "laboratory_synthetic",
        "model_path": str(CHECKPOINT.relative_to(ROOT)).replace("\\", "/"),
        "not_for_clinical_use": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    registry.setdefault("models", [])
    registry.setdefault("current_model", None)
    REGISTRY.write_text(json.dumps(registry, indent=2) + "\n", encoding="utf-8")

    evidence = {
        "trl": 4,
        "environment": "laboratory",
        "data_source": "laboratory_synthetic",
        "claim_scope": "Component validation on a controlled synthetic cohort. Not clinical validation, not TRL 5.",
        "not_clinical_validation": True,
        "source_csv": str(data_path.relative_to(ROOT)).replace("\\", "/"),
        "rows_used": int(len(df)),
        "n_patients": int(pd.Series(patient_ids).nunique()),
        "n_train": int(len(train_idx)),
        "n_test": int(len(test_idx)),
        "split_method": "group_by_patient_id",
        "patient_leakage": False,
        "seed": seed,
        "epochs": epochs,
        "architecture": "MultiModalNeuralNetwork",
        "input_dim": len(FEATURE_NAMES),
        "diseases": diseases,
        "checkpoint": str(CHECKPOINT.relative_to(ROOT)).replace("\\", "/"),
        "checkpoint_reloaded": True,
        "preprocessing_sidecar": True,
        "integration_smoke_finite": smoke_ok,
        "drift_reference": str(DRIFT_PATH.relative_to(ROOT)).replace("\\", "/"),
        "drift_reference_version": version,
        "drift_reference_rows": ref_n,
        "clinical_model_activated": False,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
    EVIDENCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_PATH.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    logger.info("Wrote %s", EVIDENCE_PATH)
    return evidence


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Run the TRL 4 laboratory breadboard")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--rows", type=int, default=3000)
    parser.add_argument("--epochs", type=int, default=12)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    evidence = run(args.data, args.rows, args.epochs, args.seed)
    for name, block in evidence["diseases"].items():
        logger.info(
            "%s AUC=%.3f CI_low=%s ECE=%s sens=%.2f spec=%.2f",
            name, block["auc"], block["auc_ci_low"], block["ece"],
            block["sensitivity"], block["specificity"],
        )


if __name__ == "__main__":
    main()
