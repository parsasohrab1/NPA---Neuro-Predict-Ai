"""Load a research-only neural checkpoint with its exact feature schema."""
import hashlib
import json
from pathlib import Path
import numpy as np
import torch
from neural import ResearchNetwork, HIDDEN


def predict(directory, dataset, frame):
    directory = Path(directory)
    meta = json.loads((directory / (dataset + ".metadata.json")).read_text())
    path = directory / (dataset + ".pt")
    if (meta["format_version"] != 1 or not meta["research_only"] or meta["dataset"] != dataset
            or meta["hidden_dims"] != HIDDEN
            or hashlib.sha256(path.read_bytes()).hexdigest() != meta["checkpoint_sha256"]):
        raise ValueError("Invalid checkpoint metadata")
    if list(frame.columns) != meta["features"]:
        raise ValueError("Feature schema mismatch")
    values = frame.to_numpy(dtype=np.float32)
    mean, scale = np.asarray(meta["scaler_mean"]), np.asarray(meta["scaler_scale"])
    if not np.isfinite(values).all() or not np.isfinite(scale).all() or (scale <= 0).any():
        raise ValueError("Invalid input or scaler")
    model = ResearchNetwork(len(meta["features"]), dataset)
    model.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    model.eval()
    with torch.no_grad():
        output = model(torch.tensor((values - mean) / scale, dtype=torch.float32)).numpy()
    if meta["target_mean"] is not None:
        return output * np.asarray(meta["target_scale"]) + np.asarray(meta["target_mean"])
    return output.reshape(-1)
