"""Integration check for repeated visits and train-only preprocessing."""
from itertools import combinations

import numpy as np
import pandas as pd

from app.core.config import settings
from app.services.training import ModelTrainer


def test_repeated_visits_stay_together(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MODELS_DIR", str(tmp_path))
    ids = np.repeat(np.arange(40), 2)
    frame = pd.DataFrame({
        "patient_id": ids,
        "age": 40 + ids,
        "alzheimer_label": ids % 2,
        "parkinson_label": (ids % 3 == 0).astype(int),
    })
    path = tmp_path / "synthetic.csv"
    frame.to_csv(path, index=False)
    trainer = ModelTrainer()
    loaders = trainer.prepare_data(str(path), random_seed=11)
    assert trainer.split_method == "group_by_patient_id"
    groups = []
    for loader in loaders:
        features = loader.dataset.features.numpy()
        assert features.shape[1] == 50 and np.isfinite(features).all()
        ages = trainer.scaler.inverse_transform(features)[:, 0]
        subjects, counts = np.unique(np.rint(ages).astype(int) - 40, return_counts=True)
        assert np.all(counts == 2)
        groups.append(set(subjects))
    assert set.union(*groups) == set(ids)
    assert all(a.isdisjoint(b) for a, b in combinations(groups, 2))
    training_ages = frame.loc[frame.patient_id.isin(groups[0]), "age"]
    assert trainer.scaler.center_[0] == training_ages.median()
