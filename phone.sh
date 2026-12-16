#!/bin/sh
# Use the dashboard from a phone on the same Wi-Fi. Stop dev.sh first: they share the same data.
set -e
cd "$(dirname "$0")"

(cd frontend && pnpm install --silent && PHONE_BUILD=1 NEXT_PUBLIC_API_URL=/api pnpm build)
cd backend
exec uv run python -m demo_api.phone --web ../frontend/out
