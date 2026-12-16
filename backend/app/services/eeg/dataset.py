"""BIDS-style participant and EEGLAB recording discovery for ds004504."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

LABELS = {"A": "AD", "C": "CN", "F": "FTD"}
CLASS_NAMES = ("AD", "CN", "FTD")


@dataclass(frozen=True)
class EEGRecording:
    subject_id: str
    label: str
    path: Path


def load_participants(participants_file: Path) -> dict[str, str]:
    """Return subject_id -> normalized diagnosis from participants.tsv."""
    if not participants_file.is_file():
        raise FileNotFoundError(f"Missing participants.tsv: {participants_file}")

    labels: dict[str, str] = {}
    with participants_file.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames or "participant_id" not in reader.fieldnames or "Group" not in reader.fieldnames:
            raise ValueError("participants.tsv must contain participant_id and Group columns")

        for row in reader:
            subject = (row.get("participant_id") or "").strip()
            group = (row.get("Group") or "").strip().upper()
            if not subject:
                continue
            if group not in LABELS:
                raise ValueError(f"Unknown Group={group!r} for {subject}; expected one of {sorted(LABELS)}")
            labels[subject] = LABELS[group]

    if not labels:
        raise ValueError("participants.tsv contains no labeled participants")
    return labels


def discover_recordings(dataset_dir: Path, prefer_derivatives: bool = True) -> list[EEGRecording]:
    """Find one EEGLAB .set file per participant; prefer denoised derivatives."""
    dataset_dir = dataset_dir.expanduser().resolve()
    labels = load_participants(dataset_dir / "participants.tsv")
    candidates = sorted(dataset_dir.rglob("*_eeg.set"))
    recordings: list[EEGRecording] = []

    for subject_id, label in sorted(labels.items()):
        subject_files = [p for p in candidates if subject_id in p.parts or p.name.startswith(subject_id + "_")]
        if not subject_files:
            continue

        if prefer_derivatives:
            derivative_files = [p for p in subject_files if "derivatives" in p.parts]
            chosen_pool = derivative_files or subject_files
        else:
            raw_files = [p for p in subject_files if "derivatives" not in p.parts]
            chosen_pool = raw_files or subject_files

        # A participant may have more than one derivative/export. Use one deterministic
        # recording per person so repeated files cannot inflate the sample count.
        chosen = sorted(chosen_pool, key=lambda p: (len(p.parts), str(p)))[0]
        recordings.append(EEGRecording(subject_id=subject_id, label=label, path=chosen))

    if not recordings:
        raise FileNotFoundError(
            f"No *_eeg.set recordings found under {dataset_dir}. "
            "Download ds004504 including derivatives, or check the dataset directory."
        )
    return recordings
