# NeuroPredict-AI — maturity level 5 public evaluation

Reproducible **research** pipeline for manuscript evidence. It does **not** claim clinical deployment or licensed-cohort validation.

## One command

From the repository root:

```bash
./research/scripts/run_all.sh
```

Outputs:

- `research/results/results.json` — metrics, baselines, modality ablation, provenance
- `research/figures/` — ROC, calibration, comparison plots from real runs

## Data (public only)

| Dataset | Source |
|---------|--------|
| OASIS longitudinal & cross-sectional tables | https://www.oasis-brains.org/ |
| UCI Parkinson's (voice features) | https://archive.ics.uci.edu/dataset/151/parkinsons |

Shipped copies live under `research/data/public/` (OASIS redistribution terms; UCI CC BY 4.0).

## Honest scope

- Tabular **fusion proxy** (gradient boosting, random forest, logistic regression, MLP) on public tables.
- **Modality ablation** separates cognitive/clinical vs imaging-summary columns on OASIS longitudinal visits.
- Full multimodal CNN+attention stack in `backend/` is **not** re-trained here; metrics do not substitute for imaging-pipeline benchmarks.

## Limits

No prospective trial, no IRB deployment claim, no substitute for clinician judgment. Sibling **MRI volumetrics** screening study on OASIS uses a different endpoint and conformal alert framing.