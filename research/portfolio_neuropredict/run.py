"""Exploratory UCI Parkinson's dysphonia benchmark, grouped by participant.

Not a clinical diagnostic tool or validation of a multimodal product.
"""
import argparse
import hashlib
import json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, roc_auc_score, confusion_matrix, brier_score_loss
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SHA = "a36116c2deac07895b79ce97a2f99a1b3720ac4892995ff5c3b9ccb397ed2bc5"


def models():
    return {"logistic": make_pipeline(StandardScaler(), LogisticRegression(C=1, class_weight="balanced", max_iter=2000)),
            "extra_trees": ExtraTreesClassifier(n_estimators=160, min_samples_leaf=2, class_weight="balanced", random_state=42, n_jobs=2)}


def scores(y, prob):
    pred = np.asarray(prob) >= .5
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"balanced_accuracy": float(balanced_accuracy_score(y, pred)), "auc": float(roc_auc_score(y, prob)),
            "brier": float(brier_score_loss(y, prob)), "sensitivity": float(tp/(tp+fn)), "specificity": float(tn/(tn+fp)),
            "tp": int(tp), "tn": int(tn), "fp": int(fp), "fn": int(fn)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("data", type=Path)
    args = ap.parse_args()
    if hashlib.sha256(args.data.read_bytes()).hexdigest() != SHA:
        raise ValueError("Pinned public mirror file hash mismatch")
    d = pd.read_csv(args.data)
    groups = d.name.str.rsplit("_", n=1).str[0]
    y = d.status.astype(int)
    X = d.drop(columns=["name", "status"])
    if len(d) != 195 or groups.nunique() != 32 or set(y) != {0, 1} or X.isna().any().any():
        raise ValueError("Unexpected cohort/schema")
    if pd.DataFrame({"group":groups,"y":y}).groupby("group").y.nunique().max() != 1:
        raise ValueError("Participant label inconsistency")
    out = args.data.parent/"model_outputs"
    out.mkdir(exist_ok=True)
    participant_y = pd.DataFrame({"group":groups,"y":y}).groupby("group").y.first()
    result = {"source": "UCI Parkinsons, https://archive.ics.uci.edu/dataset/174/parkinsons; public mirror ncdingari/Datasets/oxford-parkinsons/parkinsons_classification_data.csv",
              "mirror_blob_sha": "33494c65adbb26fe4ad62bacf977c43f81889fa5", "sha256": SHA,
              "n_recordings": len(d), "n_identifier_groups": len(participant_y), "n_pd_groups": int(participant_y.sum()),
              "n_control_groups": int((participant_y==0).sum()), "n_features": X.shape[1], "sklearn": sklearn.__version__,
              "protocol": "Leave-one-identifier-prefix-group-out; 32 observed groups versus 31 individuals stated in UCI documentation; identity discrepancy unresolved, so no claimed verified participant independence; fixed predeclared models; preprocessing fitted only on training groups; average probabilities across held-out participant recordings; threshold 0.5; no hyperparameter tuning on OOF results.",
              "majority_baseline_balanced_accuracy": .5, "identifier_group_level": {},
              "limits": "Small public case-control voice cohort. UCI documentation states 31 individuals but mirror contains 32 identifier prefixes; group equivalence cannot be independently established; not MRI, prodromal risk, or prospective clinical validation. No external cohort and no verified clinical TRL5. Mirror hash pinned, dataset source attribution checked; bytes not independently compared against UCI download."}
    for name in models():
        prediction = np.full(len(d), np.nan)
        for train, test in LeaveOneGroupOut().split(X, y, groups):
            if set(groups.iloc[train]) & set(groups.iloc[test]):
                raise AssertionError("Group leakage")
            model = models()[name]
            model.fit(X.iloc[train], y.iloc[train])
            prediction[test] = model.predict_proba(X.iloc[test])[:,1]
        if not np.isfinite(prediction).all():
            raise AssertionError("OOF predictions incomplete")
        pp = pd.DataFrame({"group":groups,"p":prediction}).groupby("group").p.mean().reindex(participant_y.index)
        result["identifier_group_level"][name] = scores(participant_y, pp)
        final = models()[name]
        final.fit(X,y)
        joblib.dump({"model":final,"features":list(X.columns),"research_only":True},out/f"{name}.joblib")
    (out/"results.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
