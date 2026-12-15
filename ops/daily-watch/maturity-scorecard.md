# NeuroPredict-AI — Maturity Scorecard

> Updated by `ops/daily-watch/run_daily_watch.py`. Manual edits allowed; the job refreshes the **Last automated run** block.

| Field | Value |
|-------|-------|
| TRL (current) | **3–4** |
| Clinical use | **NOT allowed** — research / medical education only |
| Market readiness | Not clinical until FDA/CE/IFDA + validation |
| Model registry | Empty / random initialization (see STATUS.md) |
| Test coverage (reported) | ~30% (STATUS.md) |

## Criteria checklist

| ID | Criterion | Status | Evidence |
|----|-----------|--------|----------|
| M1 | Backend/frontend/docker runnable | met | STATUS.md, docker-compose |
| M2 | Auth/RBAC/audit | met | backend app |
| M3 | Trained non-random weights in registry | **not met** | models/registry |
| M4 | External cohort validation (AUC gates) | **not met** | docs/TRL5_READINESS.md |
| M5 | IRB/DUA complete | in progress | docs/IRB_* |
| M6 | Test suite ≥70% meaningful coverage | **not met** | STATUS ~30% |
| M7 | PACS/EHR production integration | **not met** | roadmap |
| M8 | Regulatory submission package started | **not met** | docs/FDA_* guides only |
| M9 | Research pilot with ethics approval | **not met** | no public pilot claimed |
| M10 | Explicit research-only labeling in product UI | to verify | founder |

## Next actions (priority)

1. Train and register real model weights; fail closed if registry empty in non-research modes.
2. Raise automated test coverage; keep smoke green in CI.
3. Complete IRB/DUA and obtain ADNI/PPMI (or equivalent) access.
4. Run external validation against TRL5_READINESS.md gates.
5. Keep all GTM materials with regulatory disclaimer (no clinical accuracy claims).

## Last automated run

- UTC: `2026-12-15T08:06:50Z`
- Smoke exit: `0`
- Competitor/tech watch completed: `True`
- TRL claim unchanged: **3–4** (clinical use still forbidden)
