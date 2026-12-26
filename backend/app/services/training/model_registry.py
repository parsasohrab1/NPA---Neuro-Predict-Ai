"""
Model Registry for Versioning and Management
"""
import json
import logging
import math
import os
import tempfile
from datetime import datetime
from numbers import Real
from pathlib import Path
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class ModelRegistry:
    """Registry for managing model versions"""

    # Research screening thresholds; passing them is not clinical approval.
    DEFAULT_QUALITY_THRESHOLDS: Dict[str, float] = {
        'alzheimer_auc_roc': 0.75,
        'parkinson_auc_roc': 0.75,
    }

    def __init__(self, registry_path: Optional[Path] = None):
        """
        Initialize model registry
        
        Args:
            registry_path: Path to registry file. If None, uses default models/registry.json
        """
        if registry_path is None:
            registry_path = Path("models") / "registry.json"
        
        self.registry_path = Path(registry_path)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry = self._load_registry()
    
    def _load_registry(self) -> Dict:
        """Load registry from file"""
        if self.registry_path.exists():
            try:
                with open(self.registry_path, 'r') as f:
                    return json.load(f)
            except (OSError, ValueError) as exc:
                raise ValueError("Cannot load registry; refusing to overwrite it") from exc
        else:
            return {'models': [], 'current_model': None}
    
    def _save_registry(self):
        """Save registry to file"""
        # Atomic replacement; propagate failure rather than claiming success.
        tmp = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", dir=self.registry_path.parent, delete=False, encoding="utf-8"
            ) as handle:
                tmp = Path(handle.name)
                json.dump(self.registry, handle, indent=2, allow_nan=False)
            os.replace(tmp, self.registry_path)
        finally:
            if tmp is not None:
                tmp.unlink(missing_ok=True)

    def register_model(self, model_path: Path, metrics: Dict,
                      version: Optional[str] = None,
                      description: Optional[str] = None) -> str:
        """
        Register a new model version
        
        Args:
            model_path: Path to model file
            metrics: Training/evaluation metrics
            version: Model version (if None, auto-generated)
            description: Model description
        
        Returns:
            Model version string
        """
        if version is None:
            version = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if any(m.get('version') == version for m in self.registry['models']):
            raise ValueError('Model version already exists')
        model_entry = {
            'version': version,
            'model_path': str(model_path),
            'created_at': datetime.now().isoformat(),
            'metrics': metrics,
            'description': description or f"Model trained on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            'is_active': False,
            'scope': 'research',
            'not_for_clinical_use': True,
        }
        
        self.registry['models'].append(model_entry)
        self._save_registry()
        
        logger.info(f"Registered model version {version}")
        return version

    def passes_quality_gate(self, gate_metrics: Dict, thresholds: Optional[Dict] = None) -> Dict:
        """
        Check flattened clinical metrics (e.g. {'alzheimer_auc_roc': 0.81, ...})
        against minimum thresholds. Returns per-check pass/fail so a human
        reviewing a rejected run can see exactly which metric fell short,
        instead of a single opaque True/False.
        """
        thresholds = thresholds or self.DEFAULT_QUALITY_THRESHOLDS
        checks = {}
        for key, min_value in thresholds.items():
            actual = gate_metrics.get(key)
            checks[key] = {
                'required': min_value,
                'actual': actual,
                'passed': (
                    isinstance(actual, Real) and not isinstance(actual, bool)
                    and math.isfinite(actual) and actual >= min_value
                    and (not key.endswith("auc_roc") or actual <= 1.0)
                ),
            }
        return {'passed': all(c['passed'] for c in checks.values()), 'checks': checks}

    def register_and_maybe_activate(self, model_path: Path, metrics: Dict,
                                    gate_metrics: Dict,
                                    version: Optional[str] = None,
                                    description: Optional[str] = None,
                                    thresholds: Optional[Dict] = None,
                                    force: bool = False) -> Dict:
        """Compatibility API: register qualifying research candidates, never activate."""
        if force:
            raise ValueError("Force activation is prohibited for research models")
        gate = self.passes_quality_gate(gate_metrics, thresholds)
        if not gate['passed']:
            logger.warning("Research candidate failed its screening gate")
            return {'version': None, 'gate': gate, 'registered': False, 'activated': False}
        version = self.register_model(model_path, metrics, version=version, description=description)
        logger.info("Registered inactive research candidate %s", version)
        return {'version': version, 'gate': gate, 'registered': True, 'activated': False}

    def set_active_model(self, version: str) -> bool:
        """Promotion is disabled until independent evaluation and approval are implemented."""
        logger.warning("Model activation for %s is disabled pending independent evaluation", version)
        return False

    def get_active_model(self) -> Optional[Dict]:
        """Get the currently active model"""
        if self.registry['current_model']:
            return self.get_model(self.registry['current_model'])
        return None

    def get_model(self, version: str) -> Optional[Dict]:
        """Get model by version"""
        for model in self.registry['models']:
            if model['version'] == version:
                return self._with_weights_status(model)
        return None

    def list_models(self) -> List[Dict]:
        """List all registered models, annotated with real weight-file status"""
        return [self._with_weights_status(model) for model in self.registry['models']]

    def get_latest_model(self) -> Optional[Dict]:
        """Get the latest model by creation date"""
        if not self.registry['models']:
            return None

        return self._with_weights_status(
            max(self.registry['models'], key=lambda x: x['created_at'])
        )

    def _with_weights_status(self, model: Dict) -> Dict:
        """
        Attach whether the model's weight file actually exists on disk.

        The registry is just JSON metadata — nothing stops an entry from
        claiming training metrics for a version whose .pth file was never
        produced (or was deleted). Callers (e.g. the admin API) must not
        present metrics as validated/active without checking this.
        """
        annotated = dict(model)
        model_path = model.get('model_path')
        annotated['weights_available'] = bool(model_path) and Path(model_path).exists()
        return annotated

