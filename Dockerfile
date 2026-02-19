FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY pyproject.toml .
RUN pip install --no-cache-dir docker fastapi uvicorn pyyaml httpx

# Copy application code
COPY core/ ./core/
COPY dashboard/ ./dashboard/
COPY config/ ./config/
COPY main.py .
COPY shared/ ./shared/
COPY templates/ ./templates/
COPY bootstrapper/ ./bootstrapper/
COPY scripts/ ./scripts/

# Create necessary directories
RUN mkdir -p /app/logs /app/dna_tmp /app/project

# Expose dashboard port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/status || exit 1

# Default environment variables
ENV TARGET_CONTAINER=openclaw
ENV INITIAL_GRANT=100
ENV SURVIVAL_COST_PER_HOUR=0.5
ENV EVOLUTION_DAYS=7
ENV NOTIFICATIONS_ENABLED=false

# Run main application with startup script
RUN chmod +x ./scripts/start.sh
CMD ["./scripts/start.sh"]
