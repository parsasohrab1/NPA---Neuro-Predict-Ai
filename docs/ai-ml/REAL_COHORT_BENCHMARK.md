# Real-cohort exploratory benchmark

**Status:** exploratory only; not a diagnostic system and not evidence of TRL 5.

## Dataset actually used

- OpenNeuro ds005892, DOI: 10.18112/openneuro.ds005892.v1.0.0
- CC0-1.0.
- 55 participant records: 22 Control, 18 PD-NC, 15 PD-MCI.
- The participant-level metadata includes age, sex, and cohort label.
- Source: https://openneuro.org/datasets/ds005892

## What was trained

A scikit-learn logistic-regression baseline using **age and sex only**. No MRI voxels, cognitive scores, biomarkers, or synthetic rows were used. Duplicate participant IDs are rejected. Preprocessing is fitted within each fold.

Validation: 10 repetitions of stratified 5-fold cross-validation. Since repeated folds overlap, these are descriptive internal estimates, not independent external validation.

## Results

| Task | N | ROC-AUC (mean ± SD) | Balanced accuracy (mean ± SD) |
|---|---:|---:|---:|
| Parkinson cohort (PD-NC + PD-MCI) vs Control | 55 | 0.710 ± 0.127 | 0.626 ± 0.125 |
| PD-MCI vs PD-NC | 33 | 0.560 ± 0.201 | 0.603 ± 0.169 |

These weak and variable results are a more realistic warning than the near-perfect scores on generated synthetic data. Age/sex are not sufficient disease biomarkers, and the sample is small.

## Limitations and next work

1. This is one small cohort from one study; it does not establish generalization across scanners, sites, or populations.
2. The benchmark uses demographic metadata only. It is not an MRI-trained model.
3. The dataset has no Alzheimer cohort. Alzheimer claims must remain on hold until a real, appropriately licensed subject-level dataset is obtained.
4. OpenNeuro ds004471 contains 40 Parkinson's disease participants who underwent DBS, without a healthy-control arm; it is useful for MRI QC and descriptive work, not standalone case-control training.
5. The legacy `data/synthetic/large/research_inspired` and `data/synthetic/research_inspired` folders contain generated/real-pattern-inspired records, not verified real patient records. Do not use them as real-world clinical data.
6. No model in this benchmark is activated in the clinical/current-model registry.

## Reproduce

From repository root:

```powershell
.venv311\Scripts\python.exe backend\scripts\real_parkinson_metadata_benchmark.py
```

Machine-readable results: `models/validation/real_parkinson_metadata_benchmark.json`.
