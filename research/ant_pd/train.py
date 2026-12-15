"""Research-only PD classification on paired first-session MRI and clinical data."""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import secrets
import sys

import numpy as np
import torch
from torch import nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
os.environ["ENSEMBLE_MODEL_PATH"] = str(ROOT / "models/research_ant_pd/.no_clinical_checkpoint")
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "research/besga2020"))
from features import image_features, FEATURE_VERSION
from app.services.ai_model_service import MultiModalNeuralNetwork

SLOTS = [0, 1, 2, 4, *range(16, 48)]


class PDResearchNetwork(nn.Module):
    def __init__(self):
        super().__init__()
        base = MultiModalNeuralNetwork(input_dim=50, hidden_dims=[256, 128, 64])
        self.encoder = base.feature_extractor
        self.head = base.parkinson_head

    def forward(self, x):
        return self.head(self.encoder(x))


def transform(x, mean, scale):
    out = np.zeros((len(x), 50), dtype=np.float32)
    out[:, SLOTS] = (x - mean) / scale
    return out


def evaluate(y, prob):
    tn, fp, fn, tp = confusion_matrix(y, prob >= .5, labels=[0, 1]).ravel()
    return dict(auc=float(roc_auc_score(y, prob)), balanced_accuracy=float(balanced_accuracy_score(y, prob >= .5)),
                sensitivity=float(tp / (tp + fn)), specificity=float(tn / (tn + fp)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=ROOT / "data/external/ant_pd/raw")
    parser.add_argument("--output", type=Path, default=ROOT / "models/research_ant_pd")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.manual_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    rows = json.loads((args.raw / "clinical.json").read_text())
    complete = [r for r in rows if r["education_years"] is not None]
    x = np.stack([np.concatenate(([r["age"], float(r["gender"] == "Male"), r["education_years"], r["moca"]],
                                  image_features(args.raw / (r["subject"] + ".nii.gz"))))
                  for r in complete]).astype(np.float32)
    y = np.array([r["parkinson"] for r in complete], dtype=np.float32)
    assert len(set(r["subject"] for r in complete)) == len(complete)
    trainval, test = train_test_split(np.arange(len(y)), test_size=.2, stratify=y, random_state=args.seed)
    fit, val = train_test_split(trainval, test_size=.25, stratify=y[trainval], random_state=args.seed+1)
    assert not (set(fit) & set(val) or set(fit) & set(test) or set(val) & set(test))
    scaler = StandardScaler().fit(x[fit])
    z = torch.tensor(transform(x, scaler.mean_, scaler.scale_))
    target = torch.tensor(y).reshape(-1, 1)
    model = PDResearchNetwork()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, weight_decay=.01)
    best, state, best_epoch, stale = float("inf"), None, 0, 0
    for epoch in range(1, 251):
        model.train()
        optimizer.zero_grad()
        loss = nn.functional.binary_cross_entropy(model(z[fit]), target[fit])
        loss.backward()
        optimizer.step()
        model.eval()
        with torch.no_grad():
            validation = float(nn.functional.binary_cross_entropy(model(z[val]), target[val]))
        if not np.isfinite(validation):
            raise ValueError("Non-finite validation loss")
        if validation < best - 1e-5:
            best, state, best_epoch, stale = validation, copy.deepcopy(model.state_dict()), epoch, 0
        else:
            stale += 1
        if stale >= 25:
            break
    model.load_state_dict(state)
    model.eval()
    with torch.no_grad():
        prob = model(z[test]).numpy().ravel()
    baselines = {}
    for name, cols in [("clinical_only", list(range(4))), ("mri_only", list(range(4, 36))),
                       ("clinical_and_mri", list(range(36)))]:
        scale = StandardScaler().fit(x[fit][:, cols])
        estimator = LogisticRegression(C=.1, max_iter=5000, random_state=args.seed)
        estimator.fit(scale.transform(x[fit][:, cols]), y[fit])
        baselines[name] = evaluate(y[test], estimator.predict_proba(scale.transform(x[test][:, cols]))[:, 1])
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / "pd_research.pt"
    torch.save(model.state_dict(), checkpoint)
    metadata = dict(research_only=True, production_compatible=False, feature_version=FEATURE_VERSION,
                    observed_slots=SLOTS, clinical_features=["age", "gender_encoded", "education_years", "moca_score"],
                    scaler_mean=scaler.mean_.tolist(), scaler_scale=scaler.scale_.tolist(),
                    checkpoint_sha256=hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
                    source_doi="10.18112/openneuro.ds001907.v2.0.3", seed=args.seed)
    report = dict(research_only=True, seed=args.seed, best_epoch=best_epoch, validation_loss=best,
                  excluded_missing_education=len(rows)-len(complete),
                  split_counts=dict(fit=len(fit), validation=len(val), test=len(test)),
                  neuro_predict_encoder_pd_head=evaluate(y[test], prob), logistic_baselines=baselines,
                  warning="Small single-site internal holdout. No external validation. Scanner and cognitive confounding possible.")
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n")
    (args.output / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    restored = PDResearchNetwork()
    restored.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    restored.eval()
    with torch.no_grad():
        np.testing.assert_allclose(restored(z[test]).numpy().ravel(), prob, rtol=1e-6, atol=1e-7)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
