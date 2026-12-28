"""Subject-level evaluation of risk models with calibration and conformal sets. Standard published methods only."""
import numpy as np
from sklearn.model_selection import GroupKFold, KFold
from sklearn.metrics import roc_auc_score, brier_score_loss


def oof_probs(X, y, groups, make_model, n_splits=5, by="group", seed=0):
    """Out-of-fold probabilities. by='group' keeps all rows of a subject in one fold; by='row' splits rows at random (leaky when a subject has several rows)."""
    X = np.asarray(X, float); y = np.asarray(y); p = np.zeros(len(y))
    cv = GroupKFold(n_splits=n_splits) if by == "group" else KFold(n_splits=n_splits, shuffle=True, random_state=seed)
    for tr, te in (cv.split(X, y, groups) if by == "group" else cv.split(X)):
        m = make_model().fit(X[tr], y[tr]); p[te] = m.predict_proba(X[te])[:, 1]
    return p


def ece(y, p, bins=10):
    y = np.asarray(y); p = np.asarray(p); edges = np.linspace(0, 1, bins + 1); idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1); tot = 0.0
    for b in range(bins):
        m = idx == b
        if m.any(): tot += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(tot)


def group_bootstrap(y, p, groups, stat, n=2000, seed=0):
    """95% interval of stat(y, p) when subjects, not rows, are resampled."""
    rng = np.random.default_rng(seed); y = np.asarray(y); p = np.asarray(p); groups = np.asarray(groups); ug = np.unique(groups); idx_of = {g: np.where(groups == g)[0] for g in ug}; out = []
    for _ in range(n):
        pick = rng.choice(ug, len(ug)); ii = np.concatenate([idx_of[g] for g in pick])
        if len(np.unique(y[ii])) < 2: continue
        out.append(stat(y[ii], p[ii]))
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def summary(y, p, groups):
    return {"auc": float(roc_auc_score(y, p)), "auc_ci95": group_bootstrap(y, p, groups, roc_auc_score), "brier": float(brier_score_loss(y, p)), "ece": ece(y, p), "n_rows": int(len(y)), "n_subjects": int(len(np.unique(groups)))}


def conformal_sets(p_cal, y_cal, p_te, alpha=0.1):
    """Split-conformal label sets for a binary classifier (score = 1 - probability of the true label). Column 0 = label 0 in set, column 1 = label 1 in set."""
    p_cal = np.asarray(p_cal, float); y_cal = np.asarray(y_cal); p_te = np.asarray(p_te, float)
    s = 1 - np.where(y_cal == 1, p_cal, 1 - p_cal); n = len(s); k = int(np.ceil((n + 1) * (1 - alpha))); q = np.sort(s)[min(k, n) - 1]
    return np.stack([(p_te) <= q, (1 - p_te) <= q], axis=1)  # label 0 has score p_te, label 1 has score 1 - p_te


def conformal_report(p, y, groups, alpha=0.1, seed=0):
    """Calibrate on a random half of the subjects, evaluate on the other half."""
    rng = np.random.default_rng(seed); ug = np.unique(groups); cal_g = set(rng.choice(ug, len(ug) // 2, replace=False)); cal = np.array([g in cal_g for g in groups]); te = ~cal
    sets = conformal_sets(p[cal], y[cal], p[te], alpha); yt = np.asarray(y)[te]
    return {"alpha": alpha, "coverage": float(sets[np.arange(te.sum()), yt.astype(int)].mean()), "mean_set_size": float(sets.sum(1).mean()), "share_both_labels": float((sets.sum(1) == 2).mean()), "share_empty": float((sets.sum(1) == 0).mean())}
