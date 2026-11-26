#!/usr/bin/env bash
# Builds the app on macOS (.dmg) or Linux (.tar.gz). Requires Python 3.10+.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements-dev.txt
[ -x tools/typst ] || bash scripts/download_tools.sh
python -m pytest -q
python scripts/build.py
echo "Done! Look in the dist/ folder."
