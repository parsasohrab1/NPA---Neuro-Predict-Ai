"""Train task-specific adaptations of NeuroPredict's neural architecture.

The original 50-input clinical model requires paired clinical measurements.
These research models use each UCI dataset's observed features only.
"""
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
from sklearn.model_selection import train_test_split, GroupShuffleSplit
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
# Import the architecture without loading any clinical checkpoint or credentials.
os.environ["SECRET_KEY"] = secrets.token_urlsafe(32)
os.environ["ENSEMBLE_MODEL_PATH"] = str(ROOT / "models/research_uci_neural/.no_clinical_checkpoint")
sys.path.insert(0, str(ROOT / "backend"))
from app.services.ai_model_service import MultiModalNeuralNetwork


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


uci = load_module(ROOT / "data/external/uci/loaders.py", "uci")
metrics = load_module(ROOT / "research/uci/train.py", "uci_metrics")
HIDDEN = [64, 32]


class ResearchNetwork(nn.Module):
    def __init__(self, input_dim, task):
        super().__init__()
        base = MultiModalNeuralNetwork(input_dim=input_dim, hidden_dims=HIDDEN)
        self.encoder = base.feature_extractor
        if task == "darwin":
            self.head = base.alzheimer_head
        elif task == "parkinsons":
            self.head = base.parkinson_head
        elif task == "parkinsons-telemonitoring":
            self.head = nn.Linear(HIDDEN[-1], 2)
        else:
            raise ValueError("Unknown task")

    def forward(self, x):
        return self.head(self.encoder(x))


def split_groups(y, groups, classification, seed):
    if classification:
        table = pd.DataFrame({"group":groups, "label":y}).drop_duplicates("group")
        train, test = train_test_split(table.group.to_numpy(), test_size=.25,
                                       stratify=table.label, random_state=seed)
        train_table = table[table.group.isin(train)]
        fit, val = train_test_split(train_table.group.to_numpy(), test_size=.2,
                                    stratify=train_table.label, random_state=seed+1)
    else:
        all_groups = np.arange(len(groups))
        train_ix, test_ix = next(GroupShuffleSplit(n_splits=1, test_size=.25, random_state=seed)
                                 .split(all_groups, groups=groups))
        train, test = groups.iloc[train_ix].unique(), groups.iloc[test_ix].unique()
        fit_ix, val_ix = next(GroupShuffleSplit(n_splits=1, test_size=.2, random_state=seed+1)
                              .split(train, groups=train))
        fit, val = train[fit_ix], train[val_ix]
    assert not (set(fit) & set(val) or set(fit) & set(test) or set(val) & set(test))
    return [np.flatnonzero(groups.isin(g)) for g in (fit, val, test)]


def weights(groups, labels=None):
    frame = pd.DataFrame({"group":np.asarray(groups)})
    counts = frame.groupby("group")["group"].transform("size").to_numpy()
    w = 1.0 / counts
    if labels is not None:
        group_labels = pd.DataFrame({"group":np.asarray(groups), "label":np.asarray(labels).reshape(-1)})
        by_class = group_labels.drop_duplicates("group").label.value_counts()
        w = w / group_labels.label.map(by_class).to_numpy()
    return torch.tensor(w / w.sum(), dtype=torch.float32)


