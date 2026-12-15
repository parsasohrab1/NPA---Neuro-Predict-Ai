from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Dict, Any, List, Optional
import numpy as np
from datetime import datetime, timedelta

from ..core.security import require_role
from ..db.session import get_db
from ..models.patient import Patient, Gender
from ..models.medical_record import MedicalRecord
from ..models.prediction import Prediction, DiseaseType, RiskLevel

router = APIRouter(prefix="/analysis-3d", tags=["3D Analysis"])


@router.get("/data", summary="Get 3D analysis data")
async def get_3d_analysis_data(
    analysis_type: str = Query(..., description="Type of 3D analysis"),
    disease_filter: str = Query("all", description="Filter by disease type"),
    x_feature: str = Query("mmse_score", description="X-axis feature"),
    y_feature: str = Query("amyloid_beta", description="Y-axis feature"),
    z_feature: str = Query("hippocampal_volume", description="Z-axis feature"),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_role("admin")),
) -> Dict[str, Any]:
    """
    Get 3D analysis data based on selected features and filters
    """
    
    # Build query
    query = (
        select(Patient, MedicalRecord, Prediction)
        .join(MedicalRecord, Patient.id == MedicalRecord.patient_id, isouter=True)
        .join(Prediction, Patient.id == Prediction.patient_id, isouter=True)
    )
    
    # Apply disease filter
    if disease_filter != "all":
        if disease_filter == "alzheimer":
            query = query.where(Prediction.disease_type == DiseaseType.ALZHEIMER)
        elif disease_filter == "parkinson":
            query = query.where(Prediction.disease_type == DiseaseType.PARKINSON)
        elif disease_filter == "normal":
            raise HTTPException(status_code=422, detail="A low prediction score does not establish a normal diagnosis.")
    
    result = await db.execute(query)
    rows = result.all()
    
    if analysis_type == "scatter":
        return generate_scatter_plot(rows, x_feature, y_feature, z_feature)
    elif analysis_type == "surface":
        return generate_surface_plot(rows)
    elif analysis_type == "correlation":
        return generate_correlation_plot(rows)
    elif analysis_type == "feature-space":
        return generate_feature_space_plot(rows)
    elif analysis_type == "quality-control":
        return generate_quality_control_view(rows)
    
    return {"traces": [], "stats": {}}


def generate_scatter_plot(rows, x_feature, y_feature, z_feature) -> Dict[str, Any]:
    """Generate 3D scatter plot data"""
    
    # Group by disease type
    alzheimer_data = {"x": [], "y": [], "z": [], "text": []}
    parkinson_data = {"x": [], "y": [], "z": [], "text": []}
    normal_data = {"x": [], "y": [], "z": [], "text": []}
    
    for patient, medical_record, prediction in rows:
        if not medical_record:
            continue
            
        # Extract feature values
        x_val = get_feature_value(patient, medical_record, prediction, x_feature)
        y_val = get_feature_value(patient, medical_record, prediction, y_feature)
        z_val = get_feature_value(patient, medical_record, prediction, z_feature)
        
        if x_val is None or y_val is None or z_val is None:
            continue
        
        text = "Research record<br>"
        text += f"{x_feature}: {x_val:.2f}<br>"
        text += f"{y_feature}: {y_val:.2f}<br>"
        text += f"{z_feature}: {z_val:.2f}"
        
        # Categorize by disease
        if prediction and prediction.disease_type == DiseaseType.ALZHEIMER:
            alzheimer_data["x"].append(x_val)
            alzheimer_data["y"].append(y_val)
            alzheimer_data["z"].append(z_val)
            alzheimer_data["text"].append(text)
        elif prediction and prediction.disease_type == DiseaseType.PARKINSON:
            parkinson_data["x"].append(x_val)
            parkinson_data["y"].append(y_val)
            parkinson_data["z"].append(z_val)
            parkinson_data["text"].append(text)
        else:
            normal_data["x"].append(x_val)
            normal_data["y"].append(y_val)
            normal_data["z"].append(z_val)
            normal_data["text"].append(text)
    
    traces = []
    
    if alzheimer_data["x"]:
        traces.append({
            "type": "scatter3d",
            "mode": "markers",
            "name": "Alzheimer's",
            "x": alzheimer_data["x"],
            "y": alzheimer_data["y"],
            "z": alzheimer_data["z"],
            "text": alzheimer_data["text"],
            "marker": {
                "size": 6,
                "color": "#fbbf24",  # amber
                "opacity": 0.8,
                "line": {"width": 0.5, "color": "#ffffff"},
            },
        })
    
    if parkinson_data["x"]:
        traces.append({
            "type": "scatter3d",
            "mode": "markers",
            "name": "Parkinson's",
            "x": parkinson_data["x"],
            "y": parkinson_data["y"],
            "z": parkinson_data["z"],
            "text": parkinson_data["text"],
            "marker": {
                "size": 6,
                "color": "#a78bfa",  # purple
                "opacity": 0.8,
                "line": {"width": 0.5, "color": "#ffffff"},
            },
        })
    
    if normal_data["x"]:
        traces.append({
            "type": "scatter3d",
            "mode": "markers",
            "name": "Unclassified",
            "x": normal_data["x"],
            "y": normal_data["y"],
            "z": normal_data["z"],
            "text": normal_data["text"],
            "marker": {
                "size": 6,
                "color": "#34d399",  # emerald
                "opacity": 0.8,
                "line": {"width": 0.5, "color": "#ffffff"},
            },
        })
    
    stats = {
        "total_points": len(alzheimer_data["x"]) + len(parkinson_data["x"]) + len(normal_data["x"]),
        "alzheimer_count": len(alzheimer_data["x"]),
        "parkinson_count": len(parkinson_data["x"]),
        "normal_count": len(normal_data["x"]),
    }
    
    return {"traces": traces, "stats": stats}


