# EEG research pipeline — NEMAR on004504

This adds a separate EEG research workflow for the public NEMAR mirror of
OpenNeuro `ds004504`. It does **not** change the existing 50-feature clinical
MRI/biomarker model or its preprocessing schema.

## Dataset and provenance

- Dataset: [NEMAR on004504](https://www.nemar.org/dataset/on004504)
- OpenNeuro source: [ds004504](https://openneuro.org/datasets/ds004504)
- DOI: `10.82901/nemar.on004504`
- License: CC0 (check the dataset page again before redistribution)
- Modalities: resting-state EEG; 88 participants in the published dataset:
  Alzheimer's disease, frontotemporal dementia (FTD), and healthy controls.
- This is EEG-only data. It is not MRI, Parkinson's disease, or a multi-modal
  cohort. Do not combine these labels with MRI rows or the clinical 50-feature
  training CSV.

## Install

From the repository root:

```bash
python -m pip install -r backend/requirements.txt
python -m pip install nemar-cli
```

The backend requirements include MNE and MNE-BIDS for EEG file support.

## Download

The dataset is approximately 5.38 GB. Keep it outside Git history:

```bash
python backend/scripts/download_eeg_dataset.py
```

To also fetch preprocessed derivatives (larger download):

```bash
python backend/scripts/download_eeg_dataset.py --derivatives
```

For a small smoke-test download, pass a few subject IDs:

```bash
python backend/scripts/download_eeg_dataset.py --subjects sub-001 sub-002
```

The downloader invokes the NEMAR CLI from `data/external`; expected location:

```
data/external/on004504/
```

The dataset files are intentionally not committed to GitHub. See the NEMAR
dataset page for current download options and terms.

## Extract features and train

From the repository root:

```bash
python backend/scripts/train_eeg_model.py
```

Optional parameters:

```bash
python backend/scripts/train_eeg_model.py --window-seconds 10 --test-size 0.25 --seed 42
```

Outputs are written to `backend/models/eeg/on004504/`:

- `participant_features.csv`: one aggregated row per participant.
- `eeg_on004504_logreg.joblib`: scaled logistic-regression research baseline.
- `metrics.json`: participant-level holdout metrics and exact split IDs.

The pipeline reads BIDS `participants.tsv`, recognizes the common diagnosis
codes A/AD, F/FTD, and C/CN/HC, and fails closed on unknown group labels. If the
dataset's metadata uses different values, inspect the table and deliberately
extend `LABEL_ALIASES`; do not silently relabel unknown participants.

Raw EEG is loaded with MNE, EEG channels are selected, signals are band-pass
filtered (1–40 Hz where sampling rate permits), line-noise notch filtered, and
split into non-overlapping windows. Spectral band powers, spectral entropy and
Hjorth features are aggregated across windows into one feature row per person.

## Evaluation and limitations

- The split is stratified at the participant level; windows from the same
  participant are aggregated before splitting to prevent window-level leakage.
- The default estimator is a scaled, class-weighted logistic-regression
  baseline, not the existing NeuroPredict clinical model.
- The dataset is small and contains three diagnostic groups. Report class-wise
  metrics and uncertainty; do not treat a single holdout score as clinical
  evidence.
- This pipeline is research-only. It is not a diagnostic device and has not
  been clinically validated or externally validated.
- No training result is claimed until the dataset has actually been downloaded
  and the training script has run successfully on it.

## Unit tests

From `backend/`:

```bash
pytest tests/test_eeg_pipeline.py -q
```

Tests use synthetic signals and metadata fixtures only; passing them verifies
pipeline logic, not model performance on the real EEG cohort.
