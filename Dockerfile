FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies (no apt packages needed)
COPY pyproject.toml .
RUN pip install --no-cache-dir docker fastapi uvicorn pyyaml httpx websockets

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

# Expose ports
EXPOSE 8000 9001

# Health check (using Python instead of curl)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/status')" || exit 1

# Default environment variables
ENV TARGET_CONTAINER=openclaw
ENV INITIAL_GRANT=100
ENV SURVIVAL_COST_PER_HOUR=0.5
ENV EVOLUTION_DAYS=7
ENV NOTIFICATIONS_ENABLED=false

# Run main application with startup script
RUN chmod +x ./scripts/start.sh
CMD ["./scripts/start.sh"]
