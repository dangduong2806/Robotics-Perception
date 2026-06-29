------------------start------------
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack
export DOMAIN_ID=0

# docker compose \
#   -f docker-compose.ugv_sim.yml \
#   -f docker-compose.c2-live.yml \
#   --profile launch \
#   up ros2_launch_ugv_sim

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim

----------------Then in another terminal---------------------
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack

docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash

---------inside container-------------

source /opt/ros/humble/setup.bash
source /workspace/install/setup.bash
cd /workspace/src/C2-App-139


python3 main.py \
  --env-config configs/hospital_rosnav_live.yaml \
  --detector none \
  --target bed \
  --max-steps 20 \
  --output-dir /tmp/c2_hospital_live