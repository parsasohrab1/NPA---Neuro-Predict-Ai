"""FHIR R4 read adapter and separate optional legacy resource builder."""
import pytest

pytestmark = [pytest.mark.asyncio, pytest.mark.integration]

try:
    from app.services.integration.fhir_service import FHIRService
except ImportError:
    FHIRService = None

legacy_service = pytest.mark.skipif(FHIRService is None, reason="Optional legacy FHIR builder unavailable")


async def test_fhir_patient_read(client, auth_headers, test_patient):
    for identifier in (test_patient.id, test_patient.patient_id):
        response = await client.get(f"/api/v1/fhir/Patient/{identifier}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == str(test_patient.id)


async def test_fhir_observations(client, auth_headers, test_medical_record):
    response = await client.get("/api/v1/fhir/Observation", headers=auth_headers,
                                params={"subject": f"Patient/{test_medical_record.patient_id}"})
    assert response.status_code == 200
    assert response.json()["total"] > 0
    assert all(row["resource"]["resourceType"] == "Observation" for row in response.json()["entry"])


async def test_fhir_report(client, auth_headers, test_prediction):
    response = await client.get(f"/api/v1/fhir/DiagnosticReport/{test_prediction.id}", headers=auth_headers)
    assert response.status_code == 200
    assert "not been clinically validated" in response.json()["conclusion"]


async def test_fhir_search_after_reassignment(client, auth_headers, test_prediction, test_patient, test_db):
    test_patient.assigned_doctor_id = None
    await test_db.commit()
    for path in ("Patient", "DiagnosticReport", f"Observation?patient={test_patient.id}"):
        response = await client.get(f"/api/v1/fhir/{path}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["total"] == 0
    for path in (f"Patient/{test_patient.patient_id}", f"DiagnosticReport/{test_prediction.id}"):
        response = await client.get(f"/api/v1/fhir/{path}", headers=auth_headers)
        assert response.status_code == 404


async def test_fhir_capability_statement(client, admin_auth_headers):
    response = await client.get("/api/v1/fhir/metadata", headers=admin_auth_headers)
    assert response.status_code == 200
    assert response.json()["resourceType"] == "CapabilityStatement"
    assert response.json()["fhirVersion"] == "4.0.1"


@legacy_service
async def test_fhir_service_create_patient():
    """Test FHIR service creating Patient resource"""
    fhir_service = FHIRService()
    
    patient = fhir_service.create_patient_resource(
        patient_id="test-123",
        name="Test Patient",
        birth_date="1980-01-01",
        gender="male"
    )
    
    assert patient.resource_type == "Patient"
    assert patient.id == "test-123"
    assert patient.gender == "male"


@legacy_service
async def test_fhir_service_create_bundle():
    """Test FHIR service creating Bundle"""
    fhir_service = FHIRService()
    
    patient = fhir_service.create_patient_resource(
        patient_id="test-123",
        name="Test Patient",
        birth_date="1980-01-01",
        gender="male"
    )
    
    observation = fhir_service.create_observation_resource(
        observation_id="obs-123",
        patient_id="test-123",
        code={"text": "MMSE Score"},
        value=28,
        effective_datetime="2024-01-15T10:00:00Z"
    )
    
    bundle = fhir_service.create_bundle([patient, observation])
    
    assert bundle.resource_type == "Bundle"
    assert len(bundle.entry) == 2


@legacy_service
async def test_fhir_resource_validation():
    """Test FHIR resource validation"""
    fhir_service = FHIRService()
    
    patient = fhir_service.create_patient_resource(
        patient_id="test-123",
        name="Test Patient",
        birth_date="1980-01-01",
        gender="male"
    )
    
    validation = fhir_service.validate_resource(patient)
    
    assert validation["valid"] == True
    assert len(validation["errors"]) == 0

