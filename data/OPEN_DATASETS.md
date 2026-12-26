# Open datasets (no individual access request)

This project can download the following openly accessible datasets. They are real research datasets, not synthetic patient records. **Do not interpret the labels as a clinically validated diagnostic test.**

## Download

From the repository root:

```bash
python data/scripts/download_open_datasets.py --dataset all
```

For Parkinson's OpenNeuro datasets, install the AWS CLI first (the script uses anonymous public S3 access; no AWS account/key is needed). To download one dataset only:

```bash
python data/scripts/download_open_datasets.py --dataset alzheimer
python data/scripts/download_open_datasets.py --dataset parkinson-lhsc
python data/scripts/download_open_datasets.py --dataset parkinson-rest
```

Files are placed in `data/raw/`. New raw downloads are excluded from Git; existing tracked source metadata and license files remain at their original paths. Review release-specific subject definitions and terms before use. The project’s benchmark records the actual available cohort composition; do not infer a clinical cohort from the dataset name.

## Included sources

| Dataset | Contents | Access / terms |
|---|---|---|
| Alzheimer MRI Preprocessed Dataset | 6,400 preprocessed 128×128 MRI images, four severity/normality classes | Mendeley Data, CC BY 4.0; dataset description says images were collected from multiple websites, hospitals and public repositories |
| OpenNeuro ds004471 (LHSCPD) | Parkinson's disease and control MRI, BIDS/NIfTI; 40 subjects, about 325 MB | Open access, CC0; anonymous S3 download |
| OpenNeuro ds005892 | Resting-state MRI cohorts: healthy controls, PD-NC and PD-MCI; about 2.4 GB | Open access, CC0; anonymous S3 download |

## Source records

- Alzheimer MRI: https://data.mendeley.com/datasets/3r8hw8wmmk/1 (DOI: 10.17632/3r8hw8wmmk.1)
- Parkinson's LHSCPD: https://openneuro.org/datasets/ds004471 (DOI: 10.18112/openneuro.ds004471.v1.0.1)
- Parkinson's resting-state: https://openneuro.org/datasets/ds005892 (DOI: 10.18112/openneuro.ds005892.v1.0.0)

## Important limitations

- "No request" here means no project application or manual access approval; OpenNeuro still requires a network download and the Alzheimer archive is served by Mendeley Data.
- The Alzheimer archive contains preprocessed image slices, not necessarily one independent scan per person. Do not equate 6,400 images with 6,400 patients.
- Keep participant-level splits where subject identifiers are available to prevent data leakage.
- Do not merge labels across datasets without checking diagnosis definitions, acquisition protocols, and licenses.
- These datasets do not provide a complete, harmonized clinical cohort for both Alzheimer's and Parkinson's. ADNI, PPMI and some OASIS releases have separate registration/terms and are not included in this no-request downloader.
