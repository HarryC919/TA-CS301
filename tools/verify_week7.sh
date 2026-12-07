#!/usr/bin/env bash
# Check the Recitation 7 references and starters against expected.json and schedules.json in SQLite.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if python3 -I "$ROOT/tools/site_src/verify_week7.py"; then
  echo 'ALL WEEK 7 CHECKS PASSED'
else
  exit 1
fi
