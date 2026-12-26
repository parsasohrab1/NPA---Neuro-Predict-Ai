"""Research metrics use held-out participants and prespecified thresholds."""

import json

import numpy as np
import pandas as pd
import pytest
import torch

from app.services.training.validator import ClinicalValidator
from scripts.real_parkinson_metadata_benchmark import evaluate, summarize


def test_repeated_folds_count_each_person_once():
    frame = pd.DataFrame(
        {
            "participant_id": [f"person-{i}" for i in range(20)],
            "age": np.arange(55, 75),
            "sex": ["F", "M", "M", "F"] * 5,
            "group": ["HC", "PD-NC"] * 10,
        }
    )
    result = evaluate(frame)
    assert result["overall"]["n"] == 20
    assert sum(row["n"] for row in result["overall"]["calibration_bins"]) == 20
    assert result["subgroups"]["age_under_65"]["n"] == 10
    assert result["subgroups"]["sex_M"]["n"] == 10
    assert "person-" not in json.dumps(result, allow_nan=False)
    for invalid in ("person-1", None, "  "):
        frame.loc[0, "participant_id"] = invalid
        with pytest.raises(ValueError, match="unique"):
            evaluate(frame)


def test_metrics_handle_missing_classes_and_bin_boundaries():
    metrics = summarize(np.array([1, 1, 1]), np.array([0, 0.5, 1]))
    assert metrics["sensitivity"] == pytest.approx(2 / 3)
    assert metrics["specificity"] is None
    assert metrics["auc"] is None
    assert [row["n"] for row in metrics["calibration_bins"]] == [1, 1, 1]


def test_test_labels_never_select_threshold(tmp_path, monkeypatch):
    class FixedScores(torch.nn.Module):
        def forward(self, x):
            return x, x

    validator = ClinicalValidator()
    monkeypatch.setattr(validator, "compute_optimal_threshold", lambda *args: pytest.fail("test label leakage"))
    labels = torch.tensor([0, 0, 1, 1, 1] * 2)
    batch = {
        "features": torch.tensor([0.1, 0.6, 0.41, 0.54, 0.8] * 2).reshape(-1, 1),
        "alzheimer": labels,
        "parkinson": labels,
    }
    groups = {"sex": np.repeat(["M", "F"], 5), "age": np.array(["older"] * 9 + ["younger"])}
    results = validator.validate_model(FixedScores(), [batch], torch.device("cpu"), subgroup_features=groups)
    metrics = results["parkinson"]
    assert metrics["operating_threshold"] == 0.5
    assert metrics["confusion_matrix"] == {"tp": 4, "fn": 2, "tn": 2, "fp": 2}
    assert metrics["subgroups"]["sex"]["F"]["sensitivity"] == pytest.approx(2 / 3)
    assert "note" in metrics["subgroups"]["age"]["younger"]
    assert metrics["calibration"]["expected_calibration_error"] >= 0
    report = validator.generate_validation_report(tmp_path / "report.txt")
    assert "not been clinically validated" in report
    assert "Youden" not in report
    validator.save_results(tmp_path / "evaluation.json")
    assert json.loads((tmp_path / "evaluation.json").read_text())["parkinson"] == metrics
    with pytest.raises(ValueError, match="Threshold"):
        validator.validate_model(FixedScores(), [batch], torch.device("cpu"), threshold=1.5)
