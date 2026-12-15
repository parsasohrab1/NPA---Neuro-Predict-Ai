# Licensed UCI research datasets

The manifest records UCI source URLs, citations, CC BY 4.0 terms and archive
SHA-256 hashes. Preserve attribution when sharing adaptations and indicate changes.

Download and verify with Python and pandas:

    python3 data/external/uci/loaders.py --download

The original ZIPs are included with attribution. Keep the manifest and this README with any redistributed copies. The loader keeps
subject identifiers separate from model features. Split repeated recordings by
subject. DARWIN is handwriting data, Parkinsons is voice classification, and
Telemonitoring is voice-based UPDRS regression in people with Parkinson disease.
The datasets are not matched across participants and are not MRI datasets.
Do not concatenate them into the 50-feature clinical model or claim clinical
validation from these datasets. Use task-specific models and independent cohorts.

The Parkinsons classification archive has 32 distinct subject codes in its
recording names. UCI describes 31 participants. Preserve this discrepancy in
any study report and check grouping before evaluation.
