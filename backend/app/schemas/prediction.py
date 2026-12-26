"""
Prediction Schemas
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator

from ..core.research import MODEL_WARNING
from ..models.prediction import DiseaseType, RiskLevel

# --- Clinical Explainability (Explainable AI for physicians) ---


class ClinicalFeatureImportanceItem(BaseModel):
    """Single feature with clinical labels and interpretation."""
    feature_key: str
    clinical_label_fa: str
    clinical_label_en: str
    importance: float = Field(..., ge=0.0, le=1.0)
    interpretation_fa: Optional[str] = None
    interpretation_en: Optional[str] = None


class CohortDiseaseSummary(BaseModel):
    """Cohort distribution summary for one disease (Alzheimer or Parkinson)."""
    patient_percentile: Optional[float] = None
    cohort_min: Optional[float] = None
    cohort_p25: Optional[float] = None
    cohort_median: Optional[float] = None
    cohort_p75: Optional[float] = None
    cohort_max: Optional[float] = None
    cohort_size: Optional[int] = None
    summary_fa: Optional[str] = None
    summary_en: Optional[str] = None


class CohortComparison(BaseModel):
    """Comparison of this patient's risk to a similar cohort."""
    cohort_size: int = 0
    cohort_description_fa: Optional[str] = None
    cohort_description_en: Optional[str] = None
    alzheimer: Optional[CohortDiseaseSummary] = None
    parkinson: Optional[CohortDiseaseSummary] = None


class ProgressionVisualization(BaseModel):
    """Data for neurological progression visualization."""
    has_longitudinal_data: bool = False
    trend_data: Optional[Dict[str, Any]] = None
    risk_context: Optional[Dict[str, str]] = None


class ClinicalExplanation(BaseModel):
    """Patient-specific trends only. Historical cohort summaries were unscoped."""

    @field_validator("cohort_comparison", mode="before")
    @classmethod
    def omit_unscoped_cohort(cls, value):
        return None

    @field_validator("clinical_feature_importance", mode="before")
    @classmethod
    def omit_legacy_importance(cls, value):
        return []

    clinical_feature_importance: List[ClinicalFeatureImportanceItem] = Field(default_factory=list)
    cohort_comparison: Optional[CohortComparison] = None
    progression_visualization: Optional[ProgressionVisualization] = None


class PredictionRequest(BaseModel):
    patient_id: int
    disease_type: DiseaseType = DiseaseType.BOTH
    include_imaging: bool = True
    include_biomarkers: bool = True
    include_genetic: bool = True


class AlzheimerPrediction(BaseModel):
    risk_score: float = Field(..., ge=0.0, le=1.0)
    risk_level: RiskLevel
    confidence: float = Field(..., ge=0.0, le=1.0, description="Score extremity, not calibrated confidence")


class ParkinsonPrediction(BaseModel):
    risk_score: float = Field(..., ge=0.0, le=1.0)
    risk_level: RiskLevel
    confidence: float = Field(..., ge=0.0, le=1.0, description="Score extremity, not calibrated confidence")


class PredictionResponse(BaseModel):
    id: int
    patient_id: int
    disease_type: DiseaseType
    
    alzheimer_prediction: Optional[AlzheimerPrediction] = None
    parkinson_prediction: Optional[ParkinsonPrediction] = None
    
    model_version: Optional[str] = None
    model_name: Optional[str] = None

    warning: str = MODEL_WARNING

    @field_validator("recommendations", "feature_importance", "attention_scores", mode="before")
    @classmethod
    def suppress_legacy_outputs(cls, value):
        # Older database rows contain invented attributions and clinical advice.
        return None

    feature_importance: Optional[Dict[str, float]] = None
    attention_scores: Optional[Dict[str, float]] = Field(
        None,
        description="Unavailable for the current model",
    )
    clinical_explanation: Optional[ClinicalExplanation] = Field(
        None,
        description="Observed longitudinal data for this patient",
    )
    recommendations: Optional[str] = None
    follow_up_date: Optional[datetime] = None
    
    is_reviewed: bool = False
    reviewed_by: Optional[int] = None
    reviewed_at: Optional[datetime] = None
    
    created_at: datetime
    created_by: int
    
    class Config:
        from_attributes = True


class PredictionReview(BaseModel):
    review_notes: str
    approved: bool = True

