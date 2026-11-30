#!/usr/bin/env bash
# Check the Recitation 6 SQL references and starters against expected.json in SQLite.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if python3 -I "$ROOT/tools/site_src/verify_week6.py"; then
    echo 'ALL WEEK 6 SQL CHECKS PASSED'
else
    exit 1
fi
