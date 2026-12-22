#!/bin/sh
# For working on the code: like start.sh, but changes show as they are made.
set -eu
export NEXT_TELEMETRY_DISABLED=1
cd "$(dirname "$0")"
case "${1:-}" in
  ""|--check) ;;
  *) echo "Usage: ./dev.sh [--check]" >&2; exit 2 ;;
esac
(cd backend && uv sync --frozen)
(cd frontend && npm_config_update_notifier=false pnpm install --frozen-lockfile)
exec backend/.venv/bin/python dev.py "$@"
