#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1
if [[ -x .venv/bin/python ]]; then
  exec .venv/bin/python build.py "$@"
elif [[ -x .venv/Scripts/python.exe ]]; then
  exec .venv/Scripts/python.exe build.py "$@"
else
  exec python build.py "$@"
fi
