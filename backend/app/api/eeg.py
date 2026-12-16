"""Authenticated EEG research inference endpoints.

This router remains separate from the MRI/clinical prediction API. It only
loads a locally trained ds004504 research artifact; it never fabricates output.
"""
from __future__ import annotations

import json
import logging
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

import joblib
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from ..core.security import require_role
from ..models.user import User
from ..services.eeg.features import extract_spectral_features

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/eeg", tags=["EEG Research"])

BACKEND_ROOT = Path(__file__).resolve().parents[2]
DATASET_DIR = BACKEND_ROOT.parent / "data" / "external" / "on004504"
ARTIFACT_DIR = BACKEND_ROOT / "artifacts" / "eeg_ds004504"
MODEL_PATH = ARTIFACT_DIR / "eeg_model.joblib"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
MAX_EXTRACTED_BYTES = 500 * 1024 * 1024
ALLOWED_ARCHIVE_SUFFIXES = {".set", ".fdt"}


@router.get("/status")
async def eeg_pipeline_status(current_user: User = Depends(require_role("doctor"))):
    """Report artifact availability without implying dataset download or training."""
    metrics = None
    if METRICS_PATH.is_file():
        try:
            metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            metrics = None

    participant_table_present = (DATASET_DIR / "participants.tsv").is_file()
    recording_count = len(list(DATASET_DIR.rglob("*_eeg.set"))) if DATASET_DIR.is_dir() else 0
    dataset_status = "complete" if participant_table_present and recording_count >= 88 else ("partial" if participant_table_present or recording_count else "not_downloaded")

    return {
        "pipeline": "ds004504_eeg_research",
        "model_available": MODEL_PATH.is_file(),
        "metrics_available": metrics is not None,
        "training_status": "trained_research_baseline" if MODEL_PATH.is_file() else "not_trained",
        "dataset_downloaded": dataset_status == "complete",
        "dataset_status": dataset_status,
        "recording_count": recording_count,
        "clinical_use": False,
        "metrics": metrics,
    }


@router.post("/predict")
async def predict_eeg_archive(
    file: UploadFile = File(..., description="ZIP containing one EEGLAB .set and optional companion .fdt"),
    current_user: User = Depends(require_role("doctor")),
):
    """Run the locally trained research model on one EEGLAB recording archive."""
    if not MODEL_PATH.is_file():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="EEG research model is not trained/installed. No prediction was generated.",
        )
    if not file.filename or Path(file.filename).suffix.lower() != ".zip":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Upload a ZIP containing one .set file and its optional .fdt companion.")

    try:
        with tempfile.TemporaryDirectory(prefix="neuropredict-eeg-") as temp_name:
            temp_dir = Path(temp_name)
            archive_path = temp_dir / "recording.zip"
            total_upload = 0
            with archive_path.open("wb") as target:
                while True:
                    chunk = await file.read(1024 * 1024)
                    if not chunk:
                        break
                    total_upload += len(chunk)
                    if total_upload > MAX_UPLOAD_BYTES:
                        raise HTTPException(status_code=413, detail="EEG archive exceeds 200 MB upload limit.")
                    target.write(chunk)

            try:
                archive = zipfile.ZipFile(archive_path)
            except zipfile.BadZipFile as exc:
                raise HTTPException(status_code=400, detail="Invalid ZIP archive.") from exc

            with archive:
                members = [item for item in archive.infolist() if not item.is_dir()]
                if not members or len(members) > 2:
                    raise HTTPException(status_code=400, detail="Archive must contain one .set file and at most one .fdt companion.")
                set_members = []
                extracted_total = 0
                for item in members:
                    member_path = PurePosixPath(item.filename)
                    suffix = Path(member_path.name).suffix.lower()
                    if member_path.is_absolute() or len(member_path.parts) != 1 or ".." in member_path.parts or "\\" in item.filename:
                        raise HTTPException(status_code=400, detail="Archive paths must be flat filenames; nested or unsafe paths are rejected.")
                    if suffix not in ALLOWED_ARCHIVE_SUFFIXES:
                        raise HTTPException(status_code=400, detail="Only .set and .fdt files are accepted.")
                    extracted_total += item.file_size
                    if item.file_size < 0 or extracted_total > MAX_EXTRACTED_BYTES:
                        raise HTTPException(status_code=413, detail="Uncompressed EEG archive exceeds 500 MB.")
                    destination = temp_dir / member_path.name
                    with archive.open(item) as source, destination.open("wb") as target:
                        while True:
                            chunk = source.read(1024 * 1024)
                            if not chunk:
                                break
                            target.write(chunk)
                    if suffix == ".set":
                        set_members.append(destination)

            if len(set_members) != 1:
                raise HTTPException(status_code=400, detail="Archive must contain exactly one .set recording.")

            try:
                vector, feature_names = extract_spectral_features(set_members[0])
                bundle = joblib.load(MODEL_PATH)
                if bundle.get("clinical_use") is not False or bundle.get("dataset") != "on004504":
                    raise ValueError("Unexpected model artifact metadata")
                if feature_names != bundle.get("feature_names"):
                    raise ValueError("Uploaded EEG feature schema does not match the trained model")
                model = bundle["model"]
                probabilities = model.predict_proba(vector.reshape(1, -1))[0]
                predicted_label = str(model.classes_[int(np.argmax(probabilities))])
            except ImportError as exc:
                logger.exception("EEG inference dependency missing")
                raise HTTPException(status_code=503, detail="EEG processing dependencies are unavailable.") from exc
            except Exception as exc:
                logger.exception("EEG research inference failed")
                raise HTTPException(status_code=422, detail="EEG file could not be processed by the research model.") from exc

            return {
                "model": "ds004504-eeg-svm",
                "prediction": predicted_label,
                "class_probabilities": {str(label): float(score) for label, score in zip(model.classes_, probabilities)},
                "interpretation": "research_only_not_a_diagnosis",
                "clinical_use": False,
            }
    finally:
        await file.close()
