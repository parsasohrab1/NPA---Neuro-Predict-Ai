# Exploratory Parkinson's dysphonia benchmark — 2026-12-28

Source: [UCI Parkinsons](https://archive.ics.uci.edu/dataset/174/parkinsons),
Oxford Parkinson's Disease Detection Dataset, Max A. Little and colleagues,
with public mirror `ncdingari/Datasets/oxford-parkinsons/parkinsons_classification_data.csv`.
Use the source attribution and cited research when reporting; check the
source licence and mirror terms. No patient-level data are re-published here.

Retrieve the pinned mirror file into local
`research-data/portfolio-neuropredict/` and run:

```bash
python research/portfolio_neuropredict/run.py research-data/portfolio-neuropredict/parkinsons_classification_data.csv
```

Requires numpy, pandas, scikit-learn and joblib. Exact mirror SHA-256
is checked; the UCI original download bytes were not independently compared.
The mirror has 195 recordings, 22 features, and **32 unique identifier
prefixes**, while UCI documentation states 31 individuals. This unresolved
discrepancy is retained, not silently corrected; group-based separation
does not establish verified person-level independence. Two fixed models,
logistic regression and ExtraTrees, are evaluated leave-one-identifier-group-out
and compared to the majority baseline. Results are in results.json.

This is a small, single-source case-control **voice** benchmark, not a
validated Parkinson's diagnosis, Alzheimer risk model, MRI module or
clinical recommendation. TRL-5 requires authorized relevant cohorts, identity
and label reconciliation, independent external prospective evaluation,
calibration and clinician review. The fitted models are research-only and
not wired into clinical or patient-facing inference.
