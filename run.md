# Run Demo: Live ROS2 Robot Movement

This guide runs the current system demo:

`Gazebo/ROS2 simulation -> Python autonomy workflow -> /smb_arl/cmd/vel -> robot movement`

The Python workflow executes:

1. Environment observation through `RosnavHospitalEnv`
2. Perception through `GeometricSemanticPerception`
3. Planning through `SemanticGraphPlanner`
4. Navigation/control through `GroundPathController`
5. Live ROS2 execution through `Ros2HospitalBridge`

## Current World Note

Use:

```bash
export C2_GZ_WORLD=empty
```

The upstream default `pittsburgh_mine` world currently references Git LFS mesh
assets that are not present in this workspace, so Gazebo cannot load it. The
`empty` world is used to verify the robot movement and full live ROS2 control
loop. When real hospital/world mesh assets are available, set `C2_GZ_WORLD` to
that world name.

## Terminal 1: Start Gazebo / UGV Sim

```bash
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=empty

docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  down --remove-orphans

docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  --profile launch \
  up --force-recreate ros2_launch_ugv_sim
```

Expected signs:

```text
[c2-live] robot_bringup prefix:
/workspace/install/robot_bringup
[c2-live] Launching UGV sim world: empty
```

Some repair logs are normal because copied install files may be zero-byte:

```text
[c2-live] Repairing subt_cave_sim/worlds from source tree.
[c2-live] Repairing robot_bringup executable: pc_sparsify.py
[c2-live] Repairing ugv_gz executable: path_tracker.py
```

Keep this terminal running.

## Terminal 2: Enter The Running Sim Container

Open a second terminal:

```bash
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack

docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash
```

Inside the container:

```bash
source /opt/ros/humble/setup.bash
source /workspace/install/setup.bash
cd /workspace/src/C2-App-139
```

Optional topic check:

```bash
ros2 topic list | grep smb_arl
```

You should see topics such as:

```text
/smb_arl/cmd/vel
/smb_arl/odom
/smb_arl/lidar/points
```

## Run The Python Autonomy Workflow

Inside the same container:

```bash
python3 main.py \
  --env-config configs/hospital_rosnav_live.yaml \
  --detector none \
  --target bed \
  --max-steps 20 \
  --output-dir /tmp/c2_hospital_live
```

Expected workflow logs:

```text
ROS2 hospital bridge live: cmd_vel=/smb_arl/cmd/vel
ROS2 live execution enabled
Initial odom: x=..., y=..., yaw=...
Perception: ...
Planning: mode=explore
Control: linear.x=0.25, angular.z=0.00
ROS2 execute: published=... topic=/smb_arl/cmd/vel duration=1.0s
Odom after execute: x=..., y=..., yaw=...
```

If `x` or `y` changes between `Initial odom` and `Odom after execute`, the
robot is moving through the live ROS2 execution path.

## What To Watch In Gazebo

In the Gazebo window, look for the `smb_arl` robot. The workflow repeatedly
publishes forward velocity:

```text
linear.x = 0.25
angular.z = 0.00
```

The robot should move forward. If the camera view does not show motion clearly,
use the odometry logs from the Python workflow as the source of truth.

## Quick Manual Movement Test

If the Python workflow runs but the robot does not appear to move, test direct
ROS2 velocity publishing inside the sim container:

```bash
ros2 topic pub /smb_arl/cmd/vel geometry_msgs/msg/Twist \
"{linear: {x: 0.3}, angular: {z: 0.0}}" \
-r 10
```

Stop with `Ctrl+C`, then publish zero velocity:

```bash
ros2 topic pub /smb_arl/cmd/vel geometry_msgs/msg/Twist \
"{linear: {x: 0.0}, angular: {z: 0.0}}" \
--once
```

## Important Files

- Live environment config: `configs/hospital_rosnav_live.yaml`
- Editable object catalog: `configs/hospital_scene_objects.yaml`
- ROS2 bridge: `src/env/ros2_hospital_bridge.py`
- Hospital env adapter: `src/env/rosnav_hospital_env.py`
- Workflow runner: `src/pipeline/autonomy_workflow.py`
- Docker overlay: `unified_autonomy_stack/docker-compose.c2-live.yml`
- Launch repair/start script: `unified_autonomy_stack/scripts/launch_c2_ugv_sim.sh`

## Troubleshooting

### `Package 'robot_bringup' not found`

Use the compose overlay and force recreation:

```bash
docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  down --remove-orphans

docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  --profile launch \
  up --force-recreate ros2_launch_ugv_sim
```

### Empty launch, executable, or world files

The startup script repairs common zero-byte install files automatically from the
source tree. Look for `[c2-live] Repairing ...` messages.

### `Missing COLLADA tag` for `pittsburgh_mine.dae`

That means the mesh file is a Git LFS pointer, not the real asset. Use:

```bash
export C2_GZ_WORLD=empty
```

To use `pittsburgh_mine` or a real hospital world, fetch/provide the actual mesh
assets first.

### No visible robot movement

Check the Python odometry logs:

```text
Initial odom: x=...
Odom after execute: x=...
```

If odometry changes, the robot is moving. If not, run the quick manual movement
test above.
