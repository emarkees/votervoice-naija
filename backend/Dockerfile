# Multi-stage/slim Python base image for fast startup and minimal attack surface
FROM python:3.11-slim

# Prevent bytecode caching and ensure real-time log flushing
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Install curl for container healthchecking
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create dedicated non-root application user
RUN groupadd -r appuser && useradd -r -g appuser -d /app -s /sbin/nologin appuser

# Install python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application source and set ownership
COPY . .
RUN chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Expose Uvicorn port
EXPOSE 8000

# Docker healthcheck endpoint (honors dynamic PORT on Render or defaults to 8000)
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s --retries=3 \
    CMD sh -c "curl -f http://127.0.0.1:${PORT:-8000}/health || exit 1"

# Start FastAPI application with Uvicorn (honors Render's injected $PORT)
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
