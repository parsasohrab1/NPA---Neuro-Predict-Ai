"""Tests on SYNTHETIC data generated here; they check the logic, they are not results."""
import numpy as np
from sklearn.linear_model import LogisticRegression
from research.neuro_eval import core


def data(n_sub=60, rows=5, seed=0):
    rng = np.random.default_rng(seed); g = np.repeat(np.arange(n_sub), rows); subj = rng.normal(size=(n_sub, 1)); y = (rng.random(n_sub) < 0.5).astype(int)
    X = np.repeat(subj, rows, axis=0) + rng.normal(scale=0.3, size=(n_sub * rows, 1)) * 0.2 + np.repeat(y, rows)[:, None] * 0.0
    return X, np.repeat(y, rows), g


def test_row_split_is_optimistic_when_subjects_have_several_rows():
    X, y, g = data(); mk = lambda: LogisticRegression(max_iter=500)
    a_row = core.summary(y, core.oof_probs(X, y, g, mk, by="row"), g)["auc"]; a_grp = core.summary(y, core.oof_probs(X, y, g, mk, by="group"), g)["auc"]
    assert a_row > a_grp  # subject identity leaks into the row-wise split; labels are unrelated to the feature, so subject-wise AUC stays near 0.5


def test_ece_zero_for_perfect_calibration_and_positive_otherwise():
    y = np.array([0, 0, 0, 1]); assert core.ece(y, np.array([0.25] * 4)) < 1e-9; assert core.ece(y, np.array([0.9] * 4)) > 0.5


def test_conformal_sets_cover_about_nominal_on_calibrated_scores():
    rng = np.random.default_rng(1); p = rng.random(4000); y = (rng.random(4000) < p).astype(int)
    s = core.conformal_sets(p[:2000], y[:2000], p[2000:], 0.1); cov = s[np.arange(2000), y[2000:]].mean(); assert abs(cov - 0.9) < 0.03
