# Data readiness audit

Preliminary repository inventory, not verified patient counts or clinical evidence.

| Source | Reported scope | Allowed role pending verification |
|---|---|---|
| Generated synthetic CSV | 50,000 records | Engineering tests only |
| Generated real-based CSV | 50,000 records | Engineering tests only; not independent real patients |
| Mendeley 3r8hw8wmmk.1 | 6,400 images | Research only; verify subject IDs and source overlap before splitting |
| OpenNeuro ds004471 | 40 subjects | Research; verify labels and subject-level grouping |
| OpenNeuro ds005892 | 2.4 GB reported | Research; verify cohort and endpoint |
| Firoozgar kcjt4v658x.2 | 26 subjects | Candidate locked external cohort; no training or threshold tuning |

Batch CSVs and complete CSVs overlap by design. Do not concatenate them. The 100k summary is not a verified row count. Never commit identifiable records or restricted images.

Checkpoint found: `models/laboratory/trl4_breadboard.pth` (250951 bytes). Provenance, architecture compatibility, preprocessing, checksum and metrics remain unverified. Do not deploy it on clinical patients.

## Required before training
- Confirm dataset versions, licenses, consent/ethics and de-identification.
- Establish subject IDs, source overlap, diagnosis definitions and index dates.
- Separate synthetic from real evaluation; split by subject and site as appropriate.
- Fit preprocessing and model on training only; tune thresholds on validation only.
- Lock independent test data; report discrimination, calibration and uncertainty.
- Verify CI and API compatibility with undefined metrics.

No clinical validation or TRL advancement is claimed.