ANALYSIS_FEATURES = ("mmse_score", "moca_score", "amyloid_beta", "tau_protein", "hippocampal_volume")


def complete_feature_rows(rows):
    values = []
    for _, record, _ in rows:
        if record is None:
            continue
        row = [getattr(record, name, None) for name in ANALYSIS_FEATURES]
        try:
            row = np.asarray(row, dtype=float)
        except (ValueError, TypeError):
            continue
        if np.isfinite(row).all():
            values.append(row)
    return np.asarray(values, dtype=float).reshape(-1, len(ANALYSIS_FEATURES))


def generate_surface_plot(rows):
    raise HTTPException(status_code=422, detail="A spatial image is required for a brain surface plot.")


def generate_correlation_plot(rows):
    values = complete_feature_rows(rows)
    if len(values) < 3:
        return {"traces": [], "stats": {"complete_records": len(values)}, "message": "Insufficient complete records"}
    varying = np.std(values, axis=0) > 0
    x, y, z, labels = [], [], [], []
    for i in range(len(ANALYSIS_FEATURES)):
        for j in range(len(ANALYSIS_FEATURES)):
            if not (varying[i] and varying[j]):
                continue
            corr = float(np.corrcoef(values[:, i], values[:, j])[0, 1])
            x.append(i); y.append(j); z.append(corr)
            labels.append(f"{ANALYSIS_FEATURES[i]} / {ANALYSIS_FEATURES[j]}: {corr:.3f}")
    return {"traces": [{"type":"scatter3d", "mode":"markers", "x":x, "y":y, "z":z, "text":labels}],
            "stats": {"complete_records":len(values), "features":list(ANALYSIS_FEATURES)}}


def generate_feature_space_plot(rows):
    values = complete_feature_rows(rows)
    if len(values) < 3:
        return {"traces": [], "stats": {"complete_records": len(values)}, "message": "Insufficient complete records"}
    scale = np.std(values, axis=0)
    standardized = (values - np.mean(values, axis=0)) / np.where(scale > 0, scale, 1)
    if not np.any(standardized):
        return {"traces": [], "stats": {"complete_records":len(values)}, "message":"No feature variation"}
    u, singular, _ = np.linalg.svd(standardized, full_matrices=False)
    coords = u[:, :3] * singular[:3]
    return {"traces":[{"type":"scatter3d", "mode":"markers", "name":"Research PCA",
                       "x":coords[:,0].tolist(), "y":coords[:,1].tolist(), "z":coords[:,2].tolist()}],
            "stats":{"complete_records":len(values), "features":list(ANALYSIS_FEATURES)}}


def get_feature_value(patient, medical_record, prediction, feature_name: str) -> Optional[float]:
    """Extract feature value from patient data"""
    
    # Cognitive scores
    if feature_name == "mmse_score" and medical_record:
        return medical_record.mmse_score
    elif feature_name == "moca_score" and medical_record:
        return medical_record.moca_score
    elif feature_name == "memory_score" and medical_record:
        return medical_record.memory_score
    elif feature_name == "attention_score" and medical_record:
        return medical_record.attention_score
    
    # Biomarkers
    elif feature_name == "amyloid_beta" and medical_record:
        return medical_record.amyloid_beta
    elif feature_name == "tau_protein" and medical_record:
        return medical_record.tau_protein
    elif feature_name == "dopamine_level" and medical_record:
        return medical_record.dopamine_level
    
    # Imaging
    elif feature_name == "hippocampal_volume" and medical_record:
        return medical_record.hippocampal_volume
    elif feature_name == "cortical_thickness" and medical_record:
        return medical_record.cortical_thickness
    elif feature_name == "brain_volume_total" and medical_record:
        return medical_record.brain_volume_total
    
    # Demographic
    elif feature_name == "age" and patient:
        if patient.date_of_birth:
            age = (datetime.now().date() - patient.date_of_birth).days / 365.25
            return age
    
    return None


def generate_quality_control_view(rows):
    raise HTTPException(status_code=422, detail="Imaging pipeline QC measurements are not available in this dataset.")
