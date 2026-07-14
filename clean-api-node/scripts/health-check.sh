#!/bin/bash
# Health check script for Docker and Railway
# Usage: ./scripts/health-check.sh [host] [port]

HOST="${1:-localhost}"
PORT="${2:-3000}"
HEALTH_PATH="${HEALTH_CHECK_PATH:-/health}"
MAX_RETRIES=30
RETRY_INTERVAL=2

echo "🏥 Checking health at http://${HOST}:${PORT}${HEALTH_PATH}..."

for i in $(seq 1 ${MAX_RETRIES}); do
  if curl -sf "http://${HOST}:${PORT}${HEALTH_PATH}" > /dev/null 2>&1; then
    echo "✅ Service is healthy (attempt ${i}/${MAX_RETRIES})"
    exit 0
  fi
  echo "⏳ Waiting for service... (attempt ${i}/${MAX_RETRIES})"
  sleep ${RETRY_INTERVAL}
done

echo "❌ Service failed to become healthy after ${MAX_RETRIES} attempts"
exit 1
