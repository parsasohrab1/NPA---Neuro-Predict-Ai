"""Subject-level spectral feature extraction from EEGLAB recordings."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.signal import welch

BANDS = {
    "delta": (1.0, 4.0),
    "theta": (4.0, 8.0),
    "alpha": (8.0, 13.0),
    "beta": (13.0, 30.0),
    "gamma": (30.0, 45.0),
}


def extract_spectral_features(recording_path: Path) -> tuple[np.ndarray, list[str]]:
    """Extract mean/std log band power across EEG channels for one participant.

    MNE is imported lazily so metadata utilities and unit tests do not require
    the optional EEG dependency.
    """
    try:
        import mne
    except ImportError as exc:
        raise RuntimeError(
            "EEG dependencies are missing. Install backend/requirements-eeg.txt."
        ) from exc

    raw = mne.io.read_raw_eeglab(str(recording_path), preload=True, verbose="ERROR")
    picks = mne.pick_types(raw.info, eeg=True, exclude="bads")
    if len(picks) < 8:
        raise ValueError(f"{recording_path} has only {len(picks)} usable EEG channels; at least 8 are required")

    data = raw.get_data(picks=picks)
    sfreq = float(raw.info["sfreq"])
    if data.ndim != 2 or data.shape[1] < int(sfreq * 5):
        raise ValueError(f"{recording_path} is too short or has invalid signal dimensions")

    # Supplied derivatives are already filtered/denoised. Apply the documented
    # 0.5–45 Hz band-pass only to raw recordings.
    if "derivatives" not in recording_path.parts:
        raw.filter(0.5, min(45.0, sfreq / 2.0 - 0.5), picks=picks, verbose="ERROR")
        data = raw.get_data(picks=picks)

    freqs, psd = welch(data, fs=sfreq, nperseg=min(data.shape[1], int(sfreq * 4)), axis=-1)
    feature_values: list[float] = []
    feature_names: list[str] = []

    for band_name, (low, high) in BANDS.items():
        mask = (freqs >= low) & (freqs < min(high, sfreq / 2.0))
        if not np.any(mask):
            raise ValueError(f"Sampling rate {sfreq:g} Hz cannot represent {band_name} band")
        channel_power = np.trapz(psd[:, mask], freqs[mask], axis=1)
        log_power = np.log(np.maximum(channel_power, np.finfo(float).tiny))
        feature_values.extend([float(np.mean(log_power)), float(np.std(log_power))])
        feature_names.extend([f"{band_name}_log_power_mean", f"{band_name}_log_power_std"])

    vector = np.asarray(feature_values, dtype=np.float64)
    if not np.isfinite(vector).all():
        raise ValueError(f"Non-finite spectral features extracted from {recording_path}")
    return vector, feature_names
