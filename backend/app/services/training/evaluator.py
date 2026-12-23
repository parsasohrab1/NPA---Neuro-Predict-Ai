"""
Model Evaluator for Clinical Validation
Calculates clinical metrics including sensitivity, specificity, AUC, etc.
"""
import numpy as np
from typing import Dict, List
import logging
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix,
    average_precision_score, brier_score_loss
)

logger = logging.getLogger(__name__)


class ModelEvaluator:
    """Evaluator for clinical validation metrics"""
    
    def calculate_clinical_metrics(self, alzheimer_preds: List[float],
                                   alzheimer_labels: List[float],
                                   parkinson_preds: List[float],
                                   parkinson_labels: List[float],
                                   threshold: float = 0.5) -> Dict:
        """
        Calculate comprehensive clinical validation metrics
        
        Args:
            alzheimer_preds: Alzheimer's predictions (probabilities)
            alzheimer_labels: Alzheimer's true labels
            parkinson_preds: Parkinson's predictions (probabilities)
            parkinson_labels: Parkinson's true labels
            threshold: Classification threshold
        
        Returns:
            Dictionary with clinical metrics
        """
        if not np.isfinite(threshold) or not 0 <= threshold <= 1:
            raise ValueError('threshold must be in [0, 1]')
        alzheimer_preds = np.array(alzheimer_preds)
        alzheimer_labels = np.array(alzheimer_labels)
        parkinson_preds = np.array(parkinson_preds)
        parkinson_labels = np.array(parkinson_labels)
        
        metrics = {}
        
        # Alzheimer's metrics
        alzheimer_binary_preds = (alzheimer_preds >= threshold).astype(int)
        metrics['alzheimer'] = self._calculate_disease_metrics(
            alzheimer_preds, alzheimer_binary_preds, alzheimer_labels, 'Alzheimer'
        )
        
        # Parkinson's metrics
        parkinson_binary_preds = (parkinson_preds >= threshold).astype(int)
        metrics['parkinson'] = self._calculate_disease_metrics(
            parkinson_preds, parkinson_binary_preds, parkinson_labels, 'Parkinson'
        )
        
        return metrics
    
    def _calculate_disease_metrics(self, pred_probs: np.ndarray,
                                   pred_binary: np.ndarray,
                                   true_labels: np.ndarray,
                                   disease_name: str) -> Dict:
        """
        Calculate metrics for a single disease
        
        Args:
            pred_probs: Prediction probabilities
            pred_binary: Binary predictions
            true_labels: True labels
            disease_name: Name of the disease
        
        Returns:
            Dictionary with metrics
        """
        if (pred_probs.ndim != 1 or true_labels.ndim != 1 or
                pred_probs.size == 0 or pred_probs.shape != true_labels.shape or
                not np.isfinite(pred_probs).all() or
                not ((pred_probs >= 0) & (pred_probs <= 1)).all() or
                not np.isin(true_labels, [0, 1]).all()):
            raise ValueError(f'Invalid evaluation inputs for {disease_name}')
        # Basic metrics
        accuracy = accuracy_score(true_labels, pred_binary)
        precision = precision_score(true_labels, pred_binary, zero_division=0)
        recall = recall_score(true_labels, pred_binary, zero_division=0)
        f1 = f1_score(true_labels, pred_binary, zero_division=0)
        
        # Clinical metrics (Sensitivity = Recall, Specificity = TN / (TN + FP))
        tn, fp, fn, tp = confusion_matrix(true_labels, pred_binary, labels=[0, 1]).ravel()
        sensitivity = recall  # True Positive Rate
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0  # True Negative Rate
        npv = tn / (tn + fn) if (tn + fn) > 0 else 0.0  # Negative Predictive Value
        
        # Undefined discrimination is not equivalent to zero performance.
        both_classes = np.unique(true_labels).size == 2
        auc_roc = float(roc_auc_score(true_labels, pred_probs)) if both_classes else None
        auprc = float(average_precision_score(true_labels, pred_probs)) if both_classes else None
        # Fixed-width ECE; include probability 1 in the last bin.
        bins = np.minimum((pred_probs * 10).astype(int), 9)
        ece = sum(float(mask.mean()) * abs(float(pred_probs[mask].mean()) -
                  float(true_labels[mask].mean()))
                  for i in range(10) if (mask := bins == i).any())
        # Threshold selection belongs to a separate validation cohort.
        optimal_threshold = None

        metrics = {
            'accuracy': float(accuracy),
            'sensitivity': float(sensitivity),  # Recall / True Positive Rate
            'specificity': float(specificity),  # True Negative Rate
            'precision': float(precision),  # Positive Predictive Value
            'negative_predictive_value': float(npv),
            'f1_score': float(f1),
            'auc_roc': auc_roc,
            'auprc': auprc,
            'brier_score': float(brier_score_loss(true_labels, pred_probs)),
            'ece': float(ece),
            'sample_size': int(true_labels.size),
            'optimal_threshold': optimal_threshold,
            'confusion_matrix': {
                'true_negatives': int(tn),
                'false_positives': int(fp),
                'false_negatives': int(fn),
                'true_positives': int(tp)
            },
            'prevalence': float(true_labels.mean()),
            'positive_rate': float(pred_binary.mean())
        }
        
        logger.info(f"{disease_name} Metrics:")
        logger.info(f"  Accuracy: {accuracy:.4f}")
        logger.info(f"  Sensitivity: {sensitivity:.4f}")
        logger.info(f"  Specificity: {specificity:.4f}")
        logger.info(f"  Precision: {precision:.4f}")
        logger.info(f"  F1-Score: {f1:.4f}")
        logger.info("  AUC-ROC: %s", auc_roc)
        
        return metrics
    
    def evaluate_model(self, model, test_loader, device, threshold: float = 0.5) -> Dict:
        """
        Evaluate model on test set
        
        Args:
            model: Trained model
            test_loader: Test data loader
            device: Device to run on
            threshold: Classification threshold
        
        Returns:
            Dictionary with evaluation metrics
        """
        model.eval()
        all_alzheimer_preds = []
        all_parkinson_preds = []
        all_alzheimer_labels = []
        all_parkinson_labels = []
        
        import torch
        
        with torch.no_grad():
            for batch in test_loader:
                features = batch['features'].to(device)
                alzheimer_labels = batch['alzheimer_label'].to(device)
                parkinson_labels = batch['parkinson_label'].to(device)
                
                alzheimer_pred, parkinson_pred = model(features)
                
                all_alzheimer_preds.extend(alzheimer_pred.reshape(-1).cpu().numpy())
                all_parkinson_preds.extend(parkinson_pred.reshape(-1).cpu().numpy())
                all_alzheimer_labels.extend(alzheimer_labels.reshape(-1).cpu().numpy())
                all_parkinson_labels.extend(parkinson_labels.reshape(-1).cpu().numpy())
        
        # Calculate metrics
        metrics = self.calculate_clinical_metrics(
            all_alzheimer_preds, all_alzheimer_labels,
            all_parkinson_preds, all_parkinson_labels,
            threshold=threshold
        )
        
        return metrics
    
    def generate_clinical_report(self, metrics: Dict) -> str:
        """
        Generate a clinical validation report
        
        Args:
            metrics: Dictionary with evaluation metrics
        
        Returns:
            Formatted report string
        """
        def fmt(value):
            return 'N/A' if value is None else f'{value:.4f}'

        report = []
        report.append("=" * 80)
        report.append("CLINICAL VALIDATION REPORT")
        report.append("=" * 80)
        report.append("")
        
        for disease_name in ['alzheimer', 'parkinson']:
            if disease_name in metrics:
                disease_metrics = metrics[disease_name]
                report.append(f"{disease_name.upper()} DISEASE PREDICTION")
                report.append("-" * 80)
                report.append(f"Accuracy:              {disease_metrics['accuracy']:.4f}")
                report.append(f"Sensitivity (Recall):  {disease_metrics['sensitivity']:.4f}")
                report.append(f"Specificity:           {disease_metrics['specificity']:.4f}")
                report.append(f"Precision (PPV):       {disease_metrics['precision']:.4f}")
                report.append(f"Negative Predictive Value: {disease_metrics['negative_predictive_value']:.4f}")
                report.append(f"F1-Score:              {disease_metrics['f1_score']:.4f}")
                report.append(f"AUC-ROC:               {fmt(disease_metrics['auc_roc'])}")
                report.append(f"Optimal Threshold:     {fmt(disease_metrics['optimal_threshold'])}")
                report.append("")
                for key in ('auprc', 'brier_score', 'ece'):
                    report.append(f"{key}: {fmt(disease_metrics.get(key))}")
                report.append("Confusion Matrix:")
                cm = disease_metrics['confusion_matrix']
                report.append(f"  True Negatives:  {cm['true_negatives']}")
                report.append(f"  False Positives: {cm['false_positives']}")
                report.append(f"  False Negatives: {cm['false_negatives']}")
                report.append(f"  True Positives:  {cm['true_positives']}")
                report.append("")
                report.append(f"Prevalence:        {disease_metrics['prevalence']:.4f}")
                report.append(f"Positive Rate:     {disease_metrics['positive_rate']:.4f}")
                report.append("")
        
        report.append("=" * 80)
        return "\n".join(report)

