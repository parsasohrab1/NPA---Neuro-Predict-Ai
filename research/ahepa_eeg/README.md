# AHEPA clinical table experiment

The [OpenNeuro ds004504 v1.0.8](https://doi.org/10.18112/openneuro.ds004504.v1.0.8) table is CC0. Cite [Miltiadous et al.](https://doi.org/10.3390/data8060095). It contains age, recorded gender, MMSE and group for 88 participants. The EEG recordings are not included here. This cohort has no paired MRI in this release and must not be joined to another cohort by row number or demographics.

Run `python research/ahepa_eeg/train.py` from the repository root. The script compares a demographic baseline with an exploratory MMSE model. MMSE may be involved in diagnosis and can inflate apparent performance. Scores are not validated clinical probabilities. Results and coefficients are saved in `models/research_ahepa/experiment.json`.
