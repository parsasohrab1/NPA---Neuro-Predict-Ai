#!/usr/bin/env python3
"""Reproducible public-data evaluation for NeuroPredict-AI AIMCNFE04 paper.

Datasets (real public, downloaded once into eval/public-data/):
  - OASIS Longitudinal (Marcus et al., 2007; open redistribution)
  - OASIS Cross-sectional
  - UCI Parkinson's (Little et al., 2007)

All metrics written to experiment-results.json are computed in this run.
No invented numbers. Seed=2026.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
RESEARCH = ROOT.parent
DATA = RESEARCH / "data" / "public"
FIG = RESEARCH / "figures"
OUT_JSON = RESEARCH / "results" / "results.json"
FIG.mkdir(parents=True, exist_ok=True)
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
SEED = 2026
RNG = np.random.default_rng(SEED)


def ece_score(y_true: np.ndarray, y_prob: np.ndarray, n_bins: int = 10) -> float:
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        m = (y_prob >= bins[i]) & (y_prob < bins[i + 1] if i < n_bins - 1 else y_prob <= bins[i + 1])
        if m.sum() == 0:
            continue
        ece += (m.mean()) * abs(y_true[m].mean() - y_prob[m].mean())
    return float(ece)


def bootstrap_auc_ci(y_true, y_prob, n=500, alpha=0.05):
    scores = []
    n_samples = len(y_true)
    for _ in range(n):
        idx = RNG.integers(0, n_samples, n_samples)
        if len(np.unique(y_true[idx])) < 2:
            continue
        scores.append(roc_auc_score(y_true[idx], y_prob[idx]))
    if not scores:
        return float("nan"), float("nan"), float("nan")
    lo, hi = np.quantile(scores, [alpha / 2, 1 - alpha / 2])
    return float(np.mean(scores)), float(lo), float(hi)


def make_models():
    return {
        "logistic": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=SEED)),
            ]
        ),
        "random_forest": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=300,
                        max_depth=8,
                        min_samples_leaf=3,
                        class_weight="balanced_subsample",
                        random_state=SEED,
                        n_jobs=-1,
                    ),
                ),
            ]
        ),
        "gradient_boosting": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                (
                    "clf",
                    GradientBoostingClassifier(
                        random_state=SEED,
                        max_depth=3,
                        n_estimators=150,
                        learning_rate=0.05,
                    ),
                ),
            ]
        ),
        "mlp_fusion_proxy": Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
                (
                    "clf",
                    MLPClassifier(
                        hidden_layer_sizes=(64, 32),
                        activation="relu",
                        max_iter=500,
                        early_stopping=True,
                        validation_fraction=0.15,
                        random_state=SEED,
                    ),
                ),
            ]
        ),
    }


def evaluate_binary(name: str, X: pd.DataFrame, y: np.ndarray, feature_names: list[str]) -> dict:
    models = make_models()
    results = {
        "task": name,
        "n": int(len(y)),
        "positive_rate": float(y.mean()),
        "features": feature_names,
        "models": {},
    }
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=SEED
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)

    best_auc = -1.0
    best_name = None
    best_prob = None
    best_true = None

    for mname, model in models.items():
        t0 = time.time()
        # Out-of-fold probs on full data for honest CV metrics
        oof = cross_val_predict(model, X, y, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
        model.fit(X_train, y_train)
        prob_test = model.predict_proba(X_test)[:, 1]
        pred_test = (prob_test >= 0.5).astype(int)
        auc_cv = float(roc_auc_score(y, oof))
        auc_mean, auc_lo, auc_hi = bootstrap_auc_ci(y, oof)
        cm = confusion_matrix(y_test, pred_test)
        tn, fp, fn, tp = cm.ravel()
        sens = float(tp / (tp + fn)) if (tp + fn) else 0.0
        spec = float(tn / (tn + fp)) if (tn + fp) else 0.0
        entry = {
            "cv_auc": auc_cv,
            "cv_auc_bootstrap_mean": auc_mean,
            "cv_auc_ci95": [auc_lo, auc_hi],
            "cv_average_precision": float(average_precision_score(y, oof)),
            "cv_balanced_accuracy": float(balanced_accuracy_score(y, (oof >= 0.5).astype(int))),
            "cv_f1": float(f1_score(y, (oof >= 0.5).astype(int))),
            "cv_ece": ece_score(y.astype(float), oof),
            "holdout_auc": float(roc_auc_score(y_test, prob_test)),
            "holdout_accuracy": float(accuracy_score(y_test, pred_test)),
            "holdout_sensitivity": sens,
            "holdout_specificity": spec,
            "holdout_f1": float(f1_score(y_test, pred_test)),
            "holdout_confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "fit_seconds": float(time.time() - t0),
        }
        results["models"][mname] = entry
        if auc_cv > best_auc:
            best_auc = auc_cv
            best_name = mname
            best_prob = oof
            best_true = y

    results["best_model_by_cv_auc"] = best_name
    results["_plot"] = {"y": best_true, "prob": best_prob, "model": best_name}
    return results


IMAGING_COLS = ["eTIV", "nWBV", "ASF"]
COGNITIVE_COLS = ["Age", "EDUC", "SES", "MMSE"]


def load_oasis_longitudinal():
    df = pd.read_csv(DATA / "oasis_longitudinal.csv")
    # First visit per subject to avoid leakage across longitudinal visits
    df = df.sort_values(["Subject ID", "Visit"]).groupby("Subject ID", as_index=False).first()
    # Binary: demented (Group==Demented or CDR>=0.5) vs nondemented
    # Use clinical Group label; Converted treated as positive (later dementia)
    y = df["Group"].isin(["Demented", "Converted"]).astype(int).values
    feat_cols = COGNITIVE_COLS + IMAGING_COLS
    X = df[feat_cols].copy()
    X["sex_male"] = (df["M/F"] == "M").astype(int)
    return X, y, list(X.columns), df


def evaluate_modality_ablation(X: pd.DataFrame, y: np.ndarray) -> dict:
    """Tabular modality subsets approximate multimodal branches in the product."""
    subsets = {
        "cognitive_clinical": [c for c in X.columns if c in COGNITIVE_COLS + ["sex_male"]],
        "imaging_summary": [c for c in X.columns if c in IMAGING_COLS],
        "fused_all": list(X.columns),
    }
    model = make_models()["gradient_boosting"]
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    out = {}
    for name, cols in subsets.items():
        Xs = X[cols]
        oof = cross_val_predict(model, Xs, y, cv=cv, method="predict_proba", n_jobs=-1)[:, 1]
        auc_mean, auc_lo, auc_hi = bootstrap_auc_ci(y, oof)
        out[name] = {
            "features": cols,
            "cv_auc": float(roc_auc_score(y, oof)),
            "cv_auc_bootstrap_mean": auc_mean,
            "cv_auc_ci95": [auc_lo, auc_hi],
            "cv_ece": ece_score(y.astype(float), oof),
        }
    fused = out["fused_all"]["cv_auc"]
    for name in ("cognitive_clinical", "imaging_summary"):
        out[name]["delta_auc_vs_fused"] = float(out[name]["cv_auc"] - fused)
    return out


def load_oasis_cdr_regression_proxy():
    """Secondary: CDR>0 vs CDR==0 on cross-sectional (public)."""
    df = pd.read_csv(DATA / "oasis_cross-sectional.csv")
    df = df.dropna(subset=["CDR", "MMSE", "Age"])
    y = (df["CDR"] > 0).astype(int).values
    feat_cols = ["Age", "Educ", "SES", "MMSE", "eTIV", "nWBV", "ASF"]
    X = df[feat_cols].copy()
    X["sex_male"] = (df["M/F"] == "M").astype(int)
    return X, y, list(X.columns), df


def load_uci_parkinsons():
    df = pd.read_csv(DATA / "parkinsons.data")
    y = df["status"].astype(int).values
    X = df.drop(columns=["name", "status"])
    return X, y, list(X.columns), df


def plot_roc(task_slug: str, y, prob, title: str):
    fpr, tpr, _ = roc_curve(y, prob)
    auc = roc_auc_score(y, prob)
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.plot(fpr, tpr, color="#1f4e79", lw=2, label=f"AUC={auc:.3f}")
    ax.plot([0, 1], [0, 1], "--", color="#888", lw=1)
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title(title)
    ax.legend(loc="lower right")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = FIG / f"fig_{task_slug}_roc.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return str(path.name)


def plot_calibration(task_slug: str, y, prob, title: str):
    frac_pos, mean_pred = calibration_curve(y, prob, n_bins=8, strategy="quantile")
    fig, ax = plt.subplots(figsize=(5.2, 4.2))
    ax.plot(mean_pred, frac_pos, "o-", color="#1f4e79", label="Empirical")
    ax.plot([0, 1], [0, 1], "--", color="#888", label="Ideal")
    ax.set_xlabel("Predicted probability")
    ax.set_ylabel("Fraction of positives")
    ax.set_title(title)
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = FIG / f"fig_{task_slug}_calibration.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return str(path.name)


def plot_feature_importance(task_slug: str, X, y, title: str):
    pipe = make_models()["random_forest"]
    pipe.fit(X, y)
    importances = pipe.named_steps["clf"].feature_importances_
    names = list(X.columns)
    order = np.argsort(importances)[::-1][:12]
    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.barh(range(len(order))[::-1], importances[order], color="#2e7d4f")
    ax.set_yticks(range(len(order))[::-1])
    ax.set_yticklabels([names[i] for i in order], fontsize=8)
    ax.set_xlabel("Gini importance (Random Forest)")
    ax.set_title(title)
    fig.tight_layout()
    path = FIG / f"fig_{task_slug}_importance.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return str(path.name), {names[i]: float(importances[i]) for i in order}


def plot_dataset_overview(oasis_long_df, oasis_cs_df, pk_df):
    fig, axes = plt.subplots(1, 3, figsize=(10.5, 3.6))
    # OASIS long groups
    counts = oasis_long_df["Group"].value_counts()
    axes[0].bar(counts.index.astype(str), counts.values, color="#1f4e79")
    axes[0].set_title("OASIS Longitudinal groups")
    axes[0].tick_params(axis="x", rotation=20)
    # CDR cross-sec
    cdr = oasis_cs_df["CDR"].dropna().value_counts().sort_index()
    axes[1].bar([str(x) for x in cdr.index], cdr.values, color="#2e7d4f")
    axes[1].set_title("OASIS Cross-sectional CDR")
    axes[1].set_xlabel("CDR")
    # Parkinson status
    st = pk_df["status"].value_counts().sort_index()
    axes[2].bar(["Healthy(0)", "PD(1)"], [st.get(0, 0), st.get(1, 0)], color="#8b4513")
    axes[2].set_title("UCI Parkinson's status")
    for ax in axes:
        ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    path = FIG / "fig1_dataset_overview.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return str(path.name)


def plot_model_comparison(tasks: dict):
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    model_names = ["logistic", "random_forest", "gradient_boosting", "mlp_fusion_proxy"]
    width = 0.2
    x = np.arange(len(tasks))
    for i, m in enumerate(model_names):
        vals = [tasks[t]["models"][m]["cv_auc"] for t in tasks]
        ax.bar(x + i * width, vals, width, label=m)
    ax.set_xticks(x + 1.5 * width)
    ax.set_xticklabels(list(tasks.keys()), rotation=15)
    ax.set_ylabel("5-fold CV AUC")
    ax.set_ylim(0.5, 1.05)
    ax.set_title("Model comparison across public tasks")
    ax.legend(fontsize=8)
    ax.grid(True, axis="y", alpha=0.3)
    fig.tight_layout()
    path = FIG / "fig_model_comparison.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return str(path.name)


def main():
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    oasis_X, oasis_y, oasis_feats, oasis_df = load_oasis_longitudinal()
    cs_X, cs_y, cs_feats, cs_df = load_oasis_cdr_regression_proxy()
    pk_X, pk_y, pk_feats, pk_df = load_uci_parkinsons()

    fig_overview = plot_dataset_overview(oasis_df, cs_df, pk_df)

    oasis_res = evaluate_binary("oasis_longitudinal_dementia", oasis_X, oasis_y, oasis_feats)
    cs_res = evaluate_binary("oasis_crosssectional_cdr_positive", cs_X, cs_y, cs_feats)
    pk_res = evaluate_binary("uci_parkinsons", pk_X, pk_y, pk_feats)

    figures = {"dataset_overview": fig_overview}
    for slug, res, title in [
        ("oasis_long", oasis_res, "OASIS Longitudinal — dementia ROC (CV OOF)"),
        ("oasis_cs", cs_res, "OASIS Cross-sectional — CDR>0 ROC (CV OOF)"),
        ("parkinsons", pk_res, "UCI Parkinson's — status ROC (CV OOF)"),
    ]:
        y, prob = res["_plot"]["y"], res["_plot"]["prob"]
        figures[f"{slug}_roc"] = plot_roc(slug, y, prob, title)
        figures[f"{slug}_calibration"] = plot_calibration(slug, y, prob, title.replace("ROC", "calibration"))
        del res["_plot"]

    imp_path, imp_vals = plot_feature_importance(
        "oasis_long", oasis_X, oasis_y, "OASIS Longitudinal — RF feature importance"
    )
    figures["oasis_long_importance"] = imp_path
    oasis_res["top_rf_importances"] = imp_vals

    tasks_for_plot = {
        "OASIS-Long": oasis_res,
        "OASIS-CS": cs_res,
        "UCI-PD": pk_res,
    }
    figures["model_comparison"] = plot_model_comparison(tasks_for_plot)

    modality_ablation = evaluate_modality_ablation(oasis_X, oasis_y)

    repo_root = RESEARCH.parent
    repo_checks = {
        "readme_exists": (repo_root / "README.md").exists(),
        "backend_train_script_exists": (repo_root / "backend/scripts/train_model.py").exists(),
        "research_run_all_exists": (RESEARCH / "scripts/run_all.sh").exists(),
        "note_repo_pattern_data": (
            "In-repo pattern/synthetic imaging CSVs are not used for manuscript metrics; "
            "this pipeline uses only research/data/public OASIS tables and UCI Parkinson's."
        ),
    }

    payload = {
        "generated_at_utc": started,
        "seed": SEED,
        "product": "NeuroPredict-AI",
        "repo": "parsasohrab1/NPA---Neuro-Predict-Ai",
        "manuscript_id": "NEURI-D-26-00422-remediation",
        "target_journal": "Journal of Medical Systems",
        "maturity_level": 5,
        "maturity_note": (
            "One-command public-data evaluation pipeline with baselines, bootstrap intervals, "
            "modality ablation, and regenerated figures; software CDSS research evidence only."
        ),
        "data_provenance": {
            "oasis_longitudinal": {
                "url": "https://www.oasis-brains.org/",
                "license": "OASIS data-use terms",
                "accessed": "2026-12-21",
            },
            "uci_parkinsons": {
                "url": "https://archive.ics.uci.edu/dataset/151/parkinsons",
                "license": "CC BY 4.0",
                "accessed": "2026-12-21",
            },
        },
        "limitations": [
            "Public research cohorts are not a substitute for prospective clinical validation.",
            "OASIS labels/CDR are research constructs; not a bedside diagnostic claim.",
            "UCI Parkinson's uses voice features only; not multimodal MRI+biomarker fusion.",
            "MLP is a tabular fusion proxy; full MultiModalNeuralNetwork requires torch+imaging pipeline.",
            "No IRB/clinical deployment claim; decision-support research evidence only.",
        ],
        "data_sources": [
            {
                "name": "OASIS Longitudinal",
                "file": "research/data/public/oasis_longitudinal.csv",
                "n_rows_file": 373,
                "n_subjects_first_visit": int(len(oasis_y)),
                "citation": "Marcus et al., 2007; OASIS open redistribution",
                "url": "https://www.oasis-brains.org/",
            },
            {
                "name": "OASIS Cross-sectional",
                "file": "research/data/public/oasis_cross-sectional.csv",
                "n_rows_used": int(len(cs_y)),
                "citation": "Marcus et al., 2007",
                "url": "https://www.oasis-brains.org/",
            },
            {
                "name": "UCI Parkinson's",
                "file": "research/data/public/parkinsons.data",
                "n_rows": int(len(pk_y)),
                "citation": "Little et al., 2007; UCI ML Repository",
                "url": "https://archive.ics.uci.edu/ml/datasets/parkinsons",
            },
        ],
        "tasks": {
            "oasis_longitudinal_dementia": oasis_res,
            "oasis_crosssectional_cdr_positive": cs_res,
            "uci_parkinsons": pk_res,
        },
        "modality_ablation_oasis_longitudinal": modality_ablation,
        "figures": figures,
        "repo_checks": repo_checks,
        "reproduce": "./research/scripts/run_all.sh",
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "wrote": str(OUT_JSON),
        "figures": figures,
        "best": {
            k: v["best_model_by_cv_auc"] + f" AUC={v['models'][v['best_model_by_cv_auc']]['cv_auc']:.4f}"
            for k, v in payload["tasks"].items()
        },
    }, indent=2))


if __name__ == "__main__":
    main()
