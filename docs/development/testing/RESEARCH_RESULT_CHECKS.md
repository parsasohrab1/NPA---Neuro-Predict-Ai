# Research result checks

Tested code revision `ab03ce7` on Linux with a two-CPU quota. The environment used Python 3.12.14, pytest 9.0.3, the backend requirements with CPU builds of Torch and torchvision, Node 24.22.3 and Chromium 156.0.8078.79. The API tests used synthetic records, ASGI transport and in-memory SQLite. The real-cohort [metadata evaluation](../../ai-ml/REAL_COHORT_BENCHMARK.md) ran separately.

## Outcomes

| Check | Result | Scope |
| --- | --- | --- |
| Full backend suite | 374 passed, 1 failed, 6 skipped | 54.66% statement coverage over app, below the 80% target |
| API end-to-end | 4 passed | Doctor and administrator workflows, error handling and concurrent users |
| Integration | 51 passed, 3 skipped | Patient reassignment, legacy output filtering, FHIR reads, EHR fixtures, HL7, PACS and streaming |
| API performance | 4 passed | Mock prediction latency, concurrent reads, general response time and bulk creation |
| Additional load and stress | 5 passed, 1 failed | Concurrent login missed the mean latency budget |
| Clinician browser | Passed at 390 and 1366 px | Mocked API, role checks, record selection, missing results, warning, logout and no horizontal overflow |
| Research dashboard | Passed | Portable build check, Node smoke tests and four automated checks, Chromium dashboard workflow |
| Static checks | Passed | Ruff on backend app, clinician JavaScript syntax and Git whitespace checks |

The backend rows overlap. Six tests were skipped overall. Three require Redis and three use the optional legacy FHIR builder, whose pinned fhir.resources 7.0.0 import is incompatible with Pydantic 2.12.5. The current FHIR read adapter ran successfully.

The 50-request login test averaged 1.94 seconds against a target below 1 second. A separate run without coverage also failed at 2.10 seconds. Password hashing and verification now run off the event loop. The load test includes rate-limited responses, so the mean is across attempts. No hashing cost or latency budget was reduced. The four performance checks do not measure clinical inference or hospital deployment capacity.

## Reproduction

Use a test-only SECRET_KEY of at least 32 characters, ENVIRONMENT=test, DATABASE_URL=sqlite+aiosqlite:// and DATABASE_URL_SYNC=sqlite://. Set OMP_NUM_THREADS, OPENBLAS_NUM_THREADS and MKL_NUM_THREADS to 1. Run from backend with dependencies installed.

```bash
python -m pytest -q -rsf -o log_cli=false --cov=app --cov-report=term --cov-report=json
python -m pytest -q -o log_cli=false --no-cov tests/test_load_testing.py::TestLoadTesting::test_concurrent_login_requests
ruff check app
```

Serve frontend/public on loopback port 3080 and run `CHROMIUM_PATH=/usr/bin/chromium python tests/clinical_browser.py` from the root with Python Playwright installed. For the dashboard, run `npm ci --ignore-scripts && npm run check && npm test` in neuro-dashboard-v2. Serve dist/neuropredict-dashboard.html as the index on loopback port 3001. Run tests/e2e/dashboard.spec.ts with Playwright using that base URL and the installed Chromium executable.

The historical auth, patient editing and prediction creation browser specs target a different UI and were not run. No live hospital systems or production database were contacted for validation. No clinical deployment is implied.
