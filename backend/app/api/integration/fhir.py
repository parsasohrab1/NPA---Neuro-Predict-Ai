"""HL7 FHIR R4 adapter endpoints (read/search backed by NeuroPredict DB)."""
from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...core.config import settings
from ...core.security import require_role
from ...db.session import get_db
from ...models.medical_record import MedicalRecord
from ...models.patient import Patient
from ...models.prediction import Prediction
from ...models.user import User
from ...services.integration.fhir_mappers import (
    build_capability_statement,
    build_searchset_bundle,
    medical_record_to_observations,
    patient_to_fhir,
    prediction_to_diagnostic_report,
)
from ...services.prediction_access import scoped_patients, scoped_predictions

router = APIRouter(prefix="/fhir", tags=["FHIR"])


def _base_url(request: Request) -> str:
    """Public URL prefix where these FHIR resources are served."""
    return f"{request.url.scheme}://{request.url.netloc}{settings.API_V1_PREFIX}/fhir"


def _operation_outcome(severity: str, code: str, diagnostics: str) -> dict[str, Any]:
    """Build a minimal FHIR ``OperationOutcome`` payload."""
    return {
        "resourceType": "OperationOutcome",
        "issue": [
            {
                "severity": severity,
                "code": code,
                "diagnostics": diagnostics,
            }
        ],
    }


# --- metadata ---------------------------------------------------------------

@router.get("/metadata", dependencies=[Depends(require_role("admin"))])
async def get_capability_statement() -> dict[str, Any]:
    """FHIR ``CapabilityStatement``."""
    return build_capability_statement()


# --- Patient ----------------------------------------------------------------

async def _resolve_patient(db: AsyncSession, patient_id: str, current_user: User) -> Optional[Patient]:
    """Resolve a Patient by numeric internal id or by external ``patient_id``."""
    stmt = scoped_patients(current_user)
    if patient_id.isdigit():
        stmt = stmt.where(Patient.id == int(patient_id))
    else:
        stmt = stmt.where(Patient.patient_id == patient_id)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


@router.get("/Patient/{patient_id}")
async def read_patient(
    patient_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """Read a Patient by id (internal numeric id or external ``patient_id``)."""
    patient = await _resolve_patient(db, patient_id, current_user)
    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_operation_outcome("error", "not-found", f"Patient '{patient_id}' not found"),
        )
    return patient_to_fhir(patient)


@router.get("/Patient")
async def search_patient(
    request: Request,
    identifier: Optional[str] = Query(None, description="External patient identifier"),
    _id: Optional[str] = Query(None, alias="_id"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """Search Patient by ``identifier`` or ``_id`` (returns a searchset Bundle)."""
    stmt = scoped_patients(current_user)
    if _id and _id.isdigit():
        stmt = stmt.where(Patient.id == int(_id))
    if identifier:
        stmt = stmt.where(Patient.patient_id == identifier)
    result = await db.execute(stmt.limit(50))
    patients = list(result.scalars().all())
    return build_searchset_bundle(
        (patient_to_fhir(p) for p in patients),
        base_url=_base_url(request),
    )


# --- Observation ------------------------------------------------------------

@router.get("/Observation")
async def search_observation(
    request: Request,
    subject: Optional[str] = Query(None, description="Patient/{id} reference"),
    patient: Optional[str] = Query(None, description="Patient id (shortcut)"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """Search Observations for a patient (vital signs / labs / cognitive scores)."""
    pid: Optional[str] = patient
    if subject and subject.startswith("Patient/"):
        pid = subject.split("/", 1)[1]
    if not pid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_operation_outcome(
                "error",
                "invalid",
                "subject=Patient/{id} or patient={id} query parameter is required",
            ),
        )
    target = await _resolve_patient(db, pid, current_user)
    if target is None:
        return build_searchset_bundle((), base_url=_base_url(request))

    result = await db.execute(
        select(MedicalRecord)
        .where(MedicalRecord.patient_id == target.id)
        .order_by(MedicalRecord.visit_date.desc())
        .limit(20)
    )
    records = list(result.scalars().all())
    observations: list[dict[str, Any]] = []
    for record in records:
        observations.extend(medical_record_to_observations(record))
    return build_searchset_bundle(observations, base_url=_base_url(request))


# --- DiagnosticReport -------------------------------------------------------

@router.get("/DiagnosticReport/{report_id}")
async def read_diagnostic_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """Read a DiagnosticReport for a stored prediction."""
    if not report_id.isdigit():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=_operation_outcome("error", "invalid", "DiagnosticReport id must be numeric"),
        )
    result = await db.execute(scoped_predictions(current_user).where(Prediction.id == int(report_id)))
    prediction = result.scalar_one_or_none()
    if prediction is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_operation_outcome("error", "not-found", "DiagnosticReport not found"),
        )
    return prediction_to_diagnostic_report(prediction)


@router.get("/DiagnosticReport")
async def search_diagnostic_report(
    request: Request,
    subject: Optional[str] = Query(None),
    patient: Optional[str] = Query(None),
    status_param: Optional[str] = Query(None, alias="status"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """Search DiagnosticReports by patient (status filter is currently no-op)."""
    pid: Optional[str] = patient
    if subject and subject.startswith("Patient/"):
        pid = subject.split("/", 1)[1]

    stmt = scoped_predictions(current_user)
    if pid:
        target = await _resolve_patient(db, pid, current_user)
        if target is None:
            return build_searchset_bundle((), base_url=_base_url(request))
        stmt = stmt.where(Prediction.patient_id == target.id)
    stmt = stmt.order_by(Prediction.created_at.desc()).limit(50)

    result = await db.execute(stmt)
    predictions = list(result.scalars().all())
    return build_searchset_bundle(
        (prediction_to_diagnostic_report(p) for p in predictions),
        base_url=_base_url(request),
    )


# --- ImagingStudy (searchset placeholder, returns empty bundle) -------------

@router.get("/ImagingStudy")
async def search_imaging_study(
    request: Request,
    patient: Optional[str] = Query(None),
    modality: Optional[str] = Query(None),
    current_user: User = Depends(require_role("doctor")),
) -> dict[str, Any]:
    """ImagingStudy search.

    The DICOM index is not yet exposed as FHIR resources; we return an empty
    searchset bundle so clients can detect "no results" deterministically
    instead of receiving a 501. ``CapabilityStatement`` advertises this
    accurately.
    """
    return build_searchset_bundle((), base_url=_base_url(request))
