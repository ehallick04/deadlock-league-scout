#!/bin/bash
# Run through .venv, not anaconda (its pyarrow/numpy combo breaks streamlit tables).
set -eu
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "No .venv here. Create one:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

exec .venv/bin/python -m streamlit run app.py "$@"
