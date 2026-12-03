#!/usr/bin/env bash
# Run from the Linux checkout. Python and tests always execute in the API container.
set -euo pipefail
cd "$(dirname "$0")/.."

days="${1:-2}"
if ! [[ "$days" =~ ^[1-9][0-9]*$ ]]; then
  echo "Usage: bash scripts/run_refit_direct_demo.sh [positive-days]" >&2
  exit 2
fi

echo "Checking the API container's Python"
docker compose exec -T api python -c 'import sys; print(sys.version); assert sys.version_info >= (3, 14)'
echo "Testing the direct REFIT importer"
docker compose exec -T api python -m pytest -q -x tests/test_import_refit_appliances.py
echo "Updating the demo device names and rooms"
docker compose exec -T api alembic upgrade head
echo "Importing $days days of measured REFIT appliance data"
docker compose exec -T api python -m scripts.import_refit_appliances --days "$days"
