"""Load the CC0 AHEPA clinical table as a separate cohort."""
import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent


def load():
    manifest = json.loads((ROOT / "source.json").read_text())
    path = ROOT / "participants.tsv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != manifest["sha256"]["participants.tsv"]:
        raise ValueError("Participant table checksum mismatch")
    data = pd.read_csv(path, sep="\t")
    if len(data) != 88 or data.participant_id.duplicated().any() or data.isna().any().any():
        raise ValueError("Unexpected participant table")
    if not data.Gender.isin(["M", "F"]).all() or not data.Group.isin(["A", "F", "C"]).all():
        raise ValueError("Unknown group or gender")
    if not data.MMSE.between(0, 30).all():
        raise ValueError("Invalid MMSE")
    return pd.DataFrame({
        "subject": data.participant_id, "age": data.Age,
        "gender_encoded": (data.Gender == "M").astype(int),
        "mmse_score": data.MMSE, "alzheimer_label": (data.Group == "A").astype(int),
        "source_group": data.Group
    })
