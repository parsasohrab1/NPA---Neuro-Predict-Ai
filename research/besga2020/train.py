"""Train an AD-only research adaptation of the NeuroPredict 50-input encoder."""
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
import pandas as pd
import torch
from torch import nn
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

from features import FEATURE_VERSION, image_features, clinical_vector

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/external/besga2020"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
os.environ["ENSEMBLE_MODEL_PATH"] = str(ROOT / "models/research_besga2020/.no_clinical_checkpoint")
sys.path.insert(0, str(ROOT / "backend"))
from app.services.ai_model_service import MultiModalNeuralNetwork

HIDDEN = [256, 128, 64]
SLOTS = [0, *range(16, 48)]


class ADResearchNetwork(nn.Module):
    def __init__(self):
        super().__init__()
        base = MultiModalNeuralNetwork(input_dim=50, hidden_dims=HIDDEN)
        self.encoder = base.feature_extractor
        self.head = base.alzheimer_head

    def forward(self, x):
        return self.head(self.encoder(x))


def load_data(raw):
    assets = json.loads((DATA / "assets.json").read_text())
    for asset in assets:
        path = raw / asset["name"]
        if path.stat().st_size != asset["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != asset["sha256"]:
            raise ValueError("Asset checksum mismatch: " + asset["name"])
    table = pd.read_csv(raw / "participants.tsv", sep="\t")
    if len(table) != 78 or table.id.duplicated().any() or not table.ad.isin([0, 1]).all():
        raise ValueError("Unexpected participant table")
    images = []
    for row in table.itertuples():
        images.append(clinical_vector(row.Age, image_features(raw / (row.id + "_T1w.nii.gz"))))
    return np.stack(images), table


def transform(x, mean, scale):
    result = np.zeros((len(x), 50))
    # Standardize observed inputs only, leaving unobserved slots at zero.
    out = result.astype(np.float32)
    out[:, SLOTS] = (x - mean) / scale
    return out


def evaluate(y, p):
    spec = importlib.util.spec_from_file_location("metrics", ROOT / "research/uci/train.py")
    metrics = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(metrics)
    return metrics.class_metrics(y, p)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=DATA / "raw")
    parser.add_argument("--output", type=Path, default=ROOT / "models/research_besga2020")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.manual_seed(args.seed)
    torch.use_deterministic_algorithms(True)
    x, table = load_data(args.raw)
    y = table.ad.to_numpy(dtype=np.float32)
    # Stratify AD, bipolar and healthy controls to preserve the comparator mix.
    strata = np.where(table.ad == 1, "AD", np.where(table.bipolar == 1, "BD", "HC"))
    trainval, test = train_test_split(np.arange(len(y)), test_size=.2, stratify=strata, random_state=args.seed)
    fit, val = train_test_split(trainval, test_size=.25, stratify=strata[trainval], random_state=args.seed+1)
    assert not (set(fit) & set(val) or set(fit) & set(test) or set(val) & set(test))
    scaler = StandardScaler().fit(x[fit])
    z = torch.tensor(transform(x, scaler.mean_, scaler.scale_))
    target = torch.tensor(y).reshape(-1, 1)
    model = ADResearchNetwork()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, weight_decay=.01)
    best, state, epoch_best, stale = float("inf"), None, 0, 0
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
            best, state, epoch_best, stale = validation, copy.deepcopy(model.state_dict()), epoch, 0
        else:
            stale += 1
        if stale >= 25:
            break
    model.load_state_dict(state)
    model.eval()
    with torch.no_grad():
        prob = model(z[test]).numpy().ravel()
    baselines = {}
    for name, columns in [("age_only", [0]), ("mri_only", list(range(1, 33))), ("age_and_mri", list(range(33)))]:
        pipeline = StandardScaler().fit(x[fit][:, columns])
        estimator = LogisticRegression(C=.1, max_iter=5000, random_state=args.seed)
        estimator.fit(pipeline.transform(x[fit][:, columns]), y[fit])
        baselines[name] = evaluate(y[test], estimator.predict_proba(pipeline.transform(x[test][:, columns]))[:, 1])
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoint = args.output / "ad_research.pt"
    torch.save(model.state_dict(), checkpoint)
    metadata = {
        "research_only": True, "production_compatible": False, "feature_version": FEATURE_VERSION,
        "observed_slots": SLOTS, "hidden_dims": HIDDEN, "scaler_mean": scaler.mean_.tolist(),
        "scaler_scale": scaler.scale_.tolist(), "checkpoint_sha256": hashlib.sha256(checkpoint.read_bytes()).hexdigest(),
        "target": "AD versus bipolar disorder or healthy control", "seed": args.seed,
        "source_doi": "10.5281/zenodo.3935636", "torch_version": torch.__version__
    }
    report = {
        "research_only": True, "seed": args.seed, "best_epoch": epoch_best, "validation_loss": best,
        "split_counts": {"fit": len(fit), "validation": len(val), "test": len(test)},
        "test_class_counts": {str(k): int(v) for k, v in pd.Series(strata[test]).value_counts().items()},
        "neuro_predict_encoder_ad_head": evaluate(y[test], prob), "logistic_baselines": baselines,
        "warning": "Single small internal holdout. No external validation. Age and scanner confounding possible. No Parkinson labels."
    }
    (args.output / "metadata.json").write_text(json.dumps(metadata, indent=2, allow_nan=False) + "\n")
    (args.output / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    # Reload the actual saved weights and verify predictions.
    restored = ADResearchNetwork()
    restored.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    restored.eval()
    with torch.no_grad():
        np.testing.assert_allclose(restored(z[test]).numpy().ravel(), prob, rtol=1e-6, atol=1e-7)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
