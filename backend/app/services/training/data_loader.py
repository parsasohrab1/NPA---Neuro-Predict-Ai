"""
Data Loader for Training Pipeline
Loads and preprocesses data from CSV files and database
"""
import logging
from pathlib import Path
from typing import Dict, Optional, Tuple

import numpy as np
import pandas as pd
import torch
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader as TorchDataLoader
from torch.utils.data import Dataset

from .research_split import dual_labels, holdout_indices, require_patient_ids

logger = logging.getLogger(__name__)


class MedicalDataset(Dataset):
    """PyTorch Dataset for medical data"""
    
    def __init__(self, features: np.ndarray, alzheimer_labels: np.ndarray, 
                 parkinson_labels: np.ndarray):
        self.features = torch.FloatTensor(features)
        self.alzheimer_labels = torch.FloatTensor(alzheimer_labels)
        self.parkinson_labels = torch.FloatTensor(parkinson_labels)
    
    def __len__(self):
        return len(self.features)
    
    def __getitem__(self, idx):
        return {
            'features': self.features[idx],
            'alzheimer_label': self.alzheimer_labels[idx],
            'parkinson_label': self.parkinson_labels[idx]
        }


class DataLoader:
    """Data loader for training pipeline"""
    
    def __init__(self, data_dir: Optional[str] = None):
        """
        Initialize data loader
        
        Args:
            data_dir: Directory containing CSV files. If None, uses default data directory
        """
        if data_dir is None:
            project_root = Path(__file__).resolve().parents[4]
            from os import getenv
            root = Path(getenv("NPA_DATA_DIR") or project_root / "data")
            data_dir = root / 'synthetic' / 'samples' / 'csv'

        self.data_dir = Path(data_dir)
        self.scaler = StandardScaler()
        self.feature_names = []
        self.last_patient_ids: Optional[np.ndarray] = None
        
    def load_from_csv(self, csv_path: Optional[str] = None) -> pd.DataFrame:
        """
        Load data from CSV file
        
        Args:
            csv_path: Path to CSV file. If None, uses sample_dataset_complete.csv
        
        Returns:
            DataFrame with loaded data
        """
        if csv_path is None:
            csv_path = self.data_dir / "sample_dataset_complete.csv"
        else:
            csv_path = Path(csv_path)
        
        if not csv_path.exists():
            raise FileNotFoundError(f"Data file not found: {csv_path}")
        
        logger.info(f"Loading data from {csv_path}")
        df = pd.read_csv(csv_path, dtype={"patient_id": "string"})
        logger.info(f"Loaded {len(df)} samples")
        
        return df
    
    def preprocess_data(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Preprocess data and extract features and labels
        
        Args:
            df: DataFrame with raw data
        
        Returns:
            Tuple of (features, alzheimer_labels, parkinson_labels)
        """
        logger.info("Preprocessing data...")

        # No fallback: participant IDs and labels are mandatory.
        self.last_patient_ids = require_patient_ids(df.get("patient_id"), len(df))

        # Extract features (same as in ai_model_service.py)
        features_list = []
        
        # Demographics
        features_list.append((df['age'] / 100.0).values)
        # Gender encoding: handle multiple formats
        gender_map = {
            'Male': 1.0, 'male': 1.0, 'M': 1.0, 'm': 1.0,
            'Female': 0.0, 'female': 0.0, 'F': 0.0, 'f': 0.0
        }
        gender_encoded = df['gender'].map(gender_map).fillna(0.0)
        features_list.append(gender_encoded.values)
        features_list.append((df['education_years'] / 25.0).values)
        
        # Cognitive Scores
        features_list.append((df['mmse_score'] / 30.0).values)
        features_list.append((df['moca_score'] / 30.0).values)
        features_list.append((df.get('memory_score', pd.Series([50] * len(df))) / 100.0).values)
        features_list.append((df.get('attention_score', pd.Series([50] * len(df))) / 100.0).values)
        features_list.append((df.get('executive_function_score', pd.Series([50] * len(df))) / 100.0).values)
        
        # Biomarkers
        features_list.append((df['amyloid_beta'] / 1000.0).values)
        features_list.append((df['tau_protein'] / 800.0).values)
        features_list.append((df['dopamine_level'] / 150.0).values)
        
        # Genetic
        features_list.append((df['apoe_e4_status'].astype(float)).values)
        
        # MRI Features
        features_list.append((df['hippocampal_volume'] / 5000.0).values)
        features_list.append((df['cortical_thickness'] / 3.0).values)
        features_list.append((df['ventricular_volume'] / 70000.0).values)
        features_list.append((df.get('white_matter_hyperintensities', pd.Series([2] * len(df))) / 10.0).values)
        features_list.append((df.get('brain_volume_total', pd.Series([1100000] * len(df))) / 1500000.0).values)
        
        # Imaging features (placeholder - 32 features)
        # Add each imaging feature as a separate column
        for _i in range(32):
            features_list.append(np.zeros(len(df)))
        
        # Stack all features
        features = np.column_stack(features_list)
        
        # Store feature names
        self.feature_names = [
            'age', 'gender_encoded', 'education_years',
            'mmse_score', 'moca_score', 'memory_score', 'attention_score', 'executive_function_score',
            'amyloid_beta', 'tau_protein', 'dopamine_level',
            'apoe_e4_status',
            'hippocampal_volume', 'cortical_thickness', 'ventricular_volume',
            'white_matter_hyperintensities', 'brain_volume_total',
            *[f'imaging_feature_{i}' for i in range(32)]
        ]
        
        alzheimer_labels, parkinson_labels = dual_labels(df)

        logger.info(f"Features shape: {features.shape}")
        logger.info(f"Alzheimer labels - Positive: {alzheimer_labels.sum()}, Negative: {len(alzheimer_labels) - alzheimer_labels.sum()}")
        logger.info(f"Parkinson labels - Positive: {parkinson_labels.sum()}, Negative: {len(parkinson_labels) - parkinson_labels.sum()}")
        
        return features, alzheimer_labels, parkinson_labels
    
    def split_data(self, features: np.ndarray, alzheimer_labels: np.ndarray,
                   parkinson_labels: np.ndarray,
                   train_ratio: float = 0.7, val_ratio: float = 0.15,
                   test_ratio: float = 0.15, random_state: int = 42,
                   patient_ids: Optional[np.ndarray] = None) -> Dict:
        """
        Split data into train, validation, and test sets

        Args:
            features: Feature matrix
            alzheimer_labels: Alzheimer's labels
            parkinson_labels: Parkinson's labels
            train_ratio: Ratio for training set
            val_ratio: Ratio for validation set
            test_ratio: Ratio for test set
            random_state: Random seed
            patient_ids: Per-row patient identifier. If omitted, falls back to
                self.last_patient_ids (set by preprocess_data). Required. All
                rows for a patient are kept in the same split.

        Returns:
            Dictionary with train, val, test splits
        """
        if abs(train_ratio + val_ratio + test_ratio - 1.0) >= 1e-6:
            raise ValueError("Ratios must sum to 1.0")
        ids = require_patient_ids(
            self.last_patient_ids if patient_ids is None else patient_ids, len(features)
        )
        train_idx, val_idx, test_idx = holdout_indices(
            ids, alzheimer_labels, parkinson_labels, test_size=test_ratio,
            val_size=val_ratio, seed=random_state,
        )
        X_train, X_val, X_test = features[train_idx], features[val_idx], features[test_idx]
        y_alz_train, y_alz_val, y_alz_test = alzheimer_labels[train_idx], alzheimer_labels[val_idx], alzheimer_labels[test_idx]
        y_park_train, y_park_val, y_park_test = parkinson_labels[train_idx], parkinson_labels[val_idx], parkinson_labels[test_idx]

        # Normalize features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_val_scaled = self.scaler.transform(X_val)
        X_test_scaled = self.scaler.transform(X_test)
        
        logger.info(f"Train set: {len(X_train)} samples")
        logger.info(f"Validation set: {len(X_val)} samples")
        logger.info(f"Test set: {len(X_test)} samples")
        
        return {
            'train': {
                'features': X_train_scaled,
                'alzheimer_labels': y_alz_train,
                'parkinson_labels': y_park_train
            },
            'val': {
                'features': X_val_scaled,
                'alzheimer_labels': y_alz_val,
                'parkinson_labels': y_park_val
            },
            'test': {
                'features': X_test_scaled,
                'alzheimer_labels': y_alz_test,
                'parkinson_labels': y_park_test
            },
            'scaler': self.scaler,
            'split_method': 'group_by_patient_id',
            'random_state': random_state
        }
    
    def create_dataloaders(self, data_splits: Dict, batch_size: int = 32,
                          shuffle: bool = True) -> Dict:
        """
        Create PyTorch DataLoaders from data splits
        
        Args:
            data_splits: Dictionary with train, val, test splits
            batch_size: Batch size for training
            shuffle: Whether to shuffle training data
        
        Returns:
            Dictionary with PyTorch DataLoaders
        """
        train_dataset = MedicalDataset(
            data_splits['train']['features'],
            data_splits['train']['alzheimer_labels'],
            data_splits['train']['parkinson_labels']
        )
        
        val_dataset = MedicalDataset(
            data_splits['val']['features'],
            data_splits['val']['alzheimer_labels'],
            data_splits['val']['parkinson_labels']
        )
        
        test_dataset = MedicalDataset(
            data_splits['test']['features'],
            data_splits['test']['alzheimer_labels'],
            data_splits['test']['parkinson_labels']
        )
        
        train_loader = TorchDataLoader(train_dataset, batch_size=batch_size, shuffle=shuffle)
        val_loader = TorchDataLoader(val_dataset, batch_size=batch_size, shuffle=False)
        test_loader = TorchDataLoader(test_dataset, batch_size=batch_size, shuffle=False)
        
        return {
            'train': train_loader,
            'val': val_loader,
            'test': test_loader
        }

