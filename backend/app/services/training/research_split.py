"""Strict participant-level partitions for research. No row-level fallback."""
from itertools import combinations

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold, train_test_split


def require_patient_ids(values, n_rows):
    if values is None:
        raise ValueError("patient_id is required; row-level splitting is prohibited")
    ids = pd.Series(values, dtype="string").str.strip()
    if len(ids) != n_rows or ids.isna().any() or ids.eq("").any():
        raise ValueError("patient_id must be nonempty for every row")
    return ids.to_numpy(dtype=str)


def binary_labels(values, name, n_rows):
    try:
        labels = pd.to_numeric(pd.Series(values), errors="raise").to_numpy(dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must contain explicit binary labels") from exc
    if len(labels) != n_rows or not np.isin(labels, (0, 1)).all():
        raise ValueError(f"{name} must contain explicit binary labels")
    return labels.astype(np.float32)


def dual_labels(frame):
    """Never infer absent disease labels as negatives; allow a documented 3-class diagnosis."""
    keys = ("alzheimer_label", "parkinson_label")
    if any(k in frame for k in keys):
        if not all(k in frame for k in keys):
            raise ValueError("Both explicit disease labels are required for the dual-output model")
        return tuple(binary_labels(frame[k], k, len(frame)) for k in keys)
    if "diagnosis" not in frame:
        raise ValueError("Explicit disease labels or diagnosis required")
    diagnosis = frame["diagnosis"].astype("string").str.strip().str.lower()
    if not diagnosis.isin(["normal", "alzheimer", "parkinson"]).all():
        raise ValueError("Missing or unsupported diagnosis in training data")
    return ((diagnosis == "alzheimer").to_numpy(dtype=np.float32),
            (diagnosis == "parkinson").to_numpy(dtype=np.float32))


def _participant_strata(ids, alzheimer, parkinson):
    n_rows = len(alzheimer)
    ids = require_patient_ids(ids, n_rows)
    a = binary_labels(alzheimer, "alzheimer_label", n_rows)
    p = binary_labels(parkinson, "parkinson_label", n_rows)
    group = pd.DataFrame({"id": ids, "a": a, "p": p}).groupby("id", sort=True).max()
    # Joint state: 0=neither, 1=PD, 2=AD, 3=both across observed visits.
    # No assumption that a person's labels remain constant over repeated visits.
    strata = (2 * group["a"] + group["p"]).to_numpy(dtype=int)
    return ids, a, p, group.index.to_numpy(dtype=str), strata


def _check_partitions(ids, a, p, partitions):
    groups = [set(ids[idx]) for idx in partitions]
    if any(left & right for left, right in combinations(groups, 2)):
        raise ValueError("Patient leakage between partitions")
    for idx in partitions:
        if len(idx) == 0 or len(np.unique(a[idx])) != 2 or len(np.unique(p[idx])) != 2:
            raise ValueError(
                "Each partition needs both classes of both disease outputs; "
                "use more participants or a task-specific pipeline"
            )


def holdout_indices(patient_ids, alzheimer, parkinson, *, test_size=.2, val_size=.1, seed=42):
    """Split unique participants using both outcomes, return row indices."""
    if not (0 < test_size < 1 and 0 < val_size < 1 and test_size + val_size < 1):
        raise ValueError("Training, validation and test proportions must be positive")
    ids, a, p, keys, strata = _participant_strata(patient_ids, alzheimer, parkinson)
    try:
        dev, test, y_dev, _ = train_test_split(
            keys, strata, test_size=test_size, stratify=strata, random_state=seed
        )
        train, val = train_test_split(
            dev, test_size=val_size / (1 - test_size), stratify=y_dev, random_state=seed
        )
    except ValueError as exc:
        raise ValueError("Insufficient participants for stratified group holdout") from exc
    parts = tuple(np.flatnonzero(np.isin(ids, group)) for group in (train, val, test))
    _check_partitions(ids, a, p, parts)
    return parts


def fold_indices(patient_ids, alzheimer, parkinson, *, n_splits=5, seed=42):
    """Jointly stratified patient folds. Reject undersized rare strata."""
    ids, a, p, keys, strata = _participant_strata(patient_ids, alzheimer, parkinson)
    if n_splits < 2 or np.unique(strata, return_counts=True)[1].min() < n_splits:
        raise ValueError("Insufficient participants per label stratum for group folds")
    splitter = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=seed)
    folds = []
    for train, val in splitter.split(keys, strata):
        parts = (np.flatnonzero(np.isin(ids, keys[train])),
                 np.flatnonzero(np.isin(ids, keys[val])))
        _check_partitions(ids, a, p, parts)
        folds.append(parts)
    return folds
