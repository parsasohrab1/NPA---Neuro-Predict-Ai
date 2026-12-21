"""Sanity checks on the public evaluation artifact."""
from __future__ import annotations

import json
from pathlib import Path

RESEARCH = Path(__file__).resolve().parents[1]
RESULTS = RESEARCH / "results" / "results.json"


def test_results_file_exists_and_tasks():
    assert RESULTS.is_file(), "Run ./research/scripts/run_all.sh first"
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert data.get("maturity_level") == 5
    assert "trl" not in json.dumps(data).lower()
    tasks = data["tasks"]
    for key in ("oasis_longitudinal_dementia", "uci_parkinsons"):
        assert key in tasks
        assert tasks[key]["models"]["logistic"]["cv_auc"] > 0.5
    ab = data["modality_ablation_oasis_longitudinal"]
    assert ab["fused_all"]["cv_auc"] >= ab["imaging_summary"]["cv_auc"] - 0.05


def test_figures_exist():
    data = json.loads(RESULTS.read_text(encoding="utf-8"))
    for name in data["figures"]:
        path = RESEARCH / "figures" / data["figures"][name]
        assert path.is_file(), f"missing figure {name}"