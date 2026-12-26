"""Assignment is checked on every request, including indirect record IDs."""

from datetime import datetime

import pytest

from app.models.imaging import ImagingModality, ImagingStudy
from app.models.longitudinal import LongitudinalEpisode

pytestmark = [pytest.mark.asyncio, pytest.mark.integration]


async def test_assigned_reads_and_reassignment(
    client, auth_headers, admin_auth_headers, test_db, test_patient, test_medical_record, test_prediction
):
    pid = test_patient.id
    episode = LongitudinalEpisode(patient_id=pid)
    study = ImagingStudy(
        medical_record_id=test_medical_record.id,
        study_id="synthetic",
        study_date=datetime.now(),
        modality=ImagingModality.MRI,
    )
    test_db.add_all([episode, study])
    await test_db.commit()
    paths = [
        f"reports/clinical?patient_id={pid}",
        f"analytics/longitudinal/{pid}",
        f"monitoring/clinical/longitudinal/{pid}",
        f"disease-tracking/patient/{pid}/features",
        f"disease-tracking/patient/{pid}/future-risk",
        f"disease-tracking/patient/{pid}/recommendations",
        f"longitudinal/{pid}/episodes",
        f"longitudinal/episodes/{episode.id}",
        f"longitudinal/episodes/{episode.id}/timeline",
        f"longitudinal/episodes/{episode.id}/alerts",
        f"longitudinal/episodes/{episode.id}/progression",
        f"longitudinal/episodes/{episode.id}/prediction?metric_key=mmse",
        f"imaging/studies/{study.id}/slices",
        f"data-fusion/patient/{pid}",
    ]
    for path in paths:
        response = await client.get("/api/v1/" + path, headers=auth_headers)
        assert response.status_code == 200, (path, response.text)
    test_patient.assigned_doctor_id = None
    await test_db.commit()
    for path in paths:
        response = await client.get("/api/v1/" + path, headers=auth_headers)
        assert response.status_code == 404, path
        admin = await client.get("/api/v1/" + path, headers=admin_auth_headers)
        assert admin.status_code == 200, path
    for path in ("reports/management", "analytics/population/statistics", "disease-tracking/all-patients/summary"):
        assert (await client.get("/api/v1/" + path, headers=auth_headers)).status_code == 403


async def test_fusion_record_must_belong_to_patient(client, auth_headers, test_patient, test_medical_record):
    payload = {
        "patient_id": "P-NEW",
        "first_name": "A",
        "last_name": "B",
        "date_of_birth": "1960-01-01",
        "gender": "female",
    }
    other = await client.post("/api/v1/patients", headers=auth_headers, json=payload)
    request = {"patient_id": other.json()["id"], "medical_record_id": test_medical_record.id}
    response = await client.post("/api/v1/data-fusion/generate", headers=auth_headers, json=request)
    assert response.status_code == 404


async def test_old_advice_never_resurfaces(client, auth_headers, test_prediction, test_db):
    row = test_prediction
    row.recommendations = "Immediate consultation"
    row.feature_importance = {"age": 0.9}
    row.attention_scores = {"MRI": 1.0}
    row.clinical_explanation = {
        "clinical_feature_importance": [{"feature_key": "age"}],
        "cohort_comparison": {"cohort_size": 12345},
        "progression_visualization": {"recommended_follow_up_months": 3, "trajectory_summary_en": row.recommendations},
    }
    await test_db.commit()
    for path in ("predictions", f"predictions/{row.id}", f"reports/clinical?patient_id={row.patient_id}"):
        response = await client.get("/api/v1/" + path, headers=auth_headers)
        assert response.status_code == 200
        assert "not been clinically validated" in response.text
        assert "Immediate" not in response.text
        assert "recommended_follow_up_months" not in response.text
        assert "MRI" not in response.text
        assert "feature_key" not in response.text
        assert "cohort_size" not in response.text
    assert row.feature_importance == {"age": 0.9}


async def test_alerts_and_legacy_monitoring(
    client, auth_headers, admin_auth_headers, test_prediction, test_patient, test_db
):
    from app.models.prediction import RiskLevel

    test_prediction.alzheimer_risk_level = RiskLevel.HIGH
    test_prediction.attention_scores = {"MRI": 1.0}
    test_prediction.feature_importance = {"age": 0.9}
    test_patient.assigned_doctor_id = None
    await test_db.commit()
    url = "/api/v1/monitoring/clinical/smart-alerts"
    assert (await client.get(url, headers=auth_headers)).json()["alerts"] == []
    alerts = (await client.get(url, headers=admin_auth_headers)).json()
    assert alerts["alerts"][0]["patient_id"] == test_patient.id
    for endpoint in ("multimodal-summary", "feature-importance", "ml-health", "model-performance"):
        response = await client.get("/api/v1/monitoring/ai/" + endpoint, headers=admin_auth_headers)
        assert response.status_code == 200
        assert "MRI" not in response.text
        if endpoint == "feature-importance":
            assert response.json()["features"] == []
        if endpoint == "multimodal-summary":
            assert response.json()["accuracy"] is None
            assert response.json()["modality_weights"] is None


async def test_score_summary_preserves_unknowns(client, admin_auth_headers, test_prediction):
    prefix = "/api/v1/disease-tracking/"
    response = await client.get(prefix + "all-patients/summary", headers=admin_auth_headers)
    assert response.status_code == 200
    summary = response.json()
    assert summary["medium_risk_alzheimer"] == 1
    assert summary["low_risk"] == 0
    assert summary["patients"][0]["parkinson_risk"] is None
    assert summary["patients"][0]["parkinson_level"] is None
    response = await client.get(prefix + "patient-classification", headers=admin_auth_headers)
    assert response.status_code == 200
    assert response.json()["patients"][0]["diagnosis"] == "unknown"
