"""EEG research pipeline for the public NEMAR/OpenNeuro ds004504 dataset."""

from app.services.eeg.dataset import LABELS, load_participants

__all__ = ["LABELS", "load_participants"]
