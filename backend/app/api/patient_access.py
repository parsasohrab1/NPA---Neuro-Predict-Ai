"""Resolve patient ownership from database records before serving clinical data."""

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.security import require_role
from ..db.session import get_db
from ..models.imaging import ImagingStudy
from ..models.longitudinal import LongitudinalEpisode
from ..models.medical_record import MedicalRecord
from ..models.patient import Patient
from ..models.user import User
from ..services.prediction_access import can_access_patient


async def check_patient(db: AsyncSession, user: User, patient_id: int | None) -> Patient:
    patient = await db.get(Patient, patient_id) if patient_id is not None else None
    if patient is None or not can_access_patient(user, patient):
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


async def require_patient(
    patient_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role("doctor")),
):
    return await check_patient(db, user, patient_id)


async def require_episode(
    episode_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role("doctor")),
):
    owner = await db.scalar(select(LongitudinalEpisode.patient_id).where(LongitudinalEpisode.id == episode_id))
    return await check_patient(db, user, owner)


async def require_study(
    study_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_role("doctor")),
):
    owner = await db.scalar(
        select(MedicalRecord.patient_id)
        .join(ImagingStudy, ImagingStudy.medical_record_id == MedicalRecord.id)
        .where(ImagingStudy.id == study_id)
    )
    return await check_patient(db, user, owner)
