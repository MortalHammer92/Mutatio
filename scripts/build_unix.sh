#!/usr/bin/env bash
# Fabrique l'appli sur macOS (.dmg) ou Linux (.tar.gz). Prérequis : Python 3.10+.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements-dev.txt
[ -x outils/typst ] || bash scripts/telecharger_outils.sh
python -m pytest -q
python scripts/construire.py
echo "Terminé ! Regarde dans le dossier dist/"
