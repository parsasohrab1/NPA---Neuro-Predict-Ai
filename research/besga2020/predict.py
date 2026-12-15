"""Research-only inference for the Besga adaptation. Never use for clinical decisions."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import torch

from features import FEATURE_VERSION, image_features, clinical_vector
from train import ADResearchNetwork, ROOT, SLOTS, transform


def predict(image, age, directory):
    metadata = json.loads((directory / "metadata.json").read_text())
    checkpoint = directory / "ad_research.pt"
    if (metadata.get("feature_version") != FEATURE_VERSION or metadata.get("observed_slots") != SLOTS
            or metadata.get("production_compatible") is not False
            or hashlib.sha256(checkpoint.read_bytes()).hexdigest() != metadata["checkpoint_sha256"]):
        raise ValueError("Checkpoint or feature schema mismatch")
    x = clinical_vector(age, image_features(image))[None, :]
    z = transform(x, np.asarray(metadata["scaler_mean"]), np.asarray(metadata["scaler_scale"]))
    model = ADResearchNetwork()
    model.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
    model.eval()
    with torch.no_grad():
        return float(model(torch.tensor(z)).item())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--age", type=float, required=True)
    parser.add_argument("--model", type=Path, default=ROOT / "models/research_besga2020")
    args = parser.parse_args()
    print(json.dumps({"research_only": True, "score": predict(args.image, args.age, args.model)}))
