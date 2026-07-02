#!/bin/bash
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

echo "=== Step 1: Building local Docker images ==="
docker buildx bake --allow=network.host ros2_sim
if [ $? -ne 0 ]; then
  echo "Error: Docker build failed!"
  exit 1
fi

echo "=== Step 2: Launching Docker Compose Stack ==="
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy cloudflared
