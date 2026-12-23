# Clinical validation development baseline

Status: preliminary static review; research use only. No clinical readiness or TRL claim is established.

## Findings
- `backend/app/services/ai_model_service.py`: inference architecture is a shared dense feature extractor with two heads; it differs from the SRS attention architecture. Confidence is score extremity, not calibrated uncertainty. Risk cutoffs are fixed. Feature attribution is described as a placeholder. Checkpoint loading and mock safeguards exist; verify them end to end.
- `backend/app/services/training/evaluator.py`: confusion matrix may not have four cells on single-class inputs; undefined AUROC is represented as zero; Youden threshold selection must be separated from final test evaluation.
- `STATUS.md`: historical status statements require reconciliation with current code and artifacts.

## Development gates
- [ ] P0: Inventory model checkpoints, dataset provenance, licenses, consent and synthetic versus real records. Do not commit identifiable patient data.
- [ ] P0: Define intended population, index time, disease endpoints, prediction horizon and research-only labeling.
- [ ] P1: Harden evaluator with input validation, explicit undefined metrics, AUPRC, Brier score and regression tests.
- [ ] P1: Establish patient-grouped splits, training-only preprocessing and validation-only threshold selection. Lock final test set.
- [ ] P1: Verify inference fails closed without approved weights and preprocessing; ensure mock outputs cannot be mistaken for clinical results.
- [ ] P2: Compare simple baselines against multimodal fusion; quantify missing modality robustness, calibration and subgroup performance.
- [ ] P2: Validate explanation fidelity; do not treat attention weights as causal explanations.
- [ ] P3: Run CI and document reproducible metrics, limitations and external validation requirements.

## Acceptance
Record dataset version, split manifest, model version, code commit, metrics with uncertainty, and test results. No clinical deployment until appropriate independent validation and governance review. TRL 5 is a target, not an achieved status.

Development branch: `sonia/clinical-validation`. Main remains unchanged.
