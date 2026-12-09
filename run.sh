#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$ROOT"
. .venv/bin/activate
exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

