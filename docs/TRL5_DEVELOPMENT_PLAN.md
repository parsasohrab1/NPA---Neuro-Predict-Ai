# NeuroPredict-AI V2 development plan

Status: research prototype; TRL 3 provisional, not formally demonstrated. Target TRL 5 conditional on evidence.

## Phase 1: baseline audit
- Inventory source, dependencies, datasets, model checkpoints and tests.
- Reproduce training and inference; prohibit mock predictions in clinical mode.
- Reconcile SRS with actual architecture (shared MLP versus proposed multimodal attention).
- Verify frontend entrypoints and integration.

## Phase 2: data and ML
- Obtain authorized ADNI/OASIS/PPMI access; no patient-level data in public GitHub.
- Define separate disease endpoints and prediction horizons; distinguish diagnosis from future risk.
- Patient-level splits, site-aware external validation, training-only preprocessing.
- Train simple baselines before multimodal models; evaluate missing modalities and calibration.

## Phase 3: product
- Version models and preprocessing; fail closed when checkpoints are unavailable.
- Add validated explanations, uncertainty, API contracts and clinical UI.
- Test security, privacy, integration and usability.

## Evidence gates
TRL 3: reproducible proof of concept.
TRL 4: integrated prototype verified in laboratory conditions, with test logs and model metrics.
TRL 5: validation in relevant environment with independent clinical data and documented workflow/usability evidence.

No clinical deployment or regulatory compliance claim is authorized by this plan. Metrics must be measured, not inferred from requirements. Schedule target: 12 weeks, contingent on data access and clinical collaboration.
