# ============================================
# Pyrogram Bot — Production Dockerfile
# ============================================
# Multi-stage build for minimal image size
# with health check, non-root user, and auto-restart
# ============================================

# ============================================
# Stage 1: Build dependencies
# ============================================
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpq-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ============================================
# Stage 2: Runtime image
# ============================================
FROM python:3.12-slim

WORKDIR /app

# Install runtime dependencies
# - libpq5: PostgreSQL client library (for asyncpg)
# - ffmpeg: Media processing
# - curl: Health checks
# - tini: Proper PID 1 signal handling
# - redis-tools: Redis health checks
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    ffmpeg \
    curl \
    tini \
    redis-tools \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy installed Python packages from builder stage
COPY --from=builder /install /usr/local

# Copy application code
COPY --chown=1000:1000 . .

# Copy and make scripts executable
COPY --chown=1000:1000 docker/entrypoint.sh /app/entrypoint.sh
COPY --chown=1000:1000 docker/healthcheck.sh /app/healthcheck.sh
RUN chmod +x /app/entrypoint.sh /app/healthcheck.sh

# Create non-root user for security
RUN groupadd -r botuser && useradd -r -g botuser -u 1000 -m -d /home/botuser botuser

# Create directories with proper permissions
RUN mkdir -p /app/logs /app/tmp && chown -R botuser:botuser /app

# Switch to non-root user
USER botuser

# Environment variables (can be overridden)
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app \
    HEALTH_CHECK_PORT=8080 \
    ENVIRONMENT=production

# Expose health check port
EXPOSE 8080

# Health check (every 30s, 10s timeout, 40s start period, 3 retries)
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD /app/healthcheck.sh || exit 1

# Use tini as PID 1 for proper signal handling (graceful shutdown)
# Entrypoint waits for dependencies, then starts the bot
ENTRYPOINT ["/sbin/tini", "--"]
CMD ["/app/entrypoint.sh"]
