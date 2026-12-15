# Synthetic patient records

`synthetic_patients_5000.csv` contains 5,000 entirely generated records: 3,000 Normal, 1,000 Alzheimer and 1,000 Parkinson. The fields include demographics, visit dates, cognitive scores, biomarkers and MRI measurements. All records have `data_source=Synthetic` and reserved example.invalid email addresses.

Generate another dataset from the repository root:

```bash
python data/generate_extended_synthetic.py --count 10000 --seed 123 --output data/synthetic/synthetic_patients_10000.csv
```

The default command reproduces the checked-in CSV using seed 42. Each seed determines the ID prefix. Use distinct seeds when combining datasets.

These distributions are illustrative and intended for software testing and demos. They cannot establish clinical validity. For experiments, exclude diagnosis, label and identifying fields from model inputs.
