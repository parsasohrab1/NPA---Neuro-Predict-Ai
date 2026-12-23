#!/usr/bin/env bash
# Compatibility entry point for existing cron jobs. New path: scripts/backup/backup_postgres_scheduled.sh
set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$SCRIPT_DIR/backup/backup_postgres_scheduled.sh" "$@"
