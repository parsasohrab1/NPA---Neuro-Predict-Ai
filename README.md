# NeuroPredict AI

NeuroPredict AI (NPA) is a research-oriented project for supporting Alzheimer's and Parkinson's disease risk assessment, multimodal data analysis and explainable AI. It is not a standalone diagnostic system.

## Repository guide

| Path | Purpose |
| --- | --- |
| [backend/](backend/) | FastAPI application, database models, services, migrations and Python tests |
| [neuro-dashboard-v2/](neuro-dashboard-v2/) | Standalone research dashboard; see its [README](neuro-dashboard-v2/README.md) for build, test and deployment commands; [offline HTML](neuro-dashboard-v2/dist/neuropredict-dashboard.html) |
| [models/](models/README.md) | Model registry, laboratory checkpoints and validation evidence |
| [data/](data/README.md) | Provenance, synthetic samples, raw research metadata and preparation utilities |
| [docs/](docs/README.md) | Technical, clinical, regulatory, patent and user documentation |
| [infra/](infra/README.md) | Infrastructure manifests and provisioning |
| [scripts/](scripts/README.md) | Project automation |
| [tests/](tests/) | End-to-end tests |

## Getting started

- [Installation](docs/user-guides/INSTALLATION.md)
- [Developer guide](docs/development/DEVELOPER_GUIDE.md)
- [Getting started](docs/user-guides/GETTING_STARTED.md)
- [Dashboard usage guide](docs/user-guides/DASHBOARD_USAGE_GUIDE.md)
- [راهنمای جامع فارسی](docs/user-guides/README_فایل_جامع.md)

The current standalone dashboard is a research demonstration using synthetic cohort records plus separately documented voice and MRI examples. It does not contain a clinically validated prediction model. The existing Compose and CI configurations still refer to the absent `frontend/` and `admin-dashboard/` directories; do not assume the full stack is deployable until these references are reconciled.

## Design and requirements

- [System architecture](docs/architecture/ARCHITECTURE.md)
- [Software requirements specification](docs/requirements/SRS.md)
- [Original root README / detailed SRS](docs/requirements/ORIGINAL_README_SRS.md)
- [Architecture decision records](docs/ADR/index-fa.md)
- [Database migration guide](backend/alembic/README.md)
- [Security policy](SECURITY.md)

See the [documentation index](docs/README.md) for the full organization. Do not commit identifiable medical data, credentials, backups or private exports.
