#!/bin/sh
# Start MindSpeakAI on this computer: installs and builds what's missing, checks it, and runs it.
#   ./start.sh           then open http://localhost:3000. Stop it with Ctrl+C.
#   ./start.sh --check   try it out on throwaway data, and stop
#   ./start.sh --phone   for a phone's own browser, instead of this computer's
set -eu
cd "$(dirname "$0")"
export NEXT_TELEMETRY_DISABLED=1 npm_config_update_notifier=false

fail() { printf '\n%s\n' "$1" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "$1 is not installed. $2, then run ./start.sh again."; }

mode="${1:-}"
case "$mode" in
  ""|--check|--phone) ;;
  *) fail "Usage: ./start.sh [--check | --phone [--address ADDRESS]]" ;;
esac
[ $# -eq 0 ] || shift

[ -f backend/pyproject.toml ] && [ -f frontend/package.json ] && [ -f pipeline/pyproject.toml ] ||
  fail "Parts of the program are missing. Run: git submodule update --init"
need uv "Install it with: curl -LsSf https://astral.sh/uv/install.sh | sh"
need node "Install Node.js 22 from https://nodejs.org"
need pnpm "Install it with: npm install -g pnpm"
node -e 'process.exit(process.versions.node.split(".")[0] >= 22 ? 0 : 1)' ||
  fail "Node.js $(node --version) is too old. Install version 22 or later from https://nodejs.org"

echo "Installing what's missing…"
(cd backend && uv sync --frozen --quiet) ||
  fail "The backend's packages could not be installed. The first time needs internet access."
(cd frontend && pnpm install --frozen-lockfile --silent) ||
  fail "The dashboard's packages could not be installed. The first time needs internet access."

echo "Checking this computer…"
(cd backend && .venv/bin/python -m demo_api.diagnostics --download) ||
  fail "Fix what is marked PROBLEM above, then run ./start.sh again. Your data has not been touched."

[ "$mode" != --phone ] || exec ./phone.sh "$@"
exec backend/.venv/bin/python dev.py --built $mode
