# Data layout and provenance

This repository is for research and demonstration, not clinical diagnosis. The legacy names `real_data` and `large_dataset/real` are misleading: the project's [provenance correction](REAL_DATA_SOURCES.md) identifies their tracked fixtures as simulated or research-pattern-inspired, **not actual patient records**. This reorganization preserves their bytes and filenames, including older `real_*` names. It does not independently audit every row, license or patient identifier.

| Path | Purpose |
| --- | --- |
| `synthetic/samples/` | Small generated sample CSVs and illustrative MRI arrays |
| `synthetic/research_inspired/` | Legacy simulated research-inspired CSVs, arrays and metadata |
| `synthetic/large/generated/` | Large generated cohort (complete file and batches) |
| `synthetic/large/research_inspired/` | Large generated cohort historically called real-based |
| `raw/` | Existing research-source metadata and local downloads; preserve source structure, licenses and BIDS layout |
| `reports/` | Existing research QC report; not a diagnosis |
| `scripts/` | Acquisition, generation, inspection and visualization utilities |
| `local/` | Untracked collection output, exports and plots (created on demand) |
| [catalog.json](catalog.json) | Historical relocation inventory with Git blob IDs and sizes (140 preserved fixtures) |

Raw source files already tracked remain unchanged. Newly downloaded data, clinical extracts and model inputs must stay untracked until authorization, provenance, privacy and license checks are complete. Do not copy raw clinical data into the synthetic fixture directories. The two large cohort directories include both batches and a complete export; do not concatenate both and double-count rows. Their names and row counts do not establish clinical validity.

## Commands (from repository root)

- `python data/scripts/validate_layout.py` — offline Git-index metadata/provenance check; no patient rows or checkpoint bytes are read.
- `python data/scripts/generate_sample_data.py` — regenerate small synthetic samples; overwrites tracked fixture files, so only run intentionally and review the catalog change.
- `python data/scripts/generate_research_inspired.py` — generate synthetic research-inspired examples (not a clinical dataset downloader).
- `python scripts/data/generate_100k_patients.py` — regenerate both large synthetic cohorts; overwrites those snapshots.
- `python data/scripts/visualize_data.py` — write sample plots to ignored `data/local/visualizations/`.
- [Open research datasets](OPEN_DATASETS.md) — review terms before acquisition.
- `python data/scripts/collect_real_clinical_data.py` — **legacy mixed collection**; cognitive records are generated and MRI can include downloaded or generated material. Default output is ignored `data/local/collection/`. Do not run without reviewing acquisition terms and output provenance.

Training/validation scripts that previously expected the untracked cognitive collection now default to `data/local/collection/csv/real_cognitive_data_complete.csv` (not present by default). No generated fixture is silently substituted as a real clinical cohort. The legacy training CLI rejects activation for default/local collection and known generated inputs, and defaults experimental model outputs to ignored `models/local/real_data_trained/`. See [model inventory](../models/README.md).

## Small synthetic sample dataset (original documentation)

## 📈 Dataset Statistics

- **Total Samples**: 100
- **Normal Controls**: 70 (70%)
- **Alzheimer's Patients**: 20 (20%)
- **Parkinson's Patients**: 10 (10%)

## 🔬 Data Features

### Demographics
- Patient ID
- Age (40-95 years)
- Gender (Male/Female)
- Education Years (5-25 years)
- Visit Date

### Cognitive Scores
- **MMSE** (Mini-Mental State Examination): 0-30
- **MoCA** (Montreal Cognitive Assessment): 0-30
- Memory Score: 0-100
- Attention Score: 0-100
- Executive Function Score: 0-100

### Biomarkers
- **Amyloid-beta**: 100-1000 pg/mL
- **Tau Protein**: 50-800 pg/mL
- **Dopamine Level**: 10-150 ng/mL

### Genetic Markers
- **APOE ε4 Status**: 0 (negative) or 1 (positive)

