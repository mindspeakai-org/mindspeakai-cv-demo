#!/bin/sh
# Start the backend and dashboard together. Ctrl+C stops both.
cd "$(dirname "$0")" || exit 1
trap 'trap - INT TERM EXIT; kill 0' INT TERM EXIT

(cd backend && exec uv run uvicorn demo_api.app:create_app --factory --host 127.0.0.1 --port 8000) &
(cd frontend && pnpm install --silent && exec pnpm dev) &
wait
