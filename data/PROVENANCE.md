# Dataset provenance

The existing `large_dataset/real/real_patients_complete.csv` contains 50,000
**synthetic** records. Its `Real-Based` label denotes generated examples from
`generate_100k_patients.py`. The generator calls the synthetic generator and
changes identifiers. The directory name does not establish real patient origin.

`real_data/csv/real_dataset_complete.csv` contains 100 records labeled
OASIS-Inspired, ADNI-Inspired and PPMI-Inspired. The accompanying
`real_data/data_sources_metadata.json` describes simulated data.

These files cannot establish clinical performance. Obtain authorized,
documented patient-level data and independent outcome labels before validation.
Verify source terms, ethics approval and subject-level splits before use.
