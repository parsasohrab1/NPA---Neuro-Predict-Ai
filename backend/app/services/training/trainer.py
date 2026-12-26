"""
Model Training Service
پیاده‌سازی کامل Training Pipeline برای آموزش مدل
"""
import json
import logging
import pickle
from copy import deepcopy
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.preprocessing import RobustScaler
from torch.utils.data import DataLoader, Dataset

from ...core.config import settings
from ..ai_model_service import MultiModalNeuralNetwork
from ..feature_preprocessing import fit_training_scaler, frame_matrix, save_preprocessing
from .research_split import dual_labels, fold_indices, holdout_indices, require_patient_ids

logger = logging.getLogger(__name__)


class NeuroDataset(Dataset):
    """Dataset class for NeuroPredict training data"""
    
    def __init__(self, features: np.ndarray, labels_alzheimer: np.ndarray, 
                 labels_parkinson: np.ndarray):
        self.features = torch.FloatTensor(features)
        self.labels_alzheimer = torch.FloatTensor(labels_alzheimer)
        self.labels_parkinson = torch.FloatTensor(labels_parkinson)
    
    def __len__(self):
        return len(self.features)
    
    def __getitem__(self, idx):
        return {
            'features': self.features[idx],
            'alzheimer': self.labels_alzheimer[idx],
            'parkinson': self.labels_parkinson[idx]
        }


