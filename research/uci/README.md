# UCI research models

These are task-specific research baselines trained on the original UCI archives
in `data/external/uci`. They are not the 50-input clinical model and do not
provide validated diagnoses. No MRI or missing biomarker values are fabricated.

Run from the repository root with numpy, pandas and scikit-learn:

    python3 research/uci/train.py --seed 42
    python3 research/uci/check_exports.py

Artifacts are JSON in `models/research_uci`. Each includes feature order and
scaling parameters. `predict.py` returns positive-class scores or UPDRS estimates.
Classification scores are uncalibrated. They must not be used for clinical decisions.

The 25% holdout is split by subject code, with four-fold group cross-validation
on training subjects for hyperparameter selection. Classification metrics average
scores per subject code. Regression reports both pooled recording metrics and
subject-macro MAE. Confidence intervals resample held-out subject codes. The
small holdouts give uncertain estimates. The Parkinsons classification archive
contains 32 distinct codes although UCI describes 31 participants.

These evaluations are internal holdouts from each source. Independent clinical
validation and validation on the intended population remain outstanding.
Attribution and licenses are in `data/external/uci/manifest.json`.

## Neural research adaptations

`neural.py` trains the NeuroPredict feature extractor and the appropriate
Alzheimer or Parkinson head on each dataset's observed features. Telemonitoring
uses a two-output linear regression head for motor and total UPDRS. The
unobserved disease head is excluded from each checkpoint. This is not a trained
50-input multimodal clinical checkpoint.

Install CPU PyTorch 2.6 and the dependencies above, then run

    python3 research/uci/neural.py --seed 42
    python3 research/uci/check_neural.py

The second command reloads the saved checkpoints and reproduces the reported
holdout metrics. Feature schemas, scaler parameters and SHA-256 hashes accompany
each checkpoint in `models/research_uci_neural`. Early stopping uses a separate
subject-grouped validation split. All outputs are research-only.
