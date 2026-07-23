#!/bin/bash
# ============================================
# entrypoint.sh
# ============================================
# Entrypoint script for the Pyrogram Bot Docker container.
#
# Responsibilities:
# 1. Wait for PostgreSQL to be ready
# 2. Wait for Redis to be ready (if enabled)
# 3. Run database migrations (in production)
# 4. Start the bot
#
# ============================================

set -e  # Exit on any error

echo "========================================"
echo "  🤖 Pyrogram Bot Container Starting..."
echo "========================================"
echo ""

# ============================================
# Configuration
# ============================================
WAIT_TIMEOUT=${WAIT_TIMEOUT:-30}
HEALTH_CHECK_PORT=${HEALTH_CHECK_PORT:-8080}

# ============================================
# Helper: Wait for a service
# ============================================
wait_for_service() {
    local name="$1"
    local check_cmd="$2"
    local timeout="${3:-$WAIT_TIMEOUT}"

    echo "⏳ Waiting for $name..."

    local elapsed=0
    while ! eval "$check_cmd" 2>/dev/null; do
        if [ "$elapsed" -ge "$timeout" ]; then
            echo "❌ $name not ready after ${timeout}s"
            return 1
        fi
        echo "  ...waiting for $name (${elapsed}/${timeout}s)"
        sleep 2
        elapsed=$((elapsed + 2))
    done

    echo "✅ $name is ready"
    return 0
}

# ============================================
# Step 1: Wait for PostgreSQL
# ============================================
if [ -n "$DATABASE_URL" ]; then
    # Parse DATABASE_URL to extract host and port
    PG_HOST=$(echo "$DATABASE_URL" | sed -n 's/.*@\([^:]*\).*/\1/p')
    PG_PORT=$(echo "$DATABASE_URL" | sed -n 's/.*:\([0-9]*\)\/.*/\1/p')

    if [ -z "$PG_PORT" ]; then
        PG_PORT=5432
    fi

    echo "📊 PostgreSQL: $PG_HOST:$PG_PORT"

    wait_for_service "PostgreSQL" \
        "pg_isready -h $PG_HOST -p $PG_PORT" \
        "$WAIT_TIMEOUT" || exit 1
fi

# ============================================
# Step 2: Wait for Redis (if enabled)
# ============================================
if [ "$REDIS_ENABLED" = "true" ] && [ -n "$REDIS_URL" ]; then
    REDIS_HOST=$(echo "$REDIS_URL" | sed -n 's|redis://\([^:]*\).*|\1|p')
    REDIS_PORT=$(echo "$REDIS_URL" | sed -n 's|redis://[^:]*:\([0-9]*\).*|\1|p')

    if [ -z "$REDIS_PORT" ]; then
        REDIS_PORT=6379
    fi

    echo "🔴 Redis: $REDIS_HOST:$REDIS_PORT"

    wait_for_service "Redis" \
        "redis-cli -h $REDIS_HOST -p $REDIS_PORT ping 2>/dev/null | grep -q PONG" \
        "$WAIT_TIMEOUT" || {
            echo "⚠️  Redis not ready, continuing without it (will use in-memory cache)"
        }
fi

# ============================================
# Step 3: Run migrations (production only)
# ============================================
if [ "$ENVIRONMENT" = "production" ] && [ "$SKIP_MIGRATIONS" != "true" ]; then
    echo ""
    echo "📦 Running database migrations..."

    if [ -d "/app/migrations" ]; then
        cd /app
        python -m alembic upgrade head || {
            echo "⚠️  Migration failed, continuing anyway..."
        }
    else
        echo "⚠️  No migrations directory found, skipping..."
    fi
fi

# ============================================
# Step 4: Display configuration
# ============================================
echo ""
echo "========================================"
echo "  🚀 Starting Bot"
echo "========================================"
echo "  Environment: ${ENVIRONMENT:-development}"
echo "  Health Port: ${HEALTH_CHECK_PORT}"
echo "  Log Level: ${LOG_LEVEL:-INFO}"
echo "  Redis: ${REDIS_ENABLED:-false}"
echo "  FFmpeg: $(which ffmpeg 2>/dev/null || echo 'not found')"
echo "========================================"
echo ""

# ============================================
# Step 5: Start the bot
# ============================================
exec python -m bot.main
