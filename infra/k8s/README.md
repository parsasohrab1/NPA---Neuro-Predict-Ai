# Current Kubernetes profile

This is the existing manifest set referenced by `.github/workflows/cd-prod.yml` and `.github/workflows/deploy-production.yml`. It remains in place so production workflow manifest paths do not change. The former repository-root `k8s/` directory is retained under [legacy/](legacy/README.md), **not merged** into this profile.

| Configuration | Current profile | Legacy profile |
| --- | --- | --- |
| Application namespace | `neuropredict` | `neuropredict-ai` |
| Backend service | `backend` | `neuropredict-backend` |
| PostgreSQL service | `postgres` | `neuropredict-postgres` |
| Backend selector | `app=neuropredict, tier=backend` | `app=neuropredict-backend` |
| Frontend/admin manifests | Present (source projects absent) | No standalone deployment manifests |
| Storage and network policies | Dedicated manifest files | External resources required |

HPA and PodDisruptionBudget resources already exist for the current backend. Legacy PDBs use legacy selectors and have not been mixed into current manifests. Both profiles' existing manifests are preserved byte-for-byte, including their secret **templates**; do not apply placeholder credentials.

## Offline check

```bash
bash infra/k8s/deploy.sh plan
DRY_RUN=true bash infra/k8s/deploy.sh deploy
```

Both commands are informational and neither contacts a Kubernetes cluster. They do not prove a successful rollout.

The current manifests hard-code `neuropredict` and `neuropredict-monitoring`; an independently validated overlay is required for a different namespace. The helper resolves its manifest directory relative to its own location. The manual CD workflow rejects a namespace input that does not match the fixed current manifests before kubeconfig or deployment operations.

The optional Prometheus Helm values file is not tracked. A reviewed `PROMETHEUS_VALUES_FILE` (absolute path or relative to this directory) must be supplied before the helper can install that monitoring chart; otherwise it explicitly skips Helm monitoring. Monitoring ingress services need checking against the installed release.

Before any actual deployment, review cluster context, credentials, image availability, database migrations, ingress, storage and required external resources. No deployment was executed for this reorganization.
