# NeuroPredict-AI — Technology Readiness Level 4 (TRL 4)
# سند آمادگی فناوری سطح ۴

**Scope:** laboratory breadboard of the AD/PD risk model. Not a diagnostic claim and not TRL 5.

## Definition

TRL 4 means the integrated component is validated in a **laboratory** environment (EU/NASA scale). For this system that is a controlled synthetic cohort, a patient-level holdout, a trained `MultiModalNeuralNetwork`, classical baselines, calibration and subgroup metrics, a reloadable checkpoint, and a drift reference. It is not validation on an independent clinical cohort.

The cohort in `data/synthetic/large/generated/` is synthetic. Files named “real” or “ADNI/OASIS/PPMI-inspired” elsewhere in the repo are patterned on published studies; they are not those studies’ data. Metrics from this gate must not be quoted as clinical performance.

## Exit criteria

| # | Criterion | Threshold |
|---|---|---|
| L1 | Evidence is explicitly a laboratory, synthetic, non-clinical run | `environment=laboratory`, `data_source=laboratory_synthetic`, `not_clinical_validation=true` |
| L2 | Patient-level holdout | `group_by_patient_id`, no shared patient ids, ≥200 patients, ≥40 test rows |
| L3 | Held-out discrimination above chance | both diseases, ≥10 test positives, AUC ≥ 0.70 |
| L4 | Classical baselines on the same split | logistic regression and random forest AUCs recorded |
| L5 | Calibration measured | ECE recorded for both diseases (the ≤0.10 bar is TRL 5, not TRL 4) |
| L6 | Subgroup metrics measured | sex and age band recorded |
| L7 | Integrated reload | checkpoint, preprocessing sidecar, finite smoke prediction |
| L8 | Drift reference | PSI reference stored for the laboratory version |
| L9 | Not promoted clinically | `current_model` is not the laboratory version |

L3 is a laboratory functional bar (better than chance on an easy synthetic table). It is intentionally weaker than the TRL 5 external-cohort bars in `docs/regulatory/TRL5_READINESS.md`.

## How to reproduce

```sh
python backend/scripts/trl4_laboratory.py
python backend/scripts/trl4_gate.py
```

Claim TRL 4 only when the gate prints `TRL 4 laboratory evidence: COMPLETE`. The measured record is `models/validation/laboratory_trl4.json`.
