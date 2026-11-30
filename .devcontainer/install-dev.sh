#!/usr/bin/env bash
set -euo pipefail
python -m venv .workshop/venv
export PIP_CACHE_DIR="$PWD/.workshop/venv/cache"
.workshop/venv/bin/python -m pip install --disable-pip-version-check \
    -e . -e examples/tutorial pytest==8.4.2