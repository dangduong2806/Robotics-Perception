Build CUDA-enabled sim image once after GPU/runtime changes:
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
docker buildx bake ros2_sim

Terminal 1:Start Gazebo/ ROS Sim
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim

Terminal 2: Start web UI + proxy
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml up -d backend_proxy frontend_ui

Terminal 3: Start core Autopilot with Yolo Safety + new Perception
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export DISPLAY=:0
set -a
source /home/dangduong2806/motion_fixed/.env
set +a

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -e HF_API_TOKEN="$HF_API_TOKEN" -e OPENAI_API_KEY="$OPENAI_API_KEY" -e OPENAI_BASE_URL="$OPENAI_BASE_URL" -e OPENROUTER_API_KEY="$OPENROUTER_API_KEY" ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 -c 'import torch; print(\"CUDA available:\", torch.cuda.is_available()); print(\"CUDA device:\", torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\")' && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode stop --detector vlm --safety-detector yolo --max-steps 999999"
