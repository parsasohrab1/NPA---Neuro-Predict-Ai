# Monitoring configuration

Moved together from repository-root `monitoring/` to preserve the standalone Compose file's relative configuration mounts. Root Compose bind mounts now reference `infra/monitoring/`. Existing named volumes are not moved, renamed or migrated by this repository change. A duplicate `to` key in the older Alertmanager configuration was made explicit: the last/effective value is retained and the earlier value is commented for review; no notification was sent.

- `prometheus.yml`: core Compose scrape configuration.
- `prometheus-advanced.yml` and `alerts/`: standalone monitoring stack.
- `prometheus/` and `alertmanager/`: other existing monitoring configuration retained.
- `grafana/`, `logstash/`, `loki/` and `promtail/`: dashboards and logging configuration.
- `docker-compose.monitoring.yml`: standalone monitoring Compose configuration.

From the repository root, validate configuration (requires Docker Compose, does not start containers):

```bash
docker compose -f infra/monitoring/docker-compose.monitoring.yml config -q
```

Review connection and network requirements, credentials, existing running stacks and named volumes before any deployment. Do not start overlapping core and standalone monitoring stacks without resolving service/port conflicts.
