# Parkinson cohort classification with age and sex

**Research only.** At the 0.5 cutoff this baseline missed all 11 female cases and classified all 7 male controls as cases. The results are too unstable for clinical use. The task measures membership in an existing study group. It cannot establish future disease risk.

## Data and method

Kemp AS et al., [OpenNeuro ds005892 v1.0.0](https://doi.org/10.18112/openneuro.ds005892.v1.0.0), CC0. The release describes consent for the original study. No new ethics approval, restricted-data access or specialist sign-off is claimed here.

The 55 metadata rows represent 33 Parkinson cases (18 PD-NC and 15 PD-MCI) and 22 controls. The script checks the release checksum and rejects missing or repeated participant IDs. Each of ten repetitions uses five stratified folds, with scaling, encoding and class-balanced logistic regression fitted only on the training participants. Only age and sex enter the model. Average each participant's ten held-out scores before thresholding at 0.5. Each participant contributes once to the table.

## Internal evaluation

| Group | Cases / controls | Sensitivity | Specificity | ROC AUC | Brier score | Mean score / observed case fraction |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All | 33 / 22 | 60.6% | 59.1% | 0.687 | 0.227 | 0.513 / 0.600 |
| Under 65 | 14 / 5 | 78.6% | 60.0% | 0.786 | 0.152 | 0.629 / 0.737 |
| 65 and older | 19 / 17 | 47.4% | 58.8% | 0.563 | 0.267 | 0.452 / 0.528 |
| Female | 11 / 15 | 0.0% | 86.7% | 0.461 | 0.261 | 0.359 / 0.423 |
| Male | 22 / 7 | 90.9% | 0.0% | 0.727 | 0.197 | 0.651 / 0.759 |

For the three equal-width score bands, the mean score and observed fraction were 0.237 and 0.333 (9 participants), 0.470 and 0.517 (29), and 0.733 and 0.882 (17). The [aggregate results](../../models/validation/parkinson_internal_evaluation.json) include subgroup calibration bins. Small cells, case-control sampling and class weighting limit interpretation. These figures do not estimate population calibration. The [older benchmark](../../models/validation/real_parkinson_metadata_benchmark.json) averaged fold metrics, so its numbers are not directly comparable.

## Reproduction

From the repository root with backend dependencies installed, obtain the public metadata from the [release](https://github.com/OpenNeuroDatasets/ds005892/tree/1.0.0) without modifying line endings.

```bash
git -C /path/to/ds005892 show 1.0.0:participants.tsv > /path/to/participants.tsv
python backend/scripts/real_parkinson_metadata_benchmark.py --source /path/to/participants.tsv
```

The script saves aggregates only. It does not activate a checkpoint. This cohort contains no Alzheimer cases. The separate ds004471 DBS cohort lacks controls. Neither synthetic rows nor resampling this cohort would establish independent validation.

## Outstanding review

Before external evaluation, document approval for an independent dataset with controls, the applicable institutional ethics determination, participant overlap checks, inclusion criteria and the locked model, preprocessing and threshold. Record site-specific results, uncertainty and subgroup performance. A neurologist should assess the label definitions, the observed error patterns and the intended use before any clinical interpretation.
