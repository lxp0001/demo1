#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
PYTHON_COMMAND="${PYTHON:-python3}"
"$PYTHON_COMMAND" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)' \
  || { printf '需要 Python 3.12 或更高版本。\n' >&2; exit 1; }

exec "$PYTHON_COMMAND" backend/start_all.py
