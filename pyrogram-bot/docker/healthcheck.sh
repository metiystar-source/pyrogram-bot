#!/bin/bash
# ============================================
# healthcheck.sh
# ============================================
# Health check script for Docker containers.
#
# Performs a deep health check by calling the bot's
# /health/ready endpoint. Returns 0 (healthy) or 1 (unhealthy).
#
# Used by:
#   - Docker HEALTHCHECK directive
#   - Railway health check
#   - Kubernetes readiness probe
# ============================================

HEALTH_PORT=${HEALTH_CHECK_PORT:-8080}
HEALTH_URL="http://localhost:${HEALTH_PORT}/health/ready"
TIMEOUT=${HEALTH_CHECK_TIMEOUT:-5}

# Try to connect to the health check endpoint
response=$(curl -sf -o /dev/null -w "%{http_code}" --max-time "$TIMEOUT" "$HEALTH_URL" 2>/dev/null)

if [ "$response" = "200" ]; then
    echo "✅ Healthy (HTTP 200)"
    exit 0
elif [ "$response" = "503" ]; then
    echo "⚠️  Not ready (HTTP 503)"
    exit 1
elif [ -z "$response" ]; then
    echo "❌ No response (timeout or connection refused)"
    exit 1
else
    echo "❌ Unhealthy (HTTP $response)"
    exit 1
fi
