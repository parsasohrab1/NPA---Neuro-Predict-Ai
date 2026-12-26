# Infrastructure

All tracked deployment and observability configuration is organized here. The repository-root `docker-compose.yml` and `docker-compose.prod.yml` remain at their existing paths because other setup scripts and CI jobs use them.

| Directory | Purpose |
| --- | --- |
| [k8s/](k8s/README.md) | Current Kubernetes manifest profile used by the existing CD workflows |
| [k8s/legacy/](k8s/legacy/README.md) | Older, incompatible Kubernetes profile retained for reference |
| [monitoring/](monitoring/README.md) | Compose-based Prometheus/Grafana/Alertmanager, logging and observability configuration |
| [nginx/](nginx/README.md) | Reverse proxy configuration |
| [terraform/](terraform/README.md) | Infrastructure-as-code for the backup bucket |
| [scripts/](scripts/) | Offline layout checks |

## Validation without deployment

Run from the repository root:

```bash
python -m pip install -r infra/requirements-validation.txt
python infra/scripts/validate_layout.py
bash -n infra/k8s/deploy.sh
bash infra/k8s/deploy.sh plan
```

These checks parse local configuration, verify selected file references and compare Kubernetes resource identities. They are not Kubernetes schema/admission validation, a Terraform plan, an Nginx configuration test, or a full Docker/clinical application test. The existing CI infrastructure validation also checks Compose configuration where Docker is available.

**Do not apply both Kubernetes profiles.** Their namespaces, selectors, service names, images and hosts differ. The existing full-stack configuration also references frontend/admin-dashboard projects that are absent from this checkout, so no successful deployment is claimed.

See [the relocation map](../docs/REPOSITORY_STRUCTURE.md) for previous paths.
