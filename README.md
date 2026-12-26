# NeuroPredict AI

NeuroPredict AI (NPA) is a research-oriented project for supporting Alzheimer's and Parkinson's disease risk assessment, multimodal data analysis and explainable AI. **No model in this repository is clinically validated. Do not use the scores for diagnosis, triage or treatment.**

## Repository guide

| Path | Purpose |
| --- | --- |
| [backend/](backend/) | FastAPI application, database models, services, migrations and Python tests |
| [frontend/](frontend/README.md) | Read-only Persian clinician workspace for synthetic records |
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

The current standalone dashboard is a research demonstration using synthetic cohort records plus separately documented voice and MRI examples. It does not contain a clinically validated prediction model. Run `docker compose up -d dashboard` and open http://127.0.0.1:3000. The portable HTML is served read-only, with no API connection. Run `docker compose down` to stop it. For development, regenerate the bundle in `neuro-dashboard-v2` with `npm ci --ignore-scripts && npm run build && npm test`.

### Clinician review

With a provisioned development database and a synthetic doctor or administrator account, run `docker compose --profile clinical up --build -d clinician` from the repository root. Open http://127.0.0.1:3080. This optional [Persian workspace](frontend/README.md) lists assigned patients and stored results. Administrators can review all patients. The profile does not seed users or records. Each result includes a research warning. No model-based treatment or follow-up advice is provided.

The standalone dashboard on port 3000 has no API connection. The legacy administrator UI remains unavailable. Historical browser tests for editing patients and creating predictions do not describe the read-only workspace.

### Deployment

Check the production overlay together with its base using `docker compose -f docker-compose.yml -f docker-compose.prod.yml config -q`. This validates configuration only. Deployment requires external secrets, explicit DATABASE_URL and DATABASE_URL_SYNC, and independent infrastructure review.

## Research scope

The current evaluation target is Parkinson cohort membership versus controls. See the [internal benchmark and limitations](docs/ai-ml/REAL_COHORT_BENCHMARK.md) and [test results](docs/development/testing/RESEARCH_RESULT_CHECKS.md). The web API retains both historical disease outputs. The demographic baseline is evaluated separately and is not deployed.

## Design and requirements

- [System architecture](docs/architecture/ARCHITECTURE.md)
- [Software requirements specification](docs/requirements/SRS.md)
- [Original root README / detailed SRS](docs/requirements/ORIGINAL_README_SRS.md)
- [Architecture decision records](docs/ADR/index-fa.md)
- [Database migration guide](backend/alembic/README.md)
- [Security policy](SECURITY.md)

See the [documentation index](docs/README.md) for the full organization. Do not commit identifiable medical data, credentials, backups or private exports.

## License

[All rights reserved](LICENSE). Third-party licenses and dataset terms remain applicable.
