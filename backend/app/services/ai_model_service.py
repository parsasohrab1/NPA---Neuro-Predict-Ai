"""
AI Model Service for Disease Prediction
"""
try:
    import torch
    import torch.nn as nn
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    torch = None
    nn = None

import asyncio
import numpy as np
from typing import Dict, Tuple, Optional
import logging
from pathlib import Path

from ..core.config import settings
from ..models.prediction import RiskLevel
from .feature_preprocessing import FEATURE_NAMES, patient_vector, load_preprocessing, transform_vector

logger = logging.getLogger(__name__)


class ModelUnavailableError(RuntimeError):
    """No usable trained model is available for inference."""


class MultiModalNeuralNetwork(nn.Module if TORCH_AVAILABLE else object):
    """
    Multi-modal deep learning model for Alzheimer's and Parkinson's prediction
    Combines imaging features, clinical data, biomarkers, and genetic information
    """
    def __init__(self, input_dim: int = 50, hidden_dims: list = [256, 128, 64]):
        if not TORCH_AVAILABLE:
            raise ModelUnavailableError("PyTorch is not installed")
        super(MultiModalNeuralNetwork, self).__init__()
        
        # Feature extraction layers
        layers = []
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            layers.append(nn.Linear(prev_dim, hidden_dim))
            layers.append(nn.ReLU())
            layers.append(nn.BatchNorm1d(hidden_dim))
            layers.append(nn.Dropout(0.3))
            prev_dim = hidden_dim
        
        self.feature_extractor = nn.Sequential(*layers)
        
        # Separate heads for Alzheimer's and Parkinson's
        self.alzheimer_head = nn.Sequential(
            nn.Linear(hidden_dims[-1], 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        self.parkinson_head = nn.Sequential(
            nn.Linear(hidden_dims[-1], 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        features = self.feature_extractor(x)
        alzheimer_prob = self.alzheimer_head(features)
        parkinson_prob = self.parkinson_head(features)
        return alzheimer_prob, parkinson_prob


class AIModelService:
    """Service for AI-powered disease prediction"""

    def __init__(self):
        self.use_mock = not TORCH_AVAILABLE
        if not self.use_mock:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = None
        self.feature_names = list(FEATURE_NAMES)
        self.preprocessing = None
        self.weights_loaded = False  # set True only if a real .pth checkpoint was loaded
        self._prediction_semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_PREDICTIONS)
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize or load pre-trained model"""
        if self.use_mock:
            logger.warning("PyTorch unavailable; predictions require explicit development mock opt-in.")
            return
        
        try:
            # Initialize model architecture
            self.model = MultiModalNeuralNetwork(input_dim=50)
            
            # Try to load pre-trained weights if available
            model_path = Path(settings.ENSEMBLE_MODEL_PATH)
            if model_path.exists():
                self.preprocessing = load_preprocessing(model_path)
                self.model.load_state_dict(torch.load(model_path, map_location=self.device, weights_only=True))
                self.weights_loaded = True
                logger.info(f"Loaded pre-trained model from {model_path}")
            else:
                logger.warning(
                    f"No pre-trained model found at {model_path}. "
                    "Predictions are unavailable until a checkpoint is loaded "
                    "or development mocks are explicitly enabled."
                )
            
            self.model.to(self.device)
            self.model.eval()
            
        except Exception as e:
            logger.error(f"Error initializing model: {e}")
            self.weights_loaded = False
            self.model = None
            self.use_mock = True
            logger.warning("Model unavailable; inference requires a trained checkpoint.")
    
    def extract_features(self, patient_data: Dict) -> np.ndarray:
        """
        Extract and normalize features from patient data
        
        Args:
            patient_data: Dictionary containing patient information
        
        Returns:
            numpy array of extracted features
        """
        return patient_vector(patient_data)

    def _determine_risk_level(self, risk_score: float) -> RiskLevel:
        """Determine risk level based on probability score"""
        if risk_score < 0.33:
            return RiskLevel.LOW
        elif risk_score < 0.66:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.HIGH
    
    def _calculate_confidence(self, probability: float):
        """No calibrated uncertainty estimate is available for this model."""
        return None

    def _calculate_feature_importance(self, features, alzheimer_prob, parkinson_prob):
        """No validated attribution method is configured."""
        return {}

    def _compute_attention_scores(self, feature_importance: Dict[str, float]) -> Dict[str, float]:
        """The current network has no attention mechanism. Do not invent weights."""
        return {}

    def _generate_recommendations(self, alzheimer_risk: float, 
                                 parkinson_risk: float,
                                 patient_data: Dict) -> str:
        """Avoid patient-specific recommendations from unvalidated scores."""
        return ("Research output only. These scores are not clinically validated "
                "and must not be used for diagnosis or treatment decisions.")

    def _run_inference_sync(self, patient_data: Dict) -> Dict:
        """
        Synchronous model inference (CPU/GPU-bound).
        Run via asyncio.to_thread() so the event loop is not blocked.
        """
        if self.preprocessing is None:
            raise ModelUnavailableError("Checkpoint preprocessing is required.")
        features = transform_vector(self.extract_features(patient_data), self.preprocessing)
        features_tensor = torch.from_numpy(features).unsqueeze(0).to(self.device)
        with torch.no_grad():
            alzheimer_prob, parkinson_prob = self.model(features_tensor)
            alzheimer_prob = float(alzheimer_prob.cpu().numpy()[0][0])
            parkinson_prob = float(parkinson_prob.cpu().numpy()[0][0])
        alzheimer_risk_level = self._determine_risk_level(alzheimer_prob)
        parkinson_risk_level = self._determine_risk_level(parkinson_prob)
        alzheimer_confidence = self._calculate_confidence(alzheimer_prob)
        parkinson_confidence = self._calculate_confidence(parkinson_prob)
        feature_importance = self._calculate_feature_importance(
            features, alzheimer_prob, parkinson_prob
        )
        attention_scores = self._compute_attention_scores(feature_importance)
        recommendations = self._generate_recommendations(
            alzheimer_prob, parkinson_prob, patient_data
        )
        return {
            "alzheimer": {
                "risk_score": alzheimer_prob,
                "risk_level": alzheimer_risk_level,
                "confidence": alzheimer_confidence,
            },
            "parkinson": {
                "risk_score": parkinson_prob,
                "risk_level": parkinson_risk_level,
                "confidence": parkinson_confidence,
            },
            "feature_importance": feature_importance,
            "attention_scores": attention_scores,
            "recommendations": recommendations,
            "model_version": "1.1.0",
            "model_name": "MultiModalNeuralNetwork",
            "weights_loaded": self.weights_loaded,
        }

    def availability(self) -> str:
        """Report runtime state without implying clinical validation."""
        if self.weights_loaded and self.model is not None and self.preprocessing is not None and not self.use_mock:
            return "checkpoint_loaded"
        if not self.weights_loaded and settings.ALLOW_MOCK_PREDICTIONS and settings.ENVIRONMENT in {"development", "test"}:
            return "mock"
        return "unavailable"

    async def predict(self, patient_data: Dict) -> Dict:
        """
        Make disease risk prediction
        
        Args:
            patient_data: Dictionary containing patient information
        
        Returns:
            Dictionary with prediction results
        """
        try:
            state = self.availability()
            if state == "unavailable":
                raise ModelUnavailableError("A trained model checkpoint is required.")
            if state == "mock":
                # Explicitly opted-in development fixtures only.
                age = patient_data.get('age', 65)
                mmse = patient_data.get('mmse_score', 25) / 30.0
                tau = patient_data.get('tau_protein', 200) / 800.0
                
                # Simple heuristic-based mock predictions
                alzheimer_prob = max(0.1, min(0.9, (100 - age) / 100.0 + (1 - mmse) * 0.3 + tau * 0.2))
                parkinson_prob = max(0.1, min(0.9, (100 - age) / 120.0))
                
                alzheimer_risk_level = self._determine_risk_level(alzheimer_prob)
                parkinson_risk_level = self._determine_risk_level(parkinson_prob)
                
                alzheimer_confidence = self._calculate_confidence(alzheimer_prob)
                parkinson_confidence = self._calculate_confidence(parkinson_prob)
                
                feature_importance = {}
                attention_scores = self._compute_attention_scores(feature_importance)
                recommendations = self._generate_recommendations(
                    alzheimer_prob, parkinson_prob, patient_data
                )
                return {
                    'alzheimer': {
                        'risk_score': alzheimer_prob,
                        'risk_level': alzheimer_risk_level,
                        'confidence': alzheimer_confidence
                    },
                    'parkinson': {
                        'risk_score': parkinson_prob,
                        'risk_level': parkinson_risk_level,
                        'confidence': parkinson_confidence
                    },
                    'feature_importance': feature_importance,
                    'attention_scores': attention_scores,
                    'recommendations': recommendations,
                    'model_version': '1.1.0-mock',
                    'model_name': 'MockPredictionModel',
                    'weights_loaded': False,
                }

            if self.model is None or self.use_mock:
                raise ModelUnavailableError("The trained model is unavailable.")

            # Limit concurrent inferences to avoid overload (config: MAX_CONCURRENT_PREDICTIONS)
            async with self._prediction_semaphore:
                return await asyncio.to_thread(self._run_inference_sync, patient_data)

        except ModelUnavailableError:
            raise
        except Exception:
            logger.exception("Prediction failed")
            raise


# Singleton instance
ai_model_service = AIModelService()

