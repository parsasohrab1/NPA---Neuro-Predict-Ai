# Nginx

The existing reverse-proxy configuration moved from `nginx/nginx.conf` to `infra/nginx/nginx.conf`. Its container-side paths and upstream configuration are intentionally unchanged. Review those upstreams against actual service availability before starting Nginx.

If the deployment uses external TLS certificates, provision them securely at the configured deployment mount paths. The documentation's repository-local example directory is now `infra/nginx/ssl/`; do not commit private keys. No live proxy was changed or tested.
