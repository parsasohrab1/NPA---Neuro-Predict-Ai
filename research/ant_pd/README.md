# ANT Parkinson research experiment

Source: [OpenNeuro ds001907 v2.0.3](https://doi.org/10.18112/openneuro.ds001907.v2.0.3), CC0. Cite Day et al., Attention Network Test fMRI data for participants with Parkinson's disease and healthy elderly, [data paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC7217223/).

The cohort has 25 healthy older adults and 21 people with Parkinson's disease. Only the first T1 session is used, so each participant appears once. The versioned annex pointers supply image size and MD5 checksums. The source demographics file is verified by SHA-256. Its irregular CSV rows require explicit alignment checks. The preparation script verifies the group against the documented ID prefix, age against visit age, and MoCA against its unadjusted score and education adjustment. One missing education value is excluded from training.

Inputs are age, recorded gender, education years, MoCA and 32 coarse T1 intensity features. The image features use the same research-only extractor as the Besga experiment. Other clinical slots are masked after scaling. UPDRS and diagnosis-derived variables are deliberately excluded as predictors.

## Reproduce

From the repository root, install the neural requirements plus nibabel and scikit-learn, then run

```bash
python data/external/ant_pd/prepare.py
python research/ant_pd/train.py
```

The raw scans and full clinical table are not committed. The preparation script creates a local filtered clinical table. Images are checked against the pinned version and manifest. The model is research-only and is incompatible with the production clinical service. A single small internal holdout cannot establish clinical validity. Metrics and baseline comparisons are in `models/research_ant_pd/metrics.json`.
