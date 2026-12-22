"""Regression tests for research training safeguards."""
import pandas as pd
import pytest
from app.services.training.trainer import ModelTrainer

@pytest.mark.parametrize("column", ["alzheimer_label", "parkinson_label"])
def test_missing_label_rejected(column):
    trainer = ModelTrainer()
    frame = pd.DataFrame({"alzheimer_label": [0, 1], "parkinson_label": [1, 0]}).drop(columns=[column])
    with pytest.raises(ValueError, match=column):
        trainer._extract_features_labels(frame)

@pytest.mark.parametrize("bad", [None, 2, -1])
def test_invalid_label_rejected(bad):
    trainer = ModelTrainer()
    frame = pd.DataFrame({"alzheimer_label": [0, bad], "parkinson_label": [1, 0]})
    with pytest.raises(ValueError, match="alzheimer_label"):
        trainer._extract_features_labels(frame)

@pytest.mark.parametrize("ids", [None, ["a", None], ["a", " "]])
def test_invalid_patient_ids_rejected(tmp_path, ids):
    frame = pd.DataFrame({"alzheimer_label": [0, 1], "parkinson_label": [1, 0]})
    if ids is not None:
        frame["patient_id"] = ids
    path = tmp_path / "input.csv"
    frame.to_csv(path, index=False)
    trainer = ModelTrainer()
    with pytest.raises(ValueError, match="patient_id"):
        trainer.prepare_data(str(path))
