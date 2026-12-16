#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
export PYTHONIOENCODING=utf-8
if [[ -x .venv/Scripts/python.exe ]]; then
  PY=.venv/Scripts/python.exe
elif [[ -x .venv/bin/python ]]; then
  PY=.venv/bin/python
else
  command -v uv >/dev/null || { printf 'Instala uv para preparar el entorno Python.\n'; exit 1; }
  uv sync --no-dev --python 3.13
  if [[ -x .venv/Scripts/python.exe ]]; then PY=.venv/Scripts/python.exe; else PY=.venv/bin/python; fi
fi
if ! "$PY" -c 'import requests, bs4, pypdf'; then uv sync --no-dev --python 3.13; fi
if [[ $# -eq 0 ]]; then set -- web; fi
exec "$PY" -m cazador "$@"
