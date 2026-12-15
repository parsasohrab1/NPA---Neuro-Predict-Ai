"""
Models Package
"""
from .user import User, UserRole
from .patient import Patient, Gender
from .medical_record import MedicalRecord
from .imaging import ImagingStudy, ImagingModality
from .prediction import Prediction, DiseaseType, RiskLevel
from .audit import AuditLog

__all__ = [
    "User",
    "UserRole",
    "Patient",
    "Gender",
    "MedicalRecord",
    "ImagingStudy",
    "ImagingModality",
    "Prediction",
    "DiseaseType",
    "RiskLevel",
    "AuditLog",
]


# Register models referenced by relationship names before SQLAlchemy configures
# mappers. Importing only an individual API module must also work.
from . import security, longitudinal, data_fusion_report
