# Archived root Alembic scaffold

This is the former repository-root `alembic.ini` and `alembic/` scaffold. It contained no tracked migration revisions and imported database metadata differently from the backend configuration.

The files here use inert `.txt` extensions; they are retained for historical review only, not for execution. The archived database URL was removed rather than copying the old hard-coded connection value into a new file. The original source is available through Git history.

The only active migration configuration is now [backend/alembic.ini](../../../backend/alembic.ini), with its [migration guide](../../../backend/alembic/README.md).
