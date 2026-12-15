"""Train research-only models on the verified UCI datasets.

Run from the repository root with scikit-learn, numpy and pandas installed.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (roc_auc_score, balanced_accuracy_score, confusion_matrix,
                             mean_absolute_error, mean_squared_error, r2_score)
from sklearn.model_selection import (train_test_split, GroupShuffleSplit, GroupKFold,
                                     StratifiedGroupKFold, GridSearchCV)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("uci_loaders", ROOT / "data/external/uci/loaders.py")
uci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uci)


def grouped_classification(y, prob, groups):
    frame = pd.DataFrame({"y": np.asarray(y), "p": prob, "group": np.asarray(groups)})
    grouped = frame.groupby("group", sort=True).agg({"y":"first", "p":"mean"})
    return grouped.y.to_numpy(), grouped.p.to_numpy()


def class_metrics(y, p):
    pred = (p >= .5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"auc": float(roc_auc_score(y, p)),
            "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
            "sensitivity": float(tp / (tp + fn)), "specificity": float(tn / (tn + fp))}


def bootstrap_class(y, p, seed, repeats=1000):
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(repeats):
        ix = rng.integers(0, len(y), size=len(y))
        if np.unique(y[ix]).size == 2:
            values.append(class_metrics(y[ix], p[ix]))
    return {"valid_resamples":len(values), "method":"subject bootstrap, percentile 95%",
            "intervals":{k:np.quantile([v[k] for v in values], [.025, .975]).tolist()
                         for k in ("auc", "balanced_accuracy")} if values else {}}


def export_model(pipe, columns, name, task, targets, seed):
    scaler, estimator = pipe.named_steps["scale"], pipe.named_steps["model"]
    return {"format_version":1, "dataset":name, "task":task, "targets":targets,
            "research_only":True, "seed":seed, "features":list(columns),
            "scaler":{"mean":scaler.mean_.tolist(), "scale":scaler.scale_.tolist()},
            "coef":estimator.coef_.tolist(), "intercept":np.asarray(estimator.intercept_).tolist(),
            "classes":estimator.classes_.tolist() if task == "classification" else None}


def train(name, seed, output):
    x, y, groups = uci.load(name)
    if not np.isfinite(x.to_numpy()).all():
        raise ValueError(f"{name}: non-finite features")
    classification = name != "parkinsons-telemonitoring"
    if classification:
        group_labels = pd.DataFrame({"group":groups, "y":y})
        if group_labels.groupby("group").y.nunique().max() != 1:
            raise ValueError("A subject has inconsistent class labels")
        unique = group_labels.drop_duplicates("group")
        train_groups, test_groups = train_test_split(
            unique.group.to_numpy(), test_size=.25, random_state=seed, stratify=unique.y)
        train_idx = np.flatnonzero(groups.isin(train_groups))
        test_idx = np.flatnonzero(groups.isin(test_groups))
        cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=seed)
        estimator = LogisticRegression(max_iter=5000, class_weight="balanced", random_state=seed)
        grid, scoring = {"model__C":[.001, .01, .1, 1, 10]}, "roc_auc"
    else:
        splitter = GroupShuffleSplit(n_splits=1, test_size=.25, random_state=seed)
        train_idx, test_idx = next(splitter.split(x, y, groups))
        cv = GroupKFold(n_splits=4)
        estimator = Ridge()
        grid, scoring = {"model__alpha":[.1, 1, 10, 100, 1000]}, "neg_mean_absolute_error"
    train_group_set, test_group_set = set(groups.iloc[train_idx]), set(groups.iloc[test_idx])
    assert not train_group_set.intersection(test_group_set)
    pipe = Pipeline([("scale", StandardScaler()), ("model", estimator)])
    search = GridSearchCV(pipe, grid, scoring=scoring, cv=cv, n_jobs=1, error_score="raise")
    search.fit(x.iloc[train_idx], y.iloc[train_idx], groups=groups.iloc[train_idx])
    fitted = search.best_estimator_
    report = {"dataset":name, "research_only":True, "seed":seed,
              "archive_sha256":uci.MANIFEST[name]["sha256"], "license":uci.MANIFEST[name]["license"],
              "split":"fixed 25% held-out subjects; 4-fold group CV on training subjects",
              "train_rows":len(train_idx), "test_rows":len(test_idx),
              "train_subject_codes":len(train_group_set), "test_subject_codes":len(test_group_set),
              "best_parameters":search.best_params_, "cv_scoring":scoring,
              "best_cv_score":float(search.best_score_),
              "versions":{"python":platform.python_version(), "sklearn":sklearn.__version__,
                          "numpy":np.__version__, "pandas":pd.__version__}}
    if classification:
        prob = fitted.predict_proba(x.iloc[test_idx])[:, 1]
        sy, sp = grouped_classification(y.iloc[test_idx], prob, groups.iloc[test_idx])
        report["heldout_subject_metrics"] = class_metrics(sy, sp)
        report["heldout_ci"] = bootstrap_class(sy, sp, seed)
        report["aggregation"] = "mean probability per subject code; threshold 0.5"
        if len(test_group_set) < 20:
            report["warning"] = "Very small holdout; bootstrap intervals can be degenerate and overoptimistic."
        targets = ["Alzheimer" if name == "darwin" else "Parkinson"]
    else:
        pred = fitted.predict(x.iloc[test_idx])
        actual = y.iloc[test_idx].to_numpy()
        targets = list(y.columns)
        report["heldout_row_metrics"] = {
            col:{"mae":float(mean_absolute_error(actual[:, i], pred[:, i])),
                 "rmse":float(np.sqrt(mean_squared_error(actual[:, i], pred[:, i]))),
                 "r2":float(r2_score(actual[:, i], pred[:, i]))}
            for i, col in enumerate(targets)}
        errors = pd.DataFrame(np.abs(actual - pred), columns=targets)
        errors["group"] = groups.iloc[test_idx].to_numpy()
        subject_errors = errors.groupby("group")[targets].mean().to_numpy()
        rng = np.random.default_rng(seed)
        boot = np.asarray([subject_errors[rng.integers(0, len(subject_errors), len(subject_errors))].mean(axis=0)
                           for _ in range(1000)])
        report["heldout_subject_macro_mae"] = {
            col:{"mae":float(subject_errors[:, i].mean()),
                 "ci95":np.quantile(boot[:, i], [.025,.975]).tolist()} for i,col in enumerate(targets)}
    model = export_model(fitted, x.columns, name, "classification" if classification else "regression", targets, seed)
    output.mkdir(parents=True, exist_ok=True)
    (output / (name + ".model.json")).write_text(json.dumps(model, allow_nan=False, indent=2) + "\n")
    (output / (name + ".metrics.json")).write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
    # Verify the exported representation against the fitted estimator.
    spec = importlib.util.spec_from_file_location("uci_predict", ROOT / "research/uci/predict.py")
    inference = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inference)
    exported = inference.predict(output / (name + ".model.json"), x.iloc[test_idx])
    reference = fitted.predict_proba(x.iloc[test_idx])[:, 1] if classification else fitted.predict(x.iloc[test_idx])
    np.testing.assert_allclose(exported, reference, rtol=1e-8, atol=1e-8)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", choices=["all", *uci.MANIFEST], default="all")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT / "models/research_uci")
    args = parser.parse_args()
    for name in uci.MANIFEST if args.dataset == "all" else [args.dataset]:
        report = train(name, args.seed, args.output)
        print(name, json.dumps(report.get("heldout_subject_metrics", report.get("heldout_subject_macro_mae"))))


if __name__ == "__main__":
    main()