class ModelTrainer:
    """Training service for NeuroPredict-AI models"""
    
    def __init__(self, 
                 input_dim: int = 50,
                 hidden_dims: Sequence[int] = (256, 128, 64),
                 device: Optional[torch.device] = None,
                 models_dir: Optional[Path] = None):
        self.input_dim = input_dim
        self.hidden_dims = list(hidden_dims)
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.scaler = None
        self.training_history = []
        self.best_model_state = None
        self.best_metrics = {}
        self.last_seed: Optional[int] = None
        self.split_method: Optional[str] = None
        # Raw (unscaled) attributes for the test split, keyed by name (e.g. 'gender',
        # 'age_band'), aligned index-for-index with the test set — used for subgroup
        # fairness analysis in ClinicalValidator. Populated by prepare_data().
        self.test_subgroups: Dict[str, np.ndarray] = {}
        # Class imbalance weights computed from the training split, keyed by
        # target name ('alzheimer', 'parkinson') — see _compute_pos_weight().
        self.pos_weights: Dict[str, float] = {}
        
        # Create models directory
        self.models_dir = Path(models_dir) if models_dir is not None else Path(settings.MODELS_DIR) / "local" / "research"
        self.models_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"ModelTrainer initialized on device: {self.device}")
    
    def _extract_features_labels(self, df: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        Shared column-selection logic for prepare_data() and cross_validate(), so
        the two don't drift into extracting different feature sets from the same
        CSV. Returns raw (unscaled) X and the two binary label arrays.
        """
        if self.input_dim != 50:
            raise ValueError("The clinical feature schema requires input_dim=50")
        X = frame_matrix(df)
        y_alzheimer, y_parkinson = dual_labels(df)
        return X, y_alzheimer, y_parkinson

    def prepare_data(self,
                    data_path: str,
                    test_size: float = 0.2,
                    val_size: float = 0.1,
                    random_seed: int = 42,
                    batch_size: int = 32) -> Tuple[DataLoader, DataLoader, DataLoader]:
        """
        Load and prepare training data
        
        Args:
            data_path: Path to CSV file with training data
            test_size: Fraction of data for testing
            val_size: Fraction of data for validation
            random_seed: Random seed for reproducibility
        
        Returns:
            Tuple of (train_loader, val_loader, test_loader)
        """
        if batch_size < 2:
            raise ValueError("Training batch size must be at least 2")
        logger.info(f"Loading data from {data_path}")

        # Load data
        df = pd.read_csv(data_path, dtype={"patient_id": "string"})
        logger.info(f"Loaded {len(df)} samples")

        patient_ids = require_patient_ids(df.get("patient_id"), len(df))
        X, y_alzheimer, y_parkinson = self._extract_features_labels(df)
        np.random.seed(random_seed)
        torch.manual_seed(random_seed)
        self.last_seed = random_seed
        train_indices, val_indices, test_indices = holdout_indices(
            patient_ids, y_alzheimer, y_parkinson,
            test_size=test_size, val_size=val_size, seed=random_seed,
        )
        self.split_method = "group_by_patient_id"
        # Retain row indices only in memory. CV uses training subjects only.
        self.training_rows = train_indices.copy()
        self.validation_rows = val_indices.copy()
        self.test_rows = test_indices.copy()
        self.split_patient_counts = {
            key: len(set(patient_ids[indices]))
            for key, indices in zip(("train", "val", "test"), (train_indices, val_indices, test_indices))
        }

        # Fit on training data only. Holdout rows never influence preprocessing.
        self.scaler, X = fit_training_scaler(X, train_indices)

        # Capture raw (unscaled) subgroup attributes for the test split, used later
        # for fairness analysis (see ClinicalValidator.compute_subgroup_metrics).
        # Built here — before scaling — so bands reflect real ages, not z-scores.
        self.test_subgroups = {}
        if 'gender' in df.columns:
            self.test_subgroups['gender'] = df['gender'].values[test_indices]
        if 'age' in df.columns:
            self.test_subgroups['age_band'] = pd.cut(
                df['age'].values[test_indices], bins=[0, 65, 200], labels=['under_65', '65_plus']
            ).astype(str)

        # Class imbalance weights from the TRAIN split only (never test/val, to
        # avoid leaking label-distribution information into evaluation).
        self.pos_weights = {
            'alzheimer': self._compute_pos_weight(y_alzheimer[train_indices]),
            'parkinson': self._compute_pos_weight(y_parkinson[train_indices]),
        }
        logger.info(f"Class imbalance pos_weights (train split): {self.pos_weights}")

        # Create datasets
        train_dataset = NeuroDataset(
            X[train_indices], 
            y_alzheimer[train_indices], 
            y_parkinson[train_indices]
        )
        val_dataset = NeuroDataset(
            X[val_indices], 
            y_alzheimer[val_indices], 
            y_parkinson[val_indices]
        )
        test_dataset = NeuroDataset(
            X[test_indices], 
            y_alzheimer[test_indices], 
            y_parkinson[test_indices]
        )
        
        # Create data loaders
        train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0,
                                  drop_last=len(train_dataset) % batch_size == 1)
        val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=0)
        test_loader = DataLoader(test_dataset, batch_size=batch_size, shuffle=False, num_workers=0)
        
        logger.info(
            f"Data split ({self.split_method}, seed={random_seed}): "
            f"Train={len(train_indices)}, Val={len(val_indices)}, Test={len(test_indices)}"
        )
        
        return train_loader, val_loader, test_loader

    @staticmethod
    def _compute_pos_weight(labels: np.ndarray) -> float:
        """
        Ratio of negative to positive samples in a binary label array, for use as
        a per-sample loss weight. Both diseases are minority classes here (most
        patients are Normal), so without this the model can reach low loss by
        under-predicting the positive class entirely.

        Returns 1.0 (no reweighting) if a class is completely absent — a ratio
        against zero positives is undefined and would blow up the loss.
        """
        n_pos = float(np.sum(labels == 1))
        n_neg = float(np.sum(labels == 0))
        if n_pos == 0 or n_neg == 0:
            return 1.0
        return n_neg / n_pos

    def create_model(self) -> MultiModalNeuralNetwork:
        """Create model architecture"""
        self.model = MultiModalNeuralNetwork(
            input_dim=self.input_dim,
            hidden_dims=self.hidden_dims
        ).to(self.device)
        return self.model
    
    def _weighted_bce(self, pred: torch.Tensor, target: torch.Tensor, pos_weight: float) -> torch.Tensor:
        """
        Binary cross-entropy with a higher penalty for missing the minority
        (positive) class. Computed per-batch since torch.nn.BCELoss takes a
        fixed `weight` tensor shaped like the input rather than a scalar
        pos_weight (that convenience is BCEWithLogitsLoss-only, and the model
        already applies Sigmoid internally).
        """
        weights = torch.where(
            target == 1,
            torch.full_like(target, pos_weight),
            torch.ones_like(target),
        )
        return nn.functional.binary_cross_entropy(pred, target, weight=weights)

    def train_epoch(self, train_loader: DataLoader,
                   optimizer: optim.Optimizer) -> Dict[str, float]:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0.0
        total_alzheimer_loss = 0.0
        total_parkinson_loss = 0.0
        n_batches = 0
        alz_pos_weight = self.pos_weights.get('alzheimer', 1.0)
        park_pos_weight = self.pos_weights.get('parkinson', 1.0)

        for batch in train_loader:
            features = batch['features'].to(self.device)
            alzheimer_labels = batch['alzheimer'].to(self.device).unsqueeze(1)
            parkinson_labels = batch['parkinson'].to(self.device).unsqueeze(1)

            optimizer.zero_grad()

            # Forward pass
            alzheimer_pred, parkinson_pred = self.model(features)

            # Calculate loss (class-weighted — see _weighted_bce)
            alzheimer_loss = self._weighted_bce(alzheimer_pred, alzheimer_labels, alz_pos_weight)
            parkinson_loss = self._weighted_bce(parkinson_pred, parkinson_labels, park_pos_weight)
            loss = alzheimer_loss + parkinson_loss
            
            # Backward pass
            loss.backward()
            optimizer.step()
            
            total_loss += loss.item()
            total_alzheimer_loss += alzheimer_loss.item()
            total_parkinson_loss += parkinson_loss.item()
            n_batches += 1
        
        return {
            'loss': total_loss / n_batches,
            'alzheimer_loss': total_alzheimer_loss / n_batches,
            'parkinson_loss': total_parkinson_loss / n_batches
        }
    
    def validate(self, val_loader: DataLoader) -> Dict[str, float]:
        """Validate model"""
        self.model.eval()
        total_loss = 0.0
        total_alzheimer_loss = 0.0
        total_parkinson_loss = 0.0
        n_batches = 0
        alz_pos_weight = self.pos_weights.get('alzheimer', 1.0)
        park_pos_weight = self.pos_weights.get('parkinson', 1.0)

        all_alzheimer_preds = []
        all_parkinson_preds = []
        all_alzheimer_labels = []
        all_parkinson_labels = []

        with torch.no_grad():
            for batch in val_loader:
                features = batch['features'].to(self.device)
                alzheimer_labels = batch['alzheimer'].to(self.device).unsqueeze(1)
                parkinson_labels = batch['parkinson'].to(self.device).unsqueeze(1)

                alzheimer_pred, parkinson_pred = self.model(features)

                alzheimer_loss = self._weighted_bce(alzheimer_pred, alzheimer_labels, alz_pos_weight)
                parkinson_loss = self._weighted_bce(parkinson_pred, parkinson_labels, park_pos_weight)
                loss = alzheimer_loss + parkinson_loss
                
                total_loss += loss.item()
                total_alzheimer_loss += alzheimer_loss.item()
                total_parkinson_loss += parkinson_loss.item()
                n_batches += 1
                
                all_alzheimer_preds.extend(alzheimer_pred.cpu().numpy())
                all_parkinson_preds.extend(parkinson_pred.cpu().numpy())
                all_alzheimer_labels.extend(alzheimer_labels.cpu().numpy())
                all_parkinson_labels.extend(parkinson_labels.cpu().numpy())
        
        # Calculate metrics
        from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
        
        alzheimer_preds_binary = (np.array(all_alzheimer_preds) > 0.5).astype(int)
        parkinson_preds_binary = (np.array(all_parkinson_preds) > 0.5).astype(int)
        
        alzheimer_labels = np.array(all_alzheimer_labels).astype(int)
        parkinson_labels = np.array(all_parkinson_labels).astype(int)
        
        metrics = {
            'loss': total_loss / n_batches,
            'alzheimer_loss': total_alzheimer_loss / n_batches,
            'parkinson_loss': total_parkinson_loss / n_batches,
            'alzheimer_accuracy': accuracy_score(alzheimer_labels, alzheimer_preds_binary),
            'alzheimer_precision': precision_score(alzheimer_labels, alzheimer_preds_binary, zero_division=0),
            'alzheimer_recall': recall_score(alzheimer_labels, alzheimer_preds_binary, zero_division=0),
            'alzheimer_f1': f1_score(alzheimer_labels, alzheimer_preds_binary, zero_division=0),
            'alzheimer_auc': roc_auc_score(alzheimer_labels, all_alzheimer_preds) if len(np.unique(alzheimer_labels)) > 1 else 0.0,
            'parkinson_accuracy': accuracy_score(parkinson_labels, parkinson_preds_binary),
            'parkinson_precision': precision_score(parkinson_labels, parkinson_preds_binary, zero_division=0),
            'parkinson_recall': recall_score(parkinson_labels, parkinson_preds_binary, zero_division=0),
            'parkinson_f1': f1_score(parkinson_labels, parkinson_preds_binary, zero_division=0),
            'parkinson_auc': roc_auc_score(parkinson_labels, all_parkinson_preds) if len(np.unique(parkinson_labels)) > 1 else 0.0,
        }
        
        return metrics
    
    def train(self,
             train_loader: DataLoader,
             val_loader: DataLoader,
             epochs: int = 100,
             learning_rate: float = 0.001,
             weight_decay: float = 1e-5,
             early_stopping_patience: int = 10,
             save_best: bool = True,
             seed: Optional[int] = None) -> Dict:
        """
        Train the model

        Args:
            seed: Random seed for this training run. If omitted, falls back to
                the seed captured by prepare_data() (self.last_seed), so the run
                that produced this exact model is always reproducible from the
                returned/saved metadata.

        Returns:
            Dictionary with training history and best metrics
        """
        self.best_model_state = None
        self.best_metrics = {}
        self.training_history = []
        if self.model is None:
            self.create_model()

        seed = seed if seed is not None else self.last_seed
        if seed is not None:
            torch.manual_seed(seed)
            np.random.seed(seed)
        self.last_seed = seed

        # Setup optimizer (loss is class-weighted BCE — see _weighted_bce)
        optimizer = optim.Adam(self.model.parameters(), lr=learning_rate, weight_decay=weight_decay)
        scheduler = optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode='min', factor=0.5, patience=5)

        best_val_loss = float('inf')
        patience_counter = 0
        training_history = []

        logger.info(f"Starting training for {epochs} epochs (seed={seed})")

        for epoch in range(epochs):
            # Train
            train_metrics = self.train_epoch(train_loader, optimizer)

            # Validate
            val_metrics = self.validate(val_loader)
            
            # Learning rate scheduling
            scheduler.step(val_metrics['loss'])
            
            # Log progress
            logger.info(
                f"Epoch {epoch+1}/{epochs} - "
                f"Train Loss: {train_metrics['loss']:.4f}, "
                f"Val Loss: {val_metrics['loss']:.4f}, "
                f"Alzheimer F1: {val_metrics['alzheimer_f1']:.4f}, "
                f"Parkinson F1: {val_metrics['parkinson_f1']:.4f}"
            )
            
            # Save best model
            if val_metrics['loss'] < best_val_loss:
                best_val_loss = val_metrics['loss']
                self.best_model_state = deepcopy(self.model.state_dict())
                self.best_metrics = val_metrics.copy()
                patience_counter = 0
                
                if save_best:
                    self.save_model(f"best_model_epoch_{epoch+1}.pth")
            else:
                patience_counter += 1
            
            # Early stopping
            if patience_counter >= early_stopping_patience:
                logger.info(f"Early stopping at epoch {epoch+1}")
                break
            
            training_history.append({
                'epoch': epoch + 1,
                'train': train_metrics,
                'val': val_metrics
            })
        
        # Load best model
        if self.best_model_state:
            self.model.load_state_dict(self.best_model_state)
        
        self.training_history = training_history
        
        return {
            'history': training_history,
            'best_metrics': self.best_metrics,
            'total_epochs': len(training_history),
            'seed': seed,
            'pos_weights': self.pos_weights,
            'split_method': self.split_method,
        }

    def cross_validate(self,
                       data_path: str,
                       n_splits: int = 5,
                       epochs: int = 30,
                       learning_rate: float = 0.001,
                       random_seed: int = 42,
                       training_rows: Optional[np.ndarray] = None,
                       batch_size: int = 32) -> Dict:
        """Exploratory grouped CV. Pass locked training indices for a holdout run."""
        if batch_size < 2:
            raise ValueError("Training batch size must be at least 2")
        df = pd.read_csv(data_path, dtype={"patient_id": "string"})
        if training_rows is not None:
            df = df.iloc[training_rows].reset_index(drop=True)
        X, y_alzheimer, y_parkinson = self._extract_features_labels(df)
        patient_ids = require_patient_ids(df.get("patient_id"), len(df))
        split_iter = fold_indices(patient_ids, y_alzheimer, y_parkinson,
                                  n_splits=n_splits, seed=random_seed)
        split_method = "joint_stratified_patient_k_fold"

        fold_metrics: List[Dict] = []
        for fold_idx, (train_idx, val_idx) in enumerate(split_iter, start=1):
            logger.info(f"--- Fold {fold_idx}/{n_splits} ---")

            fold_scaler = RobustScaler()
            X_train = fold_scaler.fit_transform(X[train_idx])
            X_val = fold_scaler.transform(X[val_idx])

            self.pos_weights = {
                'alzheimer': self._compute_pos_weight(y_alzheimer[train_idx]),
                'parkinson': self._compute_pos_weight(y_parkinson[train_idx]),
            }

            train_loader = DataLoader(
                NeuroDataset(X_train, y_alzheimer[train_idx], y_parkinson[train_idx]),
                batch_size=batch_size, shuffle=True,
                drop_last=len(train_idx) % batch_size == 1
            )
            val_loader = DataLoader(
                NeuroDataset(X_val, y_alzheimer[val_idx], y_parkinson[val_idx]),
                batch_size=batch_size, shuffle=False
            )

            # Fresh model per fold — folds must not share learned weights.
            torch.manual_seed(random_seed + fold_idx)
            np.random.seed(random_seed + fold_idx)
            self.create_model()
            result = self.train(
                train_loader, val_loader,
                epochs=epochs, learning_rate=learning_rate,
                early_stopping_patience=max(5, epochs // 4),
                save_best=False, seed=random_seed + fold_idx,
            )
            fold_metrics.append({'fold': fold_idx, **result['best_metrics']})

        metric_keys = [k for k in fold_metrics[0].keys() if k != 'fold']
        summary = {
            key: {
                'mean': float(np.mean([f[key] for f in fold_metrics])),
                'std': float(np.std([f[key] for f in fold_metrics])),
            }
            for key in metric_keys
        }

        logger.info(f"Cross-validation ({split_method}, seed={random_seed}) summary:")
        for key, stats in summary.items():
            logger.info(f"  {key}: {stats['mean']:.4f} +/- {stats['std']:.4f}")

        return {
            'n_splits': n_splits,
            'split_method': split_method,
            'seed': random_seed,
            'folds': fold_metrics,
            'summary': summary,
        }

    def save_model(self, filename: str, metadata: Optional[Dict] = None):
        """Save model and metadata"""
        model_path = self.models_dir / filename
        torch.save(self.model.state_dict(), model_path)
        logger.info(f"Model saved to {model_path}")
        save_preprocessing(model_path, self.scaler)

        # Save scaler
        scaler_path = self.models_dir / filename.replace('.pth', '_scaler.pkl')
        with open(scaler_path, 'wb') as f:
            pickle.dump(self.scaler, f)

        # Reproducibility fields are always recorded, even for intermediate
        # per-epoch checkpoints, so any saved .pth can be traced back to the
        # exact seed and split that produced it.
        full_metadata = {
            'seed': self.last_seed,
            'split_method': self.split_method,
            'pos_weights': self.pos_weights,
            **(metadata or {}),
            'scope': 'research',
            'not_for_clinical_use': True,
        }
        metadata_path = self.models_dir / filename.replace('.pth', '_metadata.json')
        with open(metadata_path, 'w') as f:
            json.dump(full_metadata, f, indent=2)
    
    def load_model(self, model_path: str):
        """Load trained model"""
        if self.model is None:
            self.create_model()
        
        self.model.load_state_dict(torch.load(model_path, map_location=self.device))
        self.model.eval()
        logger.info(f"Model loaded from {model_path}")
    
    def plot_training_history(self, save_path: Optional[str] = None):
        """Plot training history"""
        if not self.training_history:
            logger.warning("No training history to plot")
            return
        
        epochs = [h['epoch'] for h in self.training_history]
        train_loss = [h['train']['loss'] for h in self.training_history]
        val_loss = [h['val']['loss'] for h in self.training_history]
        
        plt.figure(figsize=(12, 4))
        
        plt.subplot(1, 2, 1)
        plt.plot(epochs, train_loss, label='Train Loss')
        plt.plot(epochs, val_loss, label='Val Loss')
        plt.xlabel('Epoch')
        plt.ylabel('Loss')
        plt.title('Training and Validation Loss')
        plt.legend()
        plt.grid(True)
        
        plt.subplot(1, 2, 2)
        alzheimer_f1 = [h['val']['alzheimer_f1'] for h in self.training_history]
        parkinson_f1 = [h['val']['parkinson_f1'] for h in self.training_history]
        plt.plot(epochs, alzheimer_f1, label='Alzheimer F1')
        plt.plot(epochs, parkinson_f1, label='Parkinson F1')
        plt.xlabel('Epoch')
        plt.ylabel('F1 Score')
        plt.title('Validation F1 Scores')
        plt.legend()
        plt.grid(True)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Training plot saved to {save_path}")
        else:
            plt.show()

