# Project automation

Run commands from the repository root unless a script documents a different working directory. Many scripts now resolve the repository root relative to their own location.

| Directory | Purpose |
| --- | --- |
| [setup/](setup/) | Docker-based installation for the legacy full stack |
| [startup/](startup/) | Local and Docker startup helpers |
| [database/](database/) | Administrative helpers |
| [data/](data/) | Synthetic data generation; review output paths and dataset provenance before use |
| [backup/](backup/) | Backup and retention tools |
| [security/](security/) | Dependency and Docker secret maintenance |
| [utilities/](utilities/) | ML dependency checks and patent drawing tools |
| [backend/scripts/](../backend/scripts/) | Backend-specific database, admin, training and service utilities |
| [manual security scripts](../tests/security/manual/) | Manual security checks for authorized test environments |

## Important distinctions

- `startup/start_dashboard_local.ps1` is the former root `start_dashboard_simple.ps1` (local legacy dashboard).
- `startup/start_dashboard_simple.ps1` is the former `scripts/start_dashboard_simple.ps1` (Docker). They are not interchangeable.
- The current checkout does not contain the legacy `frontend/` or `admin-dashboard/` projects. The full-stack launchers are retained but are not presently runnable. Use the independent [research dashboard](../neuro-dashboard-v2/README.md) for its documented local build.
- Some historical local PowerShell launchers stop Python/Node processes and contain development-only settings. Review before running; do not use them in production. No launch, credential creation, backup, security scan or data-generation command was executed as part of this reorganization.
- The scheduled backup paths `scripts/backup_postgres_scheduled.sh` and `scripts/backup_postgres_scheduled.ps1` remain compatibility entry points; new scheduling should reference the implementations under `backup/`.
- For the patent drawing tools, see the [export guide](utilities/README_EXPORT_SCRIPTS.md).

See the [repository relocation map](../docs/REPOSITORY_STRUCTURE.md) for old and new paths.
