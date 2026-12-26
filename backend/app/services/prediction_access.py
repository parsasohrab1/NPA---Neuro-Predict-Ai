"""Patient-scoped access for prediction records."""
from sqlalchemy import select

from ..models.patient import Patient
from ..models.prediction import Prediction


def can_access_patient(user, patient):
    """Prediction access is limited to the assigned clinician or an administrator."""
    return user.role == "admin" or (
        user.role == "doctor" and patient.assigned_doctor_id == user.id
    )


def scoped_patients(user):
    query = select(Patient)
    if user.role == "admin":
        return query
    if user.role != "doctor":
        return query.where(False)
    return query.where(Patient.assigned_doctor_id == user.id)


def scoped_predictions(user):
    query = select(Prediction).join(Patient, Patient.id == Prediction.patient_id)
    if user.role != "admin":
        if user.role != "doctor":
            return query.where(False)
        query = query.where(Patient.assigned_doctor_id == user.id)
    return query


