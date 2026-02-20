#!/bin/bash
# Deploy evolve-skill to Aliyun
# This script is copied and executed on the remote server

set -e

echo "=== Deploying evolve-skill to Aliyun ==="

# Create shared network if not exists
docker network create openclaw-network 2>/dev/null || echo "Network already exists"

# Stop and remove old container if exists
docker stop evolve-skill 2>/dev/null || true
docker rm evolve-skill 2>/dev/null || true

# Build image (using local mirror if available)
echo "Building evolve-skill image..."

# Try with Docker Hub mirror first
if docker build -t evolve-skill:latest . 2>&1; then
    echo "Build successful"
else
    echo "Build failed, trying with extended timeout..."
    docker build --network=host -t evolve-skill:latest . 2>&1 || {
        echo "ERROR: Build failed. Check network connectivity."
        exit 1
    }
fi

# Run container
echo "Starting evolve-skill container..."
docker run -d \
  --name evolve-skill \
  --restart unless-stopped \
  --network openclaw-network \
  -v /var/run/docker.sock:/var/run/docker.sock:ro \
  -v evolve_data:/app/shared \
  -p 8000:8000 \
  -e TARGET_CONTAINER=openclaw \
  -e INITIAL_GRANT=100 \
  -e SURVIVAL_COST_PER_HOUR=0.5 \
  -e EVOLUTION_DAYS=7 \
  -e NOTIFICATIONS_ENABLED=false \
  evolve-skill:latest

# Wait and check health
echo "Waiting for container to start..."
sleep 5

# Check status
docker ps --filter "name=evolve-skill" --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo ""
echo "=== Deployment Complete ==="
echo "API endpoint: http://localhost:8000/api/status"
echo "Dashboard: http://localhost:8000"
