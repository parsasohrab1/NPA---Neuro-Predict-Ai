"""Synthetic regression tests for clinical results, evaluation and version isolation."""
from datetime import datetime, timezone

import numpy as np
import pytest

from app.models.prediction import DiseaseType, Prediction, RiskLevel
from app.schemas.prediction import PredictionResponse
from app.services.training.baseline_trainer import BaselineTrainer
from app.services.training.data_loader import DataLoader
from app.services.training.drift_monitor import DriftMonitor
from app.services.training.evaluator import ModelEvaluator


@pytest.mark.parametrize("disease", list(DiseaseType))
def test_stored_predictions_match_response(disease):
    row = Prediction(id=1, patient_id=7, created_by=9, disease_type=disease,
                     created_at=datetime.now(timezone.utc), is_reviewed="False",
                     alzheimer_risk_score=0.0, alzheimer_risk_level=RiskLevel.LOW,
                     alzheimer_confidence=0.9, parkinson_risk_score=0.8,
                     parkinson_risk_level=RiskLevel.HIGH, parkinson_confidence=0.7)
    result = PredictionResponse.model_validate(row)
    if disease != DiseaseType.PARKINSON:
        assert result.alzheimer_prediction.risk_score == 0
    else:
        assert result.alzheimer_prediction is None
    if disease != DiseaseType.ALZHEIMER:
        assert result.parkinson_prediction.confidence == 0.7
    else:
        assert result.parkinson_prediction is None
    row.parkinson_confidence = None
    assert PredictionResponse.model_validate(row).parkinson_prediction is None


def test_drift_persistence_and_version_isolation(tmp_path):
    path = tmp_path / "monitor.json"
    monitor = DriftMonitor(path)
    samples = np.arange(60).reshape(30, 2)
    assert monitor.check_feature_drift(samples)["status"] == "no_reference"
    assert monitor.check_performance_drift()["status"] == "no_reference"
    monitor.set_reference_distribution("v2", samples, ["a", "b"], {"accuracy": 0.9})
    monitor.record_outcome("v1", 0.9, 0)
    monitor.record_outcome("v2", 0.9, 1)
    monitor = DriftMonitor(path)
    assert monitor.check_performance_drift(2)["have"] == 1
    assert monitor.check_performance_drift(1)["status"] == "stable"
    monitor.record_outcome("v2", 0.1, 1)
    assert monitor.check_performance_drift(2)["status"] == "degraded"
    assert monitor.check_feature_drift(samples)["status"] == "stable"
    shifted = samples.copy()
    shifted[:, 1] += 1000
    assert monitor.check_feature_drift(shifted)["drifted_features"] == ["b"]
    for bad in [np.empty((0, 2)), [[1]], [[1, np.nan]], [[np.inf, 2]]]:
        with pytest.raises(ValueError):
            monitor.check_feature_drift(bad)
    with pytest.raises(ValueError):
        monitor.check_performance_drift(0)


@pytest.mark.parametrize("p,label", [(np.nan, 0), (1.01, 1), (-0.1, 0), (0.6, 2)])
def test_invalid_outcomes_not_persisted(tmp_path, p, label):
    path = tmp_path / "drift.json"
    with pytest.raises(ValueError):
        DriftMonitor(path).record_outcome("v", p, label)
    assert not path.exists()


@pytest.mark.parametrize("grouped", [True, False])
def test_splits_and_training_batches(tmp_path, grouped):
    loader = DataLoader(str(tmp_path))
    ids = np.repeat(np.arange(60), 2)
    x = np.column_stack((ids, np.arange(len(ids))))
    if not grouped:
        with pytest.raises(ValueError, match="patient_id"):
            loader.split_data(x, ids % 2, 1 - ids % 2)
        return
    splits = loader.split_data(x, ids % 2, 1 - ids % 2, patient_ids=ids)
    batches = loader.create_dataloaders(splits, batch_size=8, shuffle=False)
    groups = []
    for key in ["train", "val", "test"]:
        values = splits[key]["features"]
        raw = splits["scaler"].inverse_transform(values)
        groups.append(set(np.rint(raw[:, 0]).astype(int)))
        assert len(batches[key].dataset) == len(values)
        assert next(iter(batches[key]))["features"].shape[1] == 2
    assert len(set.union(*groups)) == 60
    if grouped:
        assert sum(map(len, groups)) == 60
    np.testing.assert_allclose(splits["train"]["features"].mean(axis=0), 0, atol=1e-6)


