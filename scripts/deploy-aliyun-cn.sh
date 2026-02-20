#!/bin/bash
# Deploy evolve-skill to Aliyun using China Docker mirror
# This script is copied and executed on the remote server

set -e

echo "=== Deploying evolve-skill to Aliyun ==="

# Create shared network if not exists
docker network create openclaw-network 2>/dev/null || echo "Network already exists"

# Stop and remove old container if exists
docker stop evolve-skill 2>/dev/null || true
docker rm evolve-skill 2>/dev/null || true

# Configure Docker mirror (Aliyun China mirror)
echo "Configuring Docker mirror..."
mkdir -p /etc/docker
cat > /etc/docker/daemon.json << 'EOF'
{
  "registry-mirrors": [
    "https://docker.1ms.run",
    "https://docker.xuanyuan.me"
  ]
}
EOF

# Restart Docker to apply mirror config
echo "Restarting Docker service..."
systemctl restart docker || service docker restart || echo "Could not restart Docker, continuing..."

sleep 3

# Build image
echo "Building evolve-skill image..."
cd ~/evolve-skill
docker build -t evolve-skill:latest . 2>&1 || {
    echo "ERROR: Build failed."
    exit 1
}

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
