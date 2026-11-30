#!/usr/bin/env bash
set -euo pipefail
exec .workshop/venv/bin/python -m flask --app flaskr "$@"
