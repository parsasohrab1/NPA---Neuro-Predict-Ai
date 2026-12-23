import json

import pytest

import importlib.util
from pathlib import Path

path = Path(__file__).resolve().parents[2] / "app/services/training/evaluator.py"
spec = importlib.util.spec_from_file_location("clinical_evaluator", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
ModelEvaluator = module.ModelEvaluator


def evaluate(probs, labels):
    return ModelEvaluator().calculate_clinical_metrics(
        probs, labels, probs, labels
    )["alzheimer"]


def test_perfect_predictions():
    result = evaluate([0, 1], [0, 1])
    assert result["auc_roc"] == 1
    assert result["auprc"] == 1
    assert result["brier_score"] == 0
    assert result["ece"] == 0
    assert result["optimal_threshold"] is None


def test_single_class():
    result = evaluate([0.1, 0.2], [0, 0])
    assert result["auc_roc"] is None
    assert result["auprc"] is None
    assert result["confusion_matrix"]["true_negatives"] == 2
    json.dumps(result, allow_nan=False)


def test_calibration():
    result = evaluate([0.2, 0.8], [0, 1])
    assert result["brier_score"] == pytest.approx(0.04)
    assert result["ece"] == pytest.approx(0.2)


@pytest.mark.parametrize("probs,labels", [
    ([], []), ([0.1], [0, 1]), ([float("nan")], [0]),
    ([1.1], [1]), ([0.5], [2]),
])
def test_invalid_inputs(probs, labels):
    with pytest.raises(ValueError):
        evaluate(probs, labels)


def test_report_handles_undefined_metrics():
    evaluator = ModelEvaluator()
    metrics = evaluator.calculate_clinical_metrics([0.1], [0], [0.2], [0])
    assert "N/A" in evaluator.generate_clinical_report(metrics)
