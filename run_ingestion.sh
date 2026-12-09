#!/bin/sh
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$ROOT"
. .venv/bin/activate
exec python -m app.services.ingestion_pipeline

