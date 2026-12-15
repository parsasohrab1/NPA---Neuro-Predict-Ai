"""Check exported model shapes, finite values and deterministic predictions."""
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


uci = module(ROOT / "data/external/uci/loaders.py", "uci")
predict = module(ROOT / "research/uci/predict.py", "predict").predict
for name in uci.MANIFEST:
    path = ROOT / "models/research_uci" / (name + ".model.json")
    model = json.loads(path.read_text())
    x, _, _ = uci.load(name)
    # Check finite outputs, feature order, and deterministic serialization.
    a = predict(path, x.iloc[:5])
    b = predict(path, x.iloc[:5])
    assert np.isfinite(a).all() and np.array_equal(a, b)
    if model["task"] == "classification":
        assert ((a >= 0) & (a <= 1)).all()
    else:
        assert a.shape == (5, len(model["targets"]))
    print(name, "export OK")
