# Firoozgar Hospital Alzheimer MRI cohort

## Source and licence

- Dataset: Alzheimer's disease MRI images, Mendeley Data, version 2.
- DOI: 10.17632/kcjt4v658x.2
- URL: https://data.mendeley.com/datasets/kcjt4v658x/2
- Source institution: Firoozgar Hospital, Tehran, Iran; funded by Iran University of Medical Sciences.
- Licence: Creative Commons Attribution 4.0 International (CC BY 4.0). Cite the dataset and preserve attribution and licence information in any redistribution or derivative work.
- Dataset contributors: Sina Fathi, Ali Ahmadi, Mostafa Almasi-Dooghaee, Melika Sadegh.

## Cohort

The public record describes 26 subjects:
- 10 Alzheimer's disease (AD)
- 10 mild cognitive impairment (MCI)
- 4 normal controls (NC)

The associated peer-reviewed study reports T2-weighted axial MRI data and uses the Firoozgar cohort as a local validation cohort after training/evaluation on ADNI. The local cohort is small and must remain a subject-level external evaluation set; slices from one subject must never be split across training and test partitions.

## Local import

Run from the repository root:

```powershell
.venv311\Scripts\python.exe data\scripts\import_firoozgar_dataset.py
```

If the ZIP has already been downloaded:

```powershell
.venv311\Scripts\python.exe data\scripts\import_firoozgar_dataset.py --skip-download
```

The archive and extracted MRI data are stored under `data/raw/firoozgar_alzheimer/` and are intentionally excluded from Git. Do not commit raw clinical images.

## Required validation before modeling

1. Inspect the archive and inventory every image and metadata file.
2. Recover subject-level labels and map only verified subject identifiers to AD/MCI/NC.
3. Confirm image modality, orientation, dimensions, and duplicate/slice relationships.
4. Split only by subject; never by slice.
5. Keep this cohort locked as external validation if the training cohort is ADNI.
6. Report per-class sensitivity, specificity, balanced accuracy, macro-F1, ROC-AUC with uncertainty, and confusion matrix. With only four controls, uncertainty is substantial.
7. Do not use the 26 subjects as a standalone clinical training or deployment dataset.

## Publication

Fathi et al. (2024), “A Deep Learning-Based Ensemble Method for Early Diagnosis of Alzheimer's Disease using MRI Images,” Neuroinformatics 22, 89–105. DOI: 10.1007/s12021-023-09646-2. The paper reports ADNI as the training/evaluation cohort and Firoozgar as independent local validation. The published high scores are the authors' results and must not be attributed to NeuroPredict.
