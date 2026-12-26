# Phase 0 — research training safety
2026-12-26. Research only; no clinical deployment or authorization.

## Supported workflow
Use the canonical dual-output trainer from the repository root with a compatible structured dataset. Explicit consent/access and source approval are a separate responsibility. Example with an existing **synthetic fixture only**:

```bash
python backend/scripts/train_and_validate.py \
  --data data/synthetic/samples/csv/sample_dataset_complete.csv \
  --data-kind synthetic --data-source sample-fixture \
  --epochs 5 --batch-size 16 --seed 42
```

All artifacts go into a unique ignored `models/local/research/<run-id>/` directory. A custom output base must be under `models/local/`. The training data hash, source declaration, seed, split patient counts and metrics are recorded without exporting patient identifiers. Do not store raw research data or logs with identifiers in Git.

Research mode requires the structured clinical fields and explicit supported gender encoding. A declared research source must not be a known generated/mixed collection path. Neither declaration nor quality thresholds establish lawful provenance or clinical validity. The downloaded UCI acoustic-only data and MRI images are **not** compatible with the 50-value structured model: implement separate task-specific baselines and image encoders in later phases.

## Protections
- No missing, empty or whitespace-only patient ID; CSV IDs read as strings (leading zeros retained).
- No row-level fallback. Explicit binary labels for both outcomes or supported Normal/Alzheimer/Parkinson diagnosis; incomplete, unsupported and non-binary labels rejected. No substitution of absent disease labels with zeros.
- Group partitions stratify unique participants on both disease outcomes; repeated visits stay together, and each required partition must contain both classes. Sparse strata halt rather than silently relax validation.
- Optional cross-validation runs on the already locked training subjects only, with train-only scaling, separate model initialization and no validation/test subjects. Fold scores remain exploratory (early stopping uses the fold's validation portion); do not claim independent nested-CV performance.
- Final train-only scaler and batch size are wired into the main training path. Best weights use a deep copy to avoid mutation in later epochs.
- Training output has a research-only registry. Passing quality screening may register an inactive candidate but can never make it active. `--force-activate`, legacy `--set-active`, registry promotion and the admin activation endpoint cannot promote a model. No serving checkpoint or drift reference is copied or changed.
- Legacy scripts use old APIs and are not the supported research runner; activation flags are rejected and copy-to-serving logic removed. Port them separately rather than relying on them.

## Verification
Standalone regression test (uses NumPy, pandas, scikit-learn, no Torch/API initialization):

```bash
python backend/tests/unit/test_research_pipeline_safety.py
```

The test covers participant IDs, missing/invalid labels, deterministic disjoint partitions, no holdout IDs in CV, rare/single-class rejection, force activation rejection and registry isolation. Existing full-backend tests are updated to require IDs and an inactive registry; run full CI with the repo's pinned dependencies. No real data was used or model trained during this phase. Independent evaluation, formal promotion procedure, external site validation and actual PD-specific acoustic models remain open.
