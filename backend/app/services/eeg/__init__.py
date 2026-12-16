"""Research-only EEG pipeline for the NEMAR on004504 dataset."""

from .dataset import build_feature_table, load_participant_labels
from .model import train_evaluate

__all__ = ["build_feature_table", "load_participant_labels", "train_evaluate"]
