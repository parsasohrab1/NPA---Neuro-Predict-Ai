# Model artifacts and validation evidence

This directory already has separate registry, laboratory and validation areas. Keep those stable paths: the backend training and TRL scripts and historical evidence refer to them.

| Path | Role |
| --- | --- |
| `registry.json` | Model registry; at the phase 6 base commit it has no activated production model |
| `laboratory/trl4_breadboard.pth` | Existing laboratory checkpoint (synthetic-controlled evidence only) |
| `laboratory/trl4_breadboard.preprocessing.json` | Existing laboratory preprocessing metadata |
| `laboratory/drift_state.json` | Existing laboratory drift reference snapshot |
| `validation/laboratory_trl4.json` | Historical laboratory validation record |
| `validation/real_parkinson_metadata_benchmark.json` | Existing metadata benchmark evidence |
| `validation/DATA_PROVENANCE.md` | Provenance and review requirements |
| `local/` | Ignored location recommended for new experimental checkpoints and state |

The model registry, checkpoint, preprocessing metadata, drift reference and both existing validation JSONs are preserved byte-for-byte, not re-trained or clinically validated. The source path in the historical laboratory evidence is deliberately unchanged; the [data catalog](../data/catalog.json) maps it to the exact relocated synthetic blob. Do not activate the laboratory checkpoint or interpret the metadata benchmark as clinical validation. No real patient data, private exports, unreviewed checkpoints or runtime drift state should be committed.
