#!/bin/sh
# Use the dashboard from a phone on the same Wi-Fi. Stop start.sh first: they share the same data.
# Run it as ./start.sh --phone, which also installs and checks what it needs.
set -e
cd "$(dirname "$0")"

echo "Building the dashboard for the phone, which takes about a minute…"
(cd frontend && NEXT_TELEMETRY_DISABLED=1 PHONE_BUILD=1 NEXT_PUBLIC_API_URL=/api \
  node_modules/.bin/next build >/dev/null)
cd backend
exec .venv/bin/python -m demo_api.phone --web ../frontend/out "$@"
