# Database migrations (canonical)

`backend/alembic.ini` and `backend/alembic/` are the sole active Alembic configuration and revision history. The former root scaffold had no tracked revisions and is [archived for reference](../../docs/archive/alembic-root/README.md).

## Inspect history without connecting to a database

From the repository root:

```bash
python backend/scripts/database/validate_migration_history.py
alembic -c backend/alembic.ini heads
alembic -c backend/alembic.ini history
```

The Python validator only parses configuration and revision source with the standard library. The Alembic commands require installed backend dependencies but normally do not execute the migration environment. From `backend/`, the equivalent Alembic commands are `alembic heads` and `alembic history`. The config resolves paths relative to its own directory.

## Existing revision graph

```text
add_performance_indexes
  └─ add_predictions_patient_created_idx
       └─ add_predictions_attention_scores
            ├─ add_predictions_clinical_explanation ─┐
            └─ add_vital_signs_001 ───────────────────┤
add_data_fusion_001 ──────────────────────────────────┴─ a0b5b1c54f4b
```

All seven existing migration scripts and their identifiers are unchanged. There are two roots and one merged head.

### Historical issues requiring a database-specific review

- The roots apply changes to existing application tables; the tracked history is **not** an initial schema for a blank database. In particular, it does not create `patients`, `medical_records` or `predictions`.
- The app's current `Base.metadata.create_all()` initialization is not equivalent to replaying or recording a versioned historical migration. It can already create objects that historical revisions would attempt to add.
- The [pinned Alembic 1.13.0 implementation](https://github.com/sqlalchemy/alembic/blob/rel_1_13_0/alembic/runtime/migration.py) uses a default `version_num` column length of 32. Two existing IDs exceed it: `add_predictions_patient_created_idx` (35) and `add_predictions_clinical_explanation` (36). Inspect the deployed version table and plan a compatible, reviewed schema change where needed; do not rename possibly applied revisions.
- Do not use `upgrade head`, `downgrade`, or `stamp head` to guess or force an unknown database state. Establish the base schema and applied revisions first.

The validator reports these existing issues as warnings by default; `--strict` makes warnings fail the check. It cannot inspect a deployed database.

## Database connection selection

For migration operations that need a target, configure valid application settings, including the required security settings, in `backend/.env` or the process environment. The URL is selected in this order:

1. `ALEMBIC_DATABASE_URL` (explicit process-environment override).
2. An explicitly configured `DATABASE_URL_SYNC` from the process environment or `backend/.env`.
3. An explicitly configured `DATABASE_URL` from the process environment or `backend/.env`; the project's async PostgreSQL or SQLite driver is converted to a synchronous migration driver.

There is no fallback to the default development database or a hard-coded URL in the INI file. Database credentials are not printed by the URL selector. Verify that the chosen URL and driver-specific connection options point to the intended database. The migration environment registers the ORM models without importing or starting the FastAPI application.

## Before running a migration on an existing database

1. Confirm the target database, authorize the change, secure a tested backup/restore procedure, and use an isolated staging copy.
2. Determine the actual current revision(s) and verify that the existing tables, columns and indexes match that history. Inspect the PostgreSQL `alembic_version.version_num` length if applicable. These are database-specific checks, not inferred from repository files.
3. Review all proposed DDL and data changes. Test the migration and any recovery path on the staging copy first.
4. Only after that review, apply the approved migration against the intended database using the canonical config.

For new revisions, use the backend template and short stable revision IDs (no more than 32 characters under the pinned default). Do not edit historical revision IDs or parent relationships to make the graph look simpler.

No migration, schema change, stamp, or real database connection was performed during this repository reorganization.
