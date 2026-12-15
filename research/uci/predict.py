"""Load exported UCI research models. Never used by the clinical prediction API."""
import json
from pathlib import Path
import numpy as np


def predict(model_path, frame):
    model = json.loads(Path(model_path).read_text())
    if model["format_version"] != 1 or model["research_only"] is not True:
        raise ValueError("Unsupported research model")
    features = model["features"]
    if list(frame.columns) != features:
        raise ValueError("Feature names and order must match the model")
    x = frame.to_numpy(dtype=float)
    mean = np.asarray(model["scaler"]["mean"])
    scale = np.asarray(model["scaler"]["scale"])
    if not np.isfinite(x).all() or (scale <= 0).any():
        raise ValueError("Invalid features or scaling parameters")
    scaled = (x - mean) / scale
    coef = np.asarray(model["coef"])
    intercept = np.asarray(model["intercept"])
    scores = scaled @ coef.T + intercept
    if model["task"] == "classification":
        if model["classes"] != [0, 1]:
            raise ValueError("Unexpected classes")
        return 1 / (1 + np.exp(-np.clip(scores.reshape(-1), -700, 700)))
    if model["task"] == "regression":
        return scores
    raise ValueError("Unknown task")
