# Compatibility entry point for existing scheduled tasks.
# New path: scripts/backup/backup_postgres_scheduled.ps1
& (Join-Path $PSScriptRoot "backup\backup_postgres_scheduled.ps1") @args
