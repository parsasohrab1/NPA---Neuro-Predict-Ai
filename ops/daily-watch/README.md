# Daily product watch — NeuroPredict-AI

Scheduled GitHub Action + local scripts that:

1. Run smoke / lint / compile checks (`smoke_checks.sh`)
2. Report dependency freshness & security (`pip list --outdated`, `pip-audit`, `npm outdated` / `npm audit` when available)
3. Watch competitors & tech feeds (public HTML + Atom; no API key)
4. Refresh `maturity-scorecard.md` (TRL **3–4**, clinical use forbidden)
5. Publish `ops/daily-watch/out/report.md` + `report.json` as a workflow artifact and upsert a single GitHub issue labeled `daily-watch`

## Local run (basic mode — no secrets)

```bash
# from repo root
bash ops/daily-watch/smoke_checks.sh
python3 ops/daily-watch/run_daily_watch.py
# optional faster:
python3 ops/daily-watch/run_daily_watch.py --skip-deps
```

Outputs land in `ops/daily-watch/out/` (gitignored).

## Workflow

`.github/workflows/daily-product-watch.yml`

- Cron: `30 5 * * *` (UTC) + `workflow_dispatch`
- Permissions: `contents: read`, `issues: write` (for the daily-watch issue)
- Basic mode needs **no repository secrets**

## Optional secrets

| Secret | Purpose |
|--------|---------|
| none required | Basic mode uses public HTTP + GitHub Actions token for issues/artifacts |
| `NPA_WATCH_WEBHOOK_URL` | If set, workflow POSTs a short summary JSON (optional future hook) |

Do **not** put clinical claims in webhook payloads. Always include the research-only disclaimer.

## Regulatory reminder

NeuroPredict-AI is **TRL 3–4**. Research / medical-education use only. Not for clinical diagnosis. No clinical accuracy is claimed until FDA/CE/Iran IFDA clearance and independent validation.
