"""Evaluation on two public data sets once they are in research/neuro_eval/data_raw/ (not stored in the repository):
  OASIS-2 longitudinal clinical table (oasis_longitudinal.csv) -> symptomatic status (CDR > 0) from demographics and MRI volumes, with and without MMSE
  UCI Parkinsons voice features (parkinsons.data) -> Parkinson's status; many recordings per person, so the subject-wise split is the honest one
Usage: python -m research.neuro_eval.run_public research/neuro_eval/data_raw research/neuro_eval/results.json"""
import sys, json, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from . import core

MODELS = {"logistic": lambda: make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(max_iter=2000)),
          "forest": lambda: make_pipeline(SimpleImputer(strategy="median"), RandomForestClassifier(300, random_state=0, min_samples_leaf=3))}


def run_set(name, X, y, g, res):
    res[name] = {}
    for mn, mk in MODELS.items():
        r = {}
        for by in ("group", "row"):
            p = core.oof_probs(X, y, g, mk, by=by); r[by] = core.summary(y, p, g)
            if by == "group": r["conformal_subjectwise"] = core.conformal_report(p, y, g)
        r["auc_gap_row_minus_group"] = r["row"]["auc"] - r["group"]["auc"]; res[name][mn] = r
        print(name, mn, "AUC subject-wise %.3f, row-wise %.3f" % (r["group"]["auc"], r["row"]["auc"]))


def main(folder, out):
    res = {}
    f = f"{folder}/oasis_longitudinal.csv"
    try:
        d = pd.read_csv(f); d["y"] = (d["CDR"] > 0).astype(int); d["sex"] = (d["M/F"] == "M").astype(int)
        base = ["Age", "EDUC", "SES", "eTIV", "nWBV", "ASF", "sex"]
        run_set("oasis2_demog_mri", d[base], d["y"], d["Subject ID"], res)
        run_set("oasis2_demog_mri_mmse", d[base + ["MMSE"]], d["y"], d["Subject ID"], res)
    except FileNotFoundError:
        print("oasis_longitudinal.csv not found")
    f = f"{folder}/parkinsons.data"
    try:
        d = pd.read_csv(f); g = d["name"].str.extract(r"(S\d+)")[0]; X = d.drop(columns=["name", "status"])
        run_set("uci_parkinsons_voice", X, d["status"], g, res)
    except FileNotFoundError:
        print("parkinsons.data not found")
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "research/neuro_eval/results.json")
