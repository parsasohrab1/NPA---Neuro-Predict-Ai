"""
Patient Management API Endpoints
"""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import require_role
from ..db.session import get_db
from ..models.medical_record import MedicalRecord
from ..models.patient import Patient
from ..models.user import User
from ..schemas.medical_record import MedicalRecordCreate, MedicalRecordResponse
from ..schemas.patient import PatientCreate, PatientResponse, PatientUpdate
from ..services.prediction_access import can_access_patient

router = APIRouter(prefix="/patients", tags=["Patients"])


@router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=PatientResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_patient(
    patient_data: PatientCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Create a new patient (assigned doctor or administrator)"""
    # Check if patient_id already exists
    result = await db.execute(
        select(Patient).where(Patient.patient_id == patient_data.patient_id)
    )
    existing_patient = result.scalar_one_or_none()
    
    if existing_patient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Patient with ID {patient_data.patient_id} already exists"
        )
    
    # Create new patient
    values = patient_data.model_dump()
    if current_user.role != "admin":
        if values.get("assigned_doctor_id") not in (None, current_user.id) or current_user.role != "doctor":
            raise HTTPException(status_code=403, detail="Cannot assign another clinician")
        values["assigned_doctor_id"] = current_user.id
    new_patient = Patient(**values)
    db.add(new_patient)
    await db.commit()
    await db.refresh(new_patient)
    
    return new_patient


@router.get("", response_model=List[PatientResponse])
@router.get("/", response_model=List[PatientResponse], include_in_schema=False)
async def get_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Get list of patients with pagination"""
    query = select(Patient)
    if current_user.role != "admin":
        if current_user.role != "doctor":
            query = query.where(False)
        else:
            query = query.where(Patient.assigned_doctor_id == current_user.id)

    # Search filter
    if search:
        query = query.where(
            (Patient.first_name.ilike(f"%{search}%")) |
            (Patient.last_name.ilike(f"%{search}%")) |
            (Patient.patient_id.ilike(f"%{search}%"))
        )
    
    # Apply pagination
    query = query.order_by(Patient.id).offset(skip).limit(limit)
    
    result = await db.execute(query)
    patients = result.scalars().all()
    
    return patients


@router.get("/{patient_id}/medical-records", response_model=List[MedicalRecordResponse])
async def get_patient_medical_records(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Get medical records for a patient"""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    patient = result.scalar_one_or_none()
    if not patient or not can_access_patient(current_user, patient):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    result = await db.execute(
        select(MedicalRecord)
        .where(MedicalRecord.patient_id == patient_id)
        .order_by(MedicalRecord.visit_date.desc())
    )
    records = result.scalars().all()
    return records


@router.post("/{patient_id}/medical-records", response_model=MedicalRecordResponse, status_code=status.HTTP_201_CREATED)
async def create_patient_medical_record(
    patient_id: int,
    record_data: MedicalRecordCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Create a new medical record for a patient"""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    patient = result.scalar_one_or_none()
    if not patient or not can_access_patient(current_user, patient):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    medical_record = MedicalRecord(
        patient_id=patient_id,
        **record_data.model_dump()
    )
    db.add(medical_record)
    await db.commit()
    await db.refresh(medical_record)
    return medical_record


@router.get("/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Get patient by ID"""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    patient = result.scalar_one_or_none()
    
    if not patient or not can_access_patient(current_user, patient):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    
    return patient


@router.put("/{patient_id}", response_model=PatientResponse)
async def update_patient(
    patient_id: int,
    patient_data: PatientUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("doctor"))
):
    """Update patient information"""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    patient = result.scalar_one_or_none()
    
    if not patient or not can_access_patient(current_user, patient):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    
    # Update fields
    update_data = patient_data.model_dump(exclude_unset=True)
    if "assigned_doctor_id" in update_data and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Only administrators can change assignments")
    for field, value in update_data.items():
        setattr(patient, field, value)
    
    await db.commit()
    await db.refresh(patient)
    
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role("admin"))
):
    """Delete a patient (requires admin role)"""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    patient = result.scalar_one_or_none()
    
    if not patient or not can_access_patient(current_user, patient):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient with ID {patient_id} not found"
        )
    
    await db.delete(patient)
    await db.commit()
    
    return None