### MRI Features
- **Hippocampal Volume**: 1500-5000 mm³
- **Cortical Thickness**: 1.5-3.0 mm
- **Ventricular Volume**: 10000-70000 mm³
- **White Matter Hyperintensities**: Gamma distribution
- **Total Brain Volume**: ~1,100,000 mm³

## 📊 Sample Data Preview

| patient_id | age | gender | diagnosis  | mmse_score | moca_score |
|------------|-----|--------|------------|------------|------------|
| PT_0001    | 50  | Male   | Normal     | 27.0       | 26.8       |
| PT_0071    | 75  | Female | Alzheimer  | 20.5       | 18.2       |
| PT_0091    | 70  | Male   | Parkinson  | 26.0       | 22.0       |

## 🖼️ Sample MRI Images

The `synthetic/samples/images/` folder contains 10 sample synthetic MRI images:
- 5 Normal controls
- 3 Alzheimer's patients
- 2 Parkinson's patients

**Format**: NumPy arrays (.npy files, 64x64 pixels)

**Disease-specific patterns**:
- **Alzheimer's**: Simulated hippocampal atrophy (reduced intensity in hippocampal region)
- **Parkinson's**: Simulated substantia nigra changes (increased intensity)

## 🚀 Regenerating Data

To regenerate the sample data:

```bash
python data/scripts/generate_sample_data.py
```

This will create:
- 100 patient records
- 6 CSV files
- 10 sample MRI images

## 📖 Usage in Application

### Loading Complete Dataset

```python
import pandas as pd

# Load complete dataset
df = pd.read_csv('data/synthetic/samples/csv/sample_dataset_complete.csv')

print(f"Total samples: {len(df)}")
print(df['diagnosis'].value_counts())
```

### Loading MRI Images

```python
import numpy as np

# Load sample MRI image
image = np.load('data/synthetic/samples/images/PT_0001_Normal.npy')

print(f"Image shape: {image.shape}")
print(f"Value range: {image.min()} - {image.max()}")
```

### Training AI Models

```python
from sklearn.model_selection import train_test_split

# Prepare features and labels
X = df.drop(['patient_id', 'diagnosis', 'label'], axis=1)
y = df['label']

# Split data
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

print(f"Training samples: {len(X_train)}")
print(f"Testing samples: {len(X_test)}")
```

## ⚙️ Data Generation Parameters

The synthetic data is generated using statistical distributions that approximate real medical data patterns:

### Normal Controls
- Age: μ=45, σ=10
- MMSE: μ=29, σ=1
- Hippocampal Volume: μ=4000, σ=300
- APOE ε4: 20% positive

### Alzheimer's Patients
- Age: μ=75, σ=8
- MMSE: μ=20, σ=4 (impaired)
- Hippocampal Volume: μ=2500, σ=500 (atrophy)
- APOE ε4: 70% positive (high risk)

### Parkinson's Patients
- Age: μ=70, σ=10
- MMSE: μ=26, σ=2 (mild impairment)
- Dopamine: μ=50, σ=30 (reduced)
- APOE ε4: 30% positive

## 🔒 Privacy & Ethics

The small sample dataset is documented as generated. That statement does not apply to the raw research area or newly collected data and is not a legal compliance certification. Never commit clinical records, direct identifiers, private exports or credentials.

## 📚 References

For real medical data collection and usage, please refer to:
- [ADNI](https://adni.loni.usc.edu/) - Alzheimer's Disease Neuroimaging Initiative
- [PPMI](https://www.ppmi-info.org/) - Parkinson's Progression Markers Initiative
- [OASIS](https://www.oasis-brains.org/) - Open Access Series of Imaging Studies

## ⚠️ Disclaimer

This synthetic data is for **demonstration and testing purposes only**. Do not use this data for:
- Actual medical research
- Clinical decision making
- Model validation in production
- Publication of results

For production use, collect real data with proper:
- Ethics committee approval
- Patient consent
- Data privacy compliance
- Clinical validation

---

**Generated**: November 2024  
**Format**: CSV + NumPy arrays  
**Purpose**: Development & Testing  
**Status**: Sample Data ✅

