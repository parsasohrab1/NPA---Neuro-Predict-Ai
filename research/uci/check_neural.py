"""Recompute held-out metrics from the saved neural weights."""
from pathlib import Path
import numpy as np
import pandas as pd
import json
import torch
from neural import ROOT, uci, metrics, split_groups
from neural_infer import predict

torch.set_num_threads(1)
directory = ROOT / "models/research_uci_neural"
for name in uci.MANIFEST:
    x, y, groups = uci.load(name)
    classification = name != "parkinsons-telemonitoring"
    _, _, test = split_groups(y, groups, classification, 42)
    p = predict(directory, name, x.iloc[test])
    report = json.loads((directory / (name + ".metrics.json")).read_text())
    if classification:
        sy, sp = metrics.grouped_classification(y.iloc[test], p, groups.iloc[test])
        result = metrics.class_metrics(sy, sp)
        for key in result:
            np.testing.assert_allclose(result[key], report["heldout_subject_metrics"][key], atol=1e-6)
    else:
        errors = pd.DataFrame(np.abs(p - y.iloc[test].to_numpy()), columns=y.columns)
        errors["group"] = groups.iloc[test].to_numpy()
        result = errors.groupby("group")[list(y.columns)].mean().mean()
        for key in result.index:
            np.testing.assert_allclose(result[key], report["heldout_subject_macro_mae"][key], rtol=1e-5)
    print(name, "checkpoint verified")
