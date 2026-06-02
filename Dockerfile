# =============================================================================
# QuickCert Backend — Production Dockerfile
# =============================================================================
# Multi-stage build for a minimal, secure production image.
#
# Build:  docker build -t quickcert-backend .
# Run:    docker run -p 8000:8000 --env-file .env quickcert-backend
# =============================================================================

# ── Stage 1: Build dependencies ──────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build dependencies for compiled packages (bcrypt, psycopg2, etc.)
RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libpq-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt


# ── Stage 2: Production image ────────────────────────────────────────────────
FROM python:3.12-slim

# Security: run as non-root user
RUN groupadd -r quickcert && useradd -r -g quickcert -d /app -s /sbin/nologin quickcert

# Runtime dependency for psycopg2
RUN apt-get update && \
    apt-get install -y --no-install-recommends libpq5 && \
    rm -rf /var/lib/apt/lists/*

# Copy installed Python packages from builder
COPY --from=builder /install /usr/local

WORKDIR /app

# Copy application code
COPY . .

# Create directories for uploads and generated files
RUN mkdir -p uploads/templates uploads/elements generated && \
    chown -R quickcert:quickcert /app

# Pre-download allowed Google Fonts so they don't block requests at runtime
RUN python scripts/pre_download_fonts.py

# Switch to non-root user
USER quickcert

# Expose the API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run with Gunicorn + Uvicorn workers for production
# - Workers: 2 * CPU cores + 1 (configurable via WEB_CONCURRENCY env var)
# - Graceful timeout: 120s for bulk generation requests
CMD gunicorn app.main:app \
    --worker-class uvicorn.workers.UvicornWorker \
    --workers ${WEB_CONCURRENCY:-2} \
    --bind 0.0.0.0:8000 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile -
