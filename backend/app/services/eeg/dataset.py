"""Load BIDS EEG recordings and build one feature row per participant.

MNE is imported lazily so the rest of the backend does not require EEG extras
unless this research pipeline is used.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd
from scipy.signal import welch

LABEL_ALIASES = {
    "A": "Alzheimer", "AD": "Alzheimer", "ALZHEIMER": "Alzheimer",
    "ALZHEIMERS": "Alzheimer", "ALZHEIMERDISEASE": "Alzheimer",
    "ALZHEIMERSDISEASE": "Alzheimer",
    "F": "FTD", "FTD": "FTD", "FRONTOTEMPORALDEMENTIA": "FTD",
    "FRONTOTEMPORAL": "FTD",
    "C": "Healthy", "CN": "Healthy", "HC": "Healthy",
    "CONTROL": "Healthy", "HEALTHY": "Healthy", "HEALTHYCONTROL": "Healthy",
    "HEALTHYCONTROLS": "Healthy",
}
LABEL_COLUMNS = ("group", "diagnosis", "condition", "participant_group", "disease")
RECORDING_SUFFIXES = {".set", ".edf", ".bdf", ".vhdr", ".fif"}

def canonical_subject_id(value: object) -> str:
    """Normalize BIDS subject IDs so 'sub-001' and '001' match."""
    return re.sub(r"^sub-", "", str(value).strip(), flags=re.IGNORECASE)

def normalize_diagnosis(value: object) -> str | None:
    key = re.sub(r"[^A-Z0-9]", "", str(value).upper())
    return LABEL_ALIASES.get(key)

def load_participant_labels(participants_file: str | Path) -> dict[str, str]:
    """Read participants.tsv and map participant IDs to supported diagnoses."""
    path = Path(participants_file)
    if not path.is_file():
        raise FileNotFoundError(f"participants.tsv not found: {path}")
    frame = pd.read_csv(path, sep="\t", dtype=str)
    # BIDS metadata may use title-case headers (this cohort uses "Group").
    columns_by_normalized_name = {
        re.sub(r"[^a-z0-9]", "", str(column).lower()): column
        for column in frame.columns
    }
    id_column = next(
        (columns_by_normalized_name[name] for name in ("participantid", "participant", "subjectid")
         if name in columns_by_normalized_name),
        None,
    )
    label_column = next(
        (columns_by_normalized_name[name] for name in
         ("group", "diagnosis", "condition", "participantgroup", "disease")
         if name in columns_by_normalized_name),
        None,
    )
    if id_column is None or label_column is None:
        raise ValueError(
            "participants.tsv must contain participant_id and one diagnosis/group column; "
            f"found columns: {list(frame.columns)}"
        )
    labels: dict[str, str] = {}
    unknown: set[str] = set()
    for _, row in frame.iterrows():
        subject = canonical_subject_id(row[id_column])
        label = normalize_diagnosis(row[label_column])
        if not label:
            unknown.add(str(row[label_column]))
            continue
        labels[subject] = label
    if unknown:
        raise ValueError(
            "Unrecognized diagnosis values in participants.tsv: "
            + ", ".join(sorted(unknown))
            + ". Update LABEL_ALIASES only after checking the dataset documentation."
        )
    if not labels:
        raise ValueError("No participant labels were found in participants.tsv")
    return labels

def discover_recordings(dataset_root: str | Path, include_derivatives: bool = False) -> list[Path]:
    root = Path(dataset_root)
    if not root.is_dir():
        raise FileNotFoundError(f"Dataset directory not found: {root}")
    recordings = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in RECORDING_SUFFIXES:
            continue
        if not include_derivatives and "derivatives" in {p.lower() for p in path.parts}:
            continue
        if re.search(r"sub-[^_/]+", str(path), flags=re.IGNORECASE):
            recordings.append(path)
    return sorted(recordings)

def _read_raw(path: Path):
    import mne

    suffix = path.suffix.lower()
    if suffix == ".set":
        return mne.io.read_raw_eeglab(path, preload=True, verbose="ERROR")
    if suffix == ".vhdr":
        return mne.io.read_raw_brainvision(path, preload=True, verbose="ERROR")
    if suffix == ".edf":
        return mne.io.read_raw_edf(path, preload=True, verbose="ERROR")
    if suffix == ".bdf":
        return mne.io.read_raw_bdf(path, preload=True, verbose="ERROR")
    if suffix == ".fif":
        return mne.io.read_raw_fif(path, preload=True, verbose="ERROR")
    raise ValueError(f"Unsupported EEG recording: {path}")

def extract_window_features(signal: np.ndarray, sfreq: float) -> dict[str, float]:
    """Extract compact channel-aggregated spectral and Hjorth features."""
    data = np.asarray(signal, dtype=np.float64)
    if data.ndim != 2 or data.shape[0] == 0 or data.shape[1] < 8:
        raise ValueError("EEG window must be a non-empty channels × samples array")
    if not np.isfinite(data).all() or sfreq <= 0:
        raise ValueError("EEG data and sampling frequency must be finite and valid")
    nperseg = min(data.shape[1], max(8, int(sfreq * 2)))
    freqs, psd = welch(data, fs=sfreq, axis=1, nperseg=nperseg)
    total_mask = (freqs >= 1.0) & (freqs <= min(40.0, sfreq / 2))
    total_power = np.trapz(psd[:, total_mask], freqs[total_mask], axis=1) if total_mask.sum() > 1 else np.zeros(data.shape[0])
    total_power = np.maximum(total_power, np.finfo(float).eps)
    features: dict[str, float] = {}
    bands = {"delta": (1.0, 4.0), "theta": (4.0, 8.0), "alpha": (8.0, 13.0),
             "beta": (13.0, 30.0), "gamma": (30.0, 40.0)}
    for name, (low, high) in bands.items():
        mask = (freqs >= low) & (freqs < min(high, sfreq / 2))
        power = np.trapz(psd[:, mask], freqs[mask], axis=1) if mask.sum() > 1 else np.zeros(data.shape[0])
        relative = power / total_power
        features[f"{name}_relative_mean"] = float(np.mean(relative))
        features[f"{name}_relative_std"] = float(np.std(relative))
    normalized = psd / np.maximum(psd.sum(axis=1, keepdims=True), np.finfo(float).eps)
    entropy = -np.sum(normalized * np.log(np.maximum(normalized, 1e-12)), axis=1)
    entropy /= np.log(max(psd.shape[1], 2))
    variance = np.var(data, axis=1)
    first_var = np.var(np.diff(data, axis=1), axis=1)
    second_var = np.var(np.diff(data, n=2, axis=1), axis=1)
    mobility = np.sqrt(first_var / np.maximum(variance, 1e-12))
    complexity = np.sqrt(second_var / np.maximum(first_var, 1e-12)) / np.maximum(mobility, 1e-12)
    features["spectral_entropy_mean"] = float(np.mean(entropy))
    features["hjorth_mobility_mean"] = float(np.mean(mobility))
    features["hjorth_complexity_mean"] = float(np.mean(complexity))
    return features

def _recording_window_features(path: Path, window_seconds: float) -> list[dict[str, float]]:
    raw = _read_raw(path)
    raw.pick(picks="eeg", verbose="ERROR")
    if len(raw.ch_names) == 0:
        raise ValueError(f"No EEG channels found in {path}")
    sfreq = float(raw.info["sfreq"])
    nyquist = sfreq / 2.0
    high = min(40.0, nyquist - 1.0)
    if high <= 1.0:
        raise ValueError(f"Sampling rate too low for EEG preprocessing in {path}: {sfreq}")
    raw.filter(l_freq=1.0, h_freq=high, verbose="ERROR")
    notch = [f for f in (50.0, 60.0) if f < nyquist]
    if notch:
        raw.notch_filter(freqs=notch, verbose="ERROR")
    data = raw.get_data()
    width = max(8, int(window_seconds * sfreq))
    if data.shape[1] < width:
        if data.shape[1] < int(2 * sfreq):
            raise ValueError(f"Recording shorter than two seconds: {path}")
        starts = [0]
        width = data.shape[1]
    else:
        starts = range(0, data.shape[1] - width + 1, width)
    return [extract_window_features(data[:, start:start + width], sfreq) for start in starts]

def build_feature_table(
    dataset_root: str | Path,
    window_seconds: float = 10.0,
    include_derivatives: bool = False,
) -> pd.DataFrame:
    """Build one aggregated row per participant (never one row per EEG window)."""
    if window_seconds <= 0:
        raise ValueError("window_seconds must be positive")
    root = Path(dataset_root)
    labels = load_participant_labels(root / "participants.tsv")
    recordings = discover_recordings(root, include_derivatives=include_derivatives)
    if not recordings:
        raise FileNotFoundError(f"No supported EEG recordings found under {root}")
    subject_windows: dict[str, list[dict[str, float]]] = {}
    unmatched: set[str] = set()
    for path in recordings:
        match = re.search(r"sub-([^_/]+)", str(path), flags=re.IGNORECASE)
        if not match:
            continue
        subject = canonical_subject_id(match.group(1))
        if subject not in labels:
            unmatched.add(subject)
            continue
        subject_windows.setdefault(subject, []).extend(_recording_window_features(path, window_seconds))
    rows = []
    for subject, windows in sorted(subject_windows.items()):
        if not windows:
            continue
        frame = pd.DataFrame(windows)
        row: dict[str, object] = {"subject_id": subject, "label": labels[subject]}
        for column in frame.columns:
            row[column] = float(frame[column].mean())
            row[f"{column}_window_std"] = float(frame[column].std(ddof=0))
        rows.append(row)
    if not rows:
        raise ValueError("No EEG recordings matched participant labels; inspect BIDS subject IDs and participants.tsv")
    result = pd.DataFrame(rows).sort_values("subject_id").reset_index(drop=True)
    if result["subject_id"].duplicated().any():
        raise AssertionError("Feature aggregation must produce exactly one row per participant")
    if unmatched:
        print(f"Skipped recordings without participant labels: {len(unmatched)} subject(s)")
    return result
