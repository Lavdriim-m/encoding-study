#!/usr/bin/env bash
# Runs the whole experiment: prepare clips -> encode + measure -> analyse.
# Safe to stop (Ctrl+C) and restart: finished work is skipped.
set -euo pipefail
cd "$(dirname "$0")"
PY=./.venv/bin/python
[ -x "$PY" ] || { echo "Run ./setup.sh first."; exit 1; }

# keep the Mac awake while this runs
caffeinate -dimsu -w $$ &

$PY step1_prepare_clips.py
$PY step2_run_encodes.py "$@"
$PY step3_analyze.py
