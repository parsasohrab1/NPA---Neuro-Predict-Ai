# Evidence provenance and review

The existing laboratory validation record identifies its cohort as laboratory synthetic. Its source path was recorded before phase 6 and is retained unchanged for evidence integrity. Resolve that path using [the relocation catalog](../../data/catalog.json), which records the exact original blob identity.

The existing Parkinson metadata benchmark is separate evidence. It does not establish a validated multimodal clinical model, and the synthetic research-inspired CSVs are not external clinical cohorts. Preserve existing source metadata, licenses and dataset structure under `data/raw/`; consult [the data guide](../../data/README.md).

Before training on or evaluating against an external cohort, record the source and release, permitted purpose, consent and ethics review where applicable, privacy review, reproducible acquisition/checksums, participant-level partitions, eligibility/label definitions and model version. Store restricted data only in the approved local environment and report aggregate, reviewed results. No new cohort approval, download, external evaluation or clinical validation is represented by this document.
