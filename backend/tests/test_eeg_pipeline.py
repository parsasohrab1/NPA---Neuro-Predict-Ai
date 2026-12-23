"""Unit tests for EEG feature handling; no external EEG files are required."""
import numpy as np
import pandas as pd
import pytest

from app.services.eeg.dataset import (
    canonical_subject_id,
    extract_window_features,
    load_participant_labels,
    normalize_diagnosis,
)
from app.services.eeg.model import train_evaluate

def test_diagnosis_aliases_and_subject_ids():
    assert normalize_diagnosis("Alzheimer's disease") == "Alzheimer"
    assert normalize_diagnosis("FTD") == "FTD"
    assert normalize_diagnosis("Healthy Control") == "Healthy"
    assert canonical_subject_id("sub-001") == "001"

def test_participant_labels_read_bids_tsv(tmp_path):
    path = tmp_path / "participants.tsv"
    path.write_text(
        "participant_id\tgroup\nsub-001\tA\nsub-002\tF\nsub-003\tC\n",
        encoding="utf-8",
    )
    assert load_participant_labels(path) == {
        "001": "Alzheimer", "002": "FTD", "003": "Healthy",
    }

def test_unknown_diagnosis_fails_closed(tmp_path):
    path = tmp_path / "participants.tsv"
    path.write_text("participant_id\tgroup\nsub-001\tunknown\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Unrecognized diagnosis"):
        load_participant_labels(path)

def test_extract_window_features_returns_finite_values():
    rng = np.random.default_rng(7)
    signal = rng.normal(size=(4, 512))
    features = extract_window_features(signal, sfreq=128.0)
    assert "alpha_relative_mean" in features
    assert "spectral_entropy_mean" in features
    assert all(np.isfinite(value) for value in features.values())

def test_training_uses_one_row_per_subject_and_writes_artifacts(tmp_path):
    rng = np.random.default_rng(11)
    rows = []
    for label, offset in (("Alzheimer", 1.0), ("FTD", 0.0), ("Healthy", -1.0)):
        for index in range(8):
            rows.append({
                "subject_id": f"{label}-{index}",
                "label": label,
                "alpha_relative_mean": offset + rng.normal(0, 0.1),
                "beta_relative_mean": -offset + rng.normal(0, 0.1),
            })
    metrics = train_evaluate(pd.DataFrame(rows), tmp_path, random_state=4)
    assert metrics["n_subjects"] == 24
    assert metrics["n_train_subjects"] + metrics["n_test_subjects"] == 24
    assert metrics["split"] == "stratified participant-level holdout"
    assert (tmp_path / "eeg_on004504_logreg.joblib").is_file()
    assert (tmp_path / "metrics.json").is_file()

def test_training_rejects_duplicate_subjects(tmp_path):
    frame = pd.DataFrame([
        {"subject_id": "p1", "label": "Alzheimer", "f1": 1.0},
        {"subject_id": "p1", "label": "Alzheimer", "f1": 2.0},
        {"subject_id": "p2", "label": "Healthy", "f1": 0.0},
        {"subject_id": "p3", "label": "Healthy", "f1": 0.1},
    ])
    with pytest.raises(ValueError, match="duplicate subject_id"):
        train_evaluate(frame, tmp_path)