def test_metrics_and_baseline_comparison():
    scores = [0.1, 0.4, 0.5, 0.9]
    labels = [0, 0, 1, 1]
    result = ModelEvaluator().calculate_clinical_metrics(scores, labels, scores[::-1], labels)
    assert result["alzheimer"]["sensitivity"] == 1
    assert result["parkinson"]["specificity"] == 0
    trainer = BaselineTrainer()
    x = np.arange(40).reshape(-1, 1)
    y = (x[:, 0] >= 20).astype(int)
    models = trainer.fit_and_evaluate(x[::2], y[::2], x[1::2], y[1::2])
    assert len(models) == 2
    assert not trainer.deep_model_justified(1.0, models)["deep_model_justified"]


@pytest.mark.asyncio
async def test_clinician_api_contract(client, test_patient, test_prediction, test_user, test_db):
    import secrets
    from app.core.security import get_password_hash

    password = secrets.token_urlsafe(24)
    test_user.hashed_password = get_password_hash(password)
    await test_db.commit()
    login = await client.post("/api/v1/auth/login", data={
        "username": test_user.username, "password": password
    })
    assert login.status_code == 200
    headers = {"Authorization": "Bearer " + login.json()["access_token"]}
    me = await client.get("/api/v1/auth/me", headers=headers)
    assert me.json()["role"] == "doctor"
    patients = await client.get("/api/v1/patients?limit=13&skip=0", headers=headers)
    assert [row["id"] for row in patients.json()] == [test_patient.id]
    url = f"/api/v1/predictions?patient_id={test_patient.id}&limit=6&skip=0"
    predictions = await client.get(url, headers=headers)
    assert predictions.status_code == 200
    assert "no-store" in predictions.headers["cache-control"]
    row, = predictions.json()
    assert row["id"] == test_prediction.id
    assert row["alzheimer_prediction"]["risk_score"] == 0.65
    assert row["parkinson_prediction"] is None
    assert (await client.get(url)).status_code == 401


def test_preprocessing_rejects_unlabelled_rows(tmp_path):
    import pandas as pd

    loader = DataLoader(str(tmp_path))
    with pytest.raises(FileNotFoundError):
        loader.load_from_csv()
    frame = pd.DataFrame({
        key: [1, 2, 3] for key in (
            "patient_id", "age", "education_years", "mmse_score", "moca_score",
            "amyloid_beta", "tau_protein", "dopamine_level", "apoe_e4_status",
            "hippocampal_volume", "cortical_thickness", "ventricular_volume",
        )
    })
    frame["gender"] = ["F", "M", "F"]
    frame["diagnosis"] = ["Normal", "Alzheimer", "Parkinson"]
    frame.to_csv(tmp_path / "sample_dataset_complete.csv", index=False)
    features, first, second = loader.preprocess_data(loader.load_from_csv())
    assert features.shape == (3, len(loader.feature_names))
    assert first.tolist() == [0, 1, 0]
    assert second.tolist() == [0, 0, 1]
    for invalid in [None, "Pending"]:
        frame.loc[0, "diagnosis"] = invalid
        with pytest.raises(ValueError, match="diagnosis"):
            loader.preprocess_data(frame)


def test_registry_validation_and_persistence(tmp_path):
    from app.services.training.model_registry import ModelRegistry

    path = tmp_path / "registry.json"
    registry = ModelRegistry(path)
    assert registry.get_active_model() is None
    assert registry.get_latest_model() is None
    artifact = tmp_path / "test.bin"
    artifact.write_bytes(b"synthetic")
    scores = {"alzheimer_auc_roc": 0.85, "parkinson_auc_roc": 0.81}
    for bad in [None, True, 0.1, np.inf, np.nan, 1.5]:
        invalid = dict(scores, alzheimer_auc_roc=bad)
        result = registry.register_and_maybe_activate(artifact, {}, invalid)
        assert not result["registered"]
    assert registry.list_models() == []
    result = registry.register_and_maybe_activate(artifact, {}, scores, version="fixture")
    assert result["registered"] and not result["activated"]
    registry = ModelRegistry(path)
    assert not registry.set_active_model("unknown")
    assert not registry.set_active_model("fixture")
    assert registry.get_active_model() is None
    assert not registry.get_model("fixture")["is_active"]
    with pytest.raises(ValueError, match="Force activation"):
        registry.register_and_maybe_activate(artifact, {}, scores, force=True)
    assert registry.get_latest_model()["weights_available"]
    artifact.unlink()
    assert not registry.get_model("fixture")["weights_available"]
