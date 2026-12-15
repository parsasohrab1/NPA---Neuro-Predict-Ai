# Besga 2020 MRI research experiment

This experiment trains NeuroPredict's 50-input feature extractor and Alzheimer head using actual T1 MRI and age. The target is Alzheimer disease versus bipolar disorder or healthy control. It does not train a Parkinson head or the full clinical input set.

## Data and attribution

Besga A, Chyzhyk D, Graña M, Gonzalez-Pinto A. An Imaging and Blood Biomarkers Open Dataset on Alzheimer's Disease vs. Late Onset Bipolar Disorder. Front Aging Neurosci 12:583212 (2020). [Article](https://doi.org/10.3389/fnagi.2020.583212), [dataset](https://doi.org/10.5281/zenodo.3935636). The [public redistribution](https://github.com/data-others/disease/releases/tag/ubc-ad_bd) supplies the T1 files and participant table used here under CC BY 4.0. The release manifest pins file sizes and SHA-256 digests. The download script verifies them. Raw images and the participant table are downloaded locally and excluded from Git.

There are 78 participants, including 35 with AD, 24 with bipolar disorder and 19 healthy controls. The 32 image features are means of equal voxel-fraction blocks after canonical orientation and per-image intensity clipping. These blocks are not anatomically registered or validated biomarkers. Age occupies slot 0 and image features occupy slots 16–47. All other slots are zero after scaling and represent missing inputs, not measured clinical values. No sex encoding or blood biomarker mapping is assumed.

## Reproduce

Install the neural requirements plus `nibabel` and `scikit-learn`, then run from the repository root.

```bash
python data/external/besga2020/download.py
python research/besga2020/train.py
python research/besga2020/predict.py --image data/external/besga2020/raw/sub-104_T1w.nii.gz --age 79
```

The example is for software testing only. Supply the actual age corresponding to the scan when running research inference.

## Limitations

The seed-42 split is 46 training, 16 validation and 16 held-out participants, stratified by diagnosis. The scaler is fitted on training data only. The validation set selects the epoch. The checkpoint is reloaded and its predictions verified. Test results and fixed logistic baselines are in `models/research_besga2020/metrics.json`.

The neural model performed poorly on this small internal holdout. Scanner, age and field-of-view confounding are possible. There is no independent external validation, and this checkpoint is incompatible with the production clinical service. Do not promote it to clinical use. The scores are not validated clinical probabilities.
