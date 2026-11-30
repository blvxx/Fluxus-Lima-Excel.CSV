#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [[ ! -x ".venv/bin/python" ]]; then
  python3 -m venv .venv
fi

".venv/bin/python" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)"
if [[ ! -x ".venv/bin/fluxus-lima" ]]; then
  ".venv/bin/python" -m pip install .
fi

exec ".venv/bin/fluxus-lima" gui "$@"