def train(name, seed, output):
    torch.manual_seed(seed)
    np.random.seed(seed)
    x, y, groups = uci.load(name)
    classification = name != "parkinsons-telemonitoring"
    fit, val, test = split_groups(y, groups, classification, seed)
    scaler = StandardScaler().fit(x.iloc[fit])
    z = torch.tensor(scaler.transform(x), dtype=torch.float32)
    raw_y = np.asarray(y, dtype=np.float32)
    if classification:
        target = torch.tensor(raw_y.reshape(-1, 1))
        target_mean, target_scale = None, None
    else:
        target_mean = raw_y[fit].mean(axis=0)
        target_scale = raw_y[fit].std(axis=0)
        target_scale = np.where(target_scale > 0, target_scale, 1)
        target = torch.tensor((raw_y - target_mean) / target_scale)
    model = ResearchNetwork(x.shape[1], name)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.001, weight_decay=.01)

    def loss_at(indices):
        predicted = model(z[indices])
        truth = target[indices]
        losses = (nn.functional.binary_cross_entropy(predicted, truth, reduction="none")
                  if classification else (predicted - truth).square()).mean(dim=1)
        w = weights(groups.iloc[indices], raw_y[indices] if classification else None)
        return (losses * w).sum()

    best, best_state, best_epoch, stale = float("inf"), None, 0, 0
    for epoch in range(1, 251):
        model.train()
        optimizer.zero_grad()
        loss = loss_at(fit)
        loss.backward()
        optimizer.step()
        model.eval()
        with torch.no_grad():
            validation = float(loss_at(val))
        if not np.isfinite(validation):
            raise ValueError("Non-finite validation loss")
        if validation < best - 1e-5:
            best, best_state, best_epoch, stale = validation, copy.deepcopy(model.state_dict()), epoch, 0
        else:
            stale += 1
        if stale >= 30:
            break
    model.load_state_dict(best_state)
    model.eval()
    with torch.no_grad():
        predictions = model(z[test]).numpy()
    report = {"dataset":name, "research_only":True, "architecture":"NeuroPredict feature extractor and task head",
              "seed":seed, "best_epoch":best_epoch, "validation_loss":best,
              "archive_sha256":uci.MANIFEST[name]["sha256"], "license":uci.MANIFEST[name]["license"],
              "split":"25% held-out subject codes; 20% of remaining codes for early stopping",
              "subject_codes":{label:int(groups.iloc[ix].nunique()) for label,ix in
                               [("fit",fit),("validation",val),("test",test)]},
              "torch_version":torch.__version__, "hidden_dims":HIDDEN}
    if classification:
        sy, sp = metrics.grouped_classification(y.iloc[test], predictions[:, 0], groups.iloc[test])
        report["heldout_subject_metrics"] = metrics.class_metrics(sy, sp)
        report["heldout_ci"] = metrics.bootstrap_class(sy, sp, seed)
        if len(sy) < 20:
            report["warning"] = "Very small holdout; estimates and bootstrap intervals are unstable."
        targets = ["Alzheimer" if name == "darwin" else "Parkinson"]
    else:
        predicted = predictions * target_scale + target_mean
        actual = raw_y[test]
        targets = list(y.columns)
        errors = pd.DataFrame(np.abs(predicted - actual), columns=targets)
        errors["group"] = groups.iloc[test].to_numpy()
        report["heldout_subject_macro_mae"] = errors.groupby("group")[targets].mean().mean().to_dict()
    output.mkdir(parents=True, exist_ok=True)
    checkpoint = output / (name + ".pt")
    torch.save(model.state_dict(), checkpoint)
    metadata = {"format_version":1, "research_only":True, "dataset":name, "features":list(x.columns),
                "hidden_dims":HIDDEN, "targets":targets, "scaler_mean":scaler.mean_.tolist(),
                "scaler_scale":scaler.scale_.tolist(),
                "target_mean":target_mean.tolist() if target_mean is not None else None,
                "target_scale":target_scale.tolist() if target_scale is not None else None,
                "checkpoint_sha256":hashlib.sha256(checkpoint.read_bytes()).hexdigest()}
    (output / (name + ".metadata.json")).write_text(json.dumps(metadata, indent=2, allow_nan=False)+"\n")
    (output / (name + ".metrics.json")).write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["all", *uci.MANIFEST], default="all")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT / "models/research_uci_neural")
    args = parser.parse_args()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    for name in uci.MANIFEST if args.dataset == "all" else [args.dataset]:
        report = train(name, args.seed, args.output)
        print(name, json.dumps(report.get("heldout_subject_metrics", report.get("heldout_subject_macro_mae"))))


if __name__ == "__main__":
    main()
