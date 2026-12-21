#!/usr/bin/env bash
# One-command reproducible evaluation for maturity level 5 evidence (public data only).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
pip3 -q install -r requirements.txt
python3 eval/run_public_eval.py
python3 -m pytest -q tests/
echo "Wrote results/results.json and figures under research/figures/"