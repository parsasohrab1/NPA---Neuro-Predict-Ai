#!/usr/bin/env bash
# Lightweight daily smoke for NeuroPredict-AI.
# Uses existing repo tooling; does not require Postgres for syntax/lint gates.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
echo "== NPA daily smoke =="
echo "ROOT=$ROOT"

fail=0

if command -v ruff >/dev/null 2>&1; then
  echo "-- ruff (backend/app) --"
  (cd backend && ruff check app) || fail=1
else
  echo "-- ruff not installed; skipping lint --"
fi

PYTHON_BIN="$(command -v python3 || command -v python || true)"
if [[ -z "${PYTHON_BIN}" ]]; then
  echo "ERROR: python3/python not found"
  exit 1
fi

if [[ -f backend/tests/test_smoke.py ]]; then
  echo "-- pytest smoke (may need deps) --"
  if (cd backend && "$PYTHON_BIN" -c "import pytest" 2>/dev/null); then
    # Prefer isolated collection/smoke; continue if env lacks DB services
    set +e
    (cd backend && PYTHONPATH=. "$PYTHON_BIN" -m pytest tests/test_smoke.py -q --no-cov)
    rc=$?
    set -e
    if [[ $rc -ne 0 ]]; then
      echo "pytest smoke returned $rc (recorded; workflow may run with services)"
      # Do not hard-fail local basic mode without services
      if [[ "${DAILY_WATCH_STRICT:-0}" == "1" ]]; then
        fail=1
      fi
    fi
  else
    echo "pytest not available; skipping"
  fi
fi

if [[ -f frontend/package.json ]]; then
  echo "-- frontend typecheck/build probe --"
  if [[ -d frontend/node_modules ]] && command -v npm >/dev/null 2>&1; then
    (cd frontend && npm run -s build --if-present) || fail=1
  else
    echo "frontend node_modules missing; skipping build (CI installs)"
  fi
fi

echo "-- python compileall backend/app --"
"$PYTHON_BIN" -m compileall -q backend/app || fail=1

echo "smoke_checks exit=$fail"
exit "$fail"
