#!/usr/bin/env python3
"""TRL-4 gate: laboratory breadboard evidence only.

Exit 0 when the integrated component has been validated in the laboratory.
Passing this gate is not a clinical or TRL 5 claim. See docs/regulatory/TRL4_READINESS.md.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "models" / "validation" / "laboratory_trl4.json"
REGISTRY = ROOT / "models" / "registry.json"


def _load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def evaluate(evidence, registry):
    results = []
    evidence = evidence or {}
    registry = registry or {}
    lab = registry.get("laboratory_model") or {}
    diseases = evidence.get("diseases") or {}

    def add(name, ok):
        results.append((name, bool(ok)))

    add("L1 laboratory scope (not a clinical claim)",
        evidence.get("environment") == "laboratory"
        and evidence.get("data_source") == "laboratory_synthetic"
        and evidence.get("not_clinical_validation") is True)
    add("L2 patient-level split, no leakage, n_patients>=200, n_test>=40",
        evidence.get("split_method") == "group_by_patient_id"
        and evidence.get("patient_leakage") is False
        and evidence.get("n_patients", 0) >= 200
        and evidence.get("n_test", 0) >= 40)
    for disease in ("alzheimer", "parkinson"):
        block = diseases.get(disease) or {}
        add(f"L3 {disease} held-out AUC>=0.70 and >=10 positives",
            block.get("n_positive_test", 0) >= 10
            and isinstance(block.get("auc"), (int, float))
            and block["auc"] >= 0.70)
        add(f"L4 {disease} baseline AUCs recorded",
            isinstance((block.get("baseline_auc") or {}).get("logistic_regression"), (int, float))
            and isinstance((block.get("baseline_auc") or {}).get("random_forest"), (int, float)))
        add(f"L5 {disease} ECE recorded",
            isinstance(block.get("ece"), (int, float)))
        add(f"L6 {disease} subgroup metrics recorded",
            "sex" in (block.get("subgroup") or {}) and "age_band" in (block.get("subgroup") or {}))
    checkpoint = ROOT / str(evidence.get("checkpoint") or "")
    add("L7 checkpoint and preprocessing sidecar reload",
        evidence.get("checkpoint_reloaded") is True
        and evidence.get("preprocessing_sidecar") is True
        and evidence.get("integration_smoke_finite") is True
        and checkpoint.is_file()
        and checkpoint.with_suffix(".preprocessing.json").is_file())
    drift = ROOT / str(evidence.get("drift_reference") or "")
    drift_state = _load(drift) or {}
    ref = drift_state.get("reference") or {}
    add("L8 drift reference matches laboratory version",
        drift.is_file()
        and ref.get("model_version") == evidence.get("drift_reference_version")
        and len(ref.get("samples") or []) >= 100
        and lab.get("version") == evidence.get("drift_reference_version")
        and lab.get("scope") == "laboratory"
        and lab.get("data_source") == "laboratory_synthetic"
        and lab.get("not_for_clinical_use") is True)
    add("L9 laboratory model is not the clinical current_model",
        evidence.get("clinical_model_activated") is False
        and registry.get("current_model") != lab.get("version"))
    return results


def main() -> int:
    results = evaluate(_load(EVIDENCE), _load(REGISTRY))
    ok = True
    for name, passed in results:
        print(f"{'PASS' if passed else 'FAIL'}  {name}")
        ok = ok and passed
    print("\nTRL 4 laboratory evidence:", "COMPLETE" if ok else "NOT YET (see docs/regulatory/TRL4_READINESS.md)")
    print("This gate does not establish clinical validity or TRL 5.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
