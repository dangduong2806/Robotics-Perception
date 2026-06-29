# Current Autonomy Workflow

Tai lieu nay mo ta workflow hien tai trong repo sau khi tach he thong tu vong lap
AI2-THOR cu sang kien truc modular theo `workflow.md`.

## 1. Tong quan module

```mermaid
graph TD
    CLI["main.py<br/>CLI + config loader"]
    Factory["src.env.factory.create_environment<br/>Chon simulator backend"]

    subgraph ENV["ENVIRONMENT ADAPTER"]
        AI2["AI2ThorEnv<br/>backend: ai2thor"]
        Hospital["RosnavHospitalEnv<br/>backend: rosnav_hospital<br/>hospital/Gazebo/rosnav contract/live"]
        ROS2["Ros2HospitalBridge<br/>rclpy publisher/subscribers"]
        Scene["HospitalSceneSpec<br/>editable objects + semantic costs"]
    end

    subgraph DATA["COMMON DATA CONTRACT"]
        Obs["Observation<br/>rgb, depth, point_cloud, odom, tf, topics"]
        POut["PerceptionOutput<br/>detections, semantic_objects,<br/>obstacle_map, semantic_map"]
        Plan["Plan<br/>waypoints, target_waypoint,<br/>semantic_costs, mode, done"]
        Cmd["ControlCommand<br/>linear_x, angular_z,<br/>discrete_action, topic"]
    end

    subgraph PERCEPTION["PERCEPTION: GEOMETRIC + SEMANTIC"]
        Detector["YoloDetector / VlmDetector / none"]
        Semantic["GeometricSemanticPerception<br/>2D detection + depth distance<br/>obstacle map + semantic costs"]
    end

    subgraph PLANNING["PLANNING"]
        Planner["SemanticGraphPlanner<br/>GBPlanner-ready facade"]
    end

    subgraph NAV["NAVIGATION / CONTROL"]
        Controller["GroundPathController<br/>path/plan -> Twist or AI2-THOR action"]
    end

    Runner["AutonomyWorkflowRunner<br/>orchestrates closed loop"]
    Exec["Robot execution<br/>env.execute(command)"]

    CLI --> Factory
    Factory --> AI2
    Factory --> Hospital
    Hospital --> ROS2
    Hospital --> Scene
    AI2 --> Obs
    Hospital --> Obs
    Scene --> Semantic
    CLI --> Detector
    Detector --> Semantic
    Obs --> Runner
    Runner --> Semantic
    Semantic --> POut
    Runner --> Planner
    POut --> Planner
    Planner --> Plan
    Runner --> Controller
    Plan --> Controller
    POut --> Controller
    Controller --> Cmd
    Cmd --> Exec
    Exec --> ROS2
    Exec --> AI2
    Exec --> Hospital
```

## 2. Entry point hien tai

File chinh: `main.py`

Input CLI:

- `--env-config`: cau hinh moi truong, mac dinh `configs/default_env.yaml`
- `--detector`: `yolo`, `vlm`, hoac `none`
- `--target`: ten vat the can tim/tiep can
- `--mission-mode`: `explore`, `inspect`, hoac `navigate`
- `--question`: cau hoi semantic/VQA neu can
- `--max-steps`: so vong lap toi da
- `--output-dir`: noi luu anh/video debug neu co RGB

Luon thuc thi:

1. Load env config bang `load_env_config`.
2. Tao environment bang `create_environment`.
3. Tao detector theo CLI.
4. Tao `GeometricSemanticPerception`.
5. Tao `SemanticGraphPlanner`.
6. Lay `cmd_vel` topic tu `env.status().topics`.
7. Tao `GroundPathController`.
8. Chay `AutonomyWorkflowRunner`.

## 3. Lua chon moi truong

```mermaid
flowchart TD
    Config["YAML env config"] --> Backend{"backend"}
    Backend -->|"ai2thor"| AI2["AI2ThorEnv"]
    Backend -->|"rosnav_hospital / rosnav / gazebo / hospital"| ROS["RosnavHospitalEnv"]
    AI2 --> LiveAI2["Live simulator via ai2thor Controller"]
    ROS --> Contract["ROS topic contract/stub<br/>live_execution=false"]
    ROS --> LiveROS2["ROS2 live adapter<br/>publish Twist + subscribe odom/lidar"]
```

### AI2-THOR backend

Config: `configs/default_env.yaml`

Input:

- AI2-THOR scene, size, depth rendering config.

Output `Observation`:

- `rgb`: AI2-THOR frame
- `depth`: AI2-THOR depth frame
- `odom`: extracted agent pose
- `topics`: pseudo topics `ai2thor/frame`, `ai2thor/depth_frame`, `ai2thor/agent_state`

Execution:

- `ControlCommand.discrete_action` duoc gui thanh `MoveAhead`, `RotateLeft`,
  `RotateRight`, hoac `Pass`.
- Neu chi co twist, `_twist_to_action` se doi thanh action roi rac.

### Hospital / rosnav-arena backend

Config: `configs/hospital_rosnav_env.yaml`

Backend co 2 che do:

- Contract/stub: `configs/hospital_rosnav_env.yaml`, `live_execution: false`.
- Live ROS2: `configs/hospital_rosnav_live.yaml`, `live_execution: true`.

Live ROS2 adapter:

- File: `src/env/ros2_hospital_bridge.py`
- Publisher: `geometry_msgs/msg/Twist` -> `/smb_arl/cmd/vel`
- Subscribers:
  - `nav_msgs/msg/Odometry` <- `/smb_arl/odom`
  - `sensor_msgs/msg/PointCloud2` <- `/smb_arl/lidar/points`
- `RosnavHospitalEnv.observe()` returns latest ROS2 odom/lidar as `Observation`.
- `RosnavHospitalEnv.execute(command)` publishes velocity for
  `command_duration_s` at `publish_rate_hz`.

Editable scene/object config:

- `scene_objects_file: configs/hospital_scene_objects.yaml`
- Loader: `src/env/hospital_scene.py`
- Runtime owner: `RosnavHospitalEnv.scene_spec`

Object schema:

| Field | Meaning |
| --- | --- |
| `label` | Canonical object class used by perception/planning |
| `category` | Scientific grouping, e.g. `dynamic_obstacle`, `passage`, `traversable_region` |
| `aliases` | Names from VLM/detector/user target that map to the same object |
| `semantic_cost` | Navigation penalty passed into `GeometricSemanticPerception` |
| `safety_radius_m` | Physical clearance to preserve around the object |
| `movable` | Whether the object may move during simulation |
| `pose` | Optional known map-frame pose for fixed simulated objects |

To edit hospital objects, change only `configs/hospital_scene_objects.yaml`.
The environment adapter validates the YAML into `HospitalSceneSpec`, exposes
`semantic_costs()`, and `main.py` passes those costs into perception. Planning
then receives them through `PerceptionOutput.semantic_map` and
`Plan.semantic_costs`.

Topic contract:

| Signal | Topic |
| --- | --- |
| LiDAR point cloud | `/smb_arl/lidar/points` |
| RGB image | `/smb_arl/cam/rgb` |
| Depth image | `/smb_arl/cam/depth` |
| Depth point cloud | `/smb_arl/cam/pc` |
| Odometry | `/smb_arl/odom` |
| TF | `/tf` |
| Clock | `/clock` |
| Velocity command | `/smb_arl/cmd/vel` |
| Downsampled cloud | `/smb_arl/lidar/points_downsampled` |
| Planner path | `/gbplanner_path` |

Live execution config:

| Field | Meaning |
| --- | --- |
| `live_execution` | `true` enables `Ros2HospitalBridge` |
| `command_duration_s` | How long each workflow command is repeatedly published |
| `publish_rate_hz` | Twist publish rate during each command window |
| `topics.cmd_vel` | ROS2 velocity command topic |
| `topics.odom` | ROS2 odometry topic used for observation |
| `topics.lidar_points` | ROS2 LiDAR point cloud topic used for observation |

Nguon tham chieu trong `unified_autonomy_stack`:

- Simulation: `unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz`
- Robot model: `unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz/resources/robots/smb_arl/model.sdf`
- VLM/perception: `unified_autonomy_stack/workspaces/ws_vlm/src/detection_vlm`
- Planning: `unified_autonomy_stack/workspaces/ws_gbplanner/src`
- Controller: `unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz/scripts/path_tracker.py`
- Compose: `unified_autonomy_stack/docker-compose.ugv_sim.yml`

Runtime setup distilled from `Untitled-2`:

1. Build base Docker image from the LISN/tvss_nav repo:

```bash
DOCKER_CONFIG=$HOME/.docker-lisn-empty docker build --progress=plain \
  -t lisn:noetic \
  -f Dockerfile.ros-noetic-lisn .
```

2. Start the container with the LISN workspace mounted:

```bash
WORKSPACE_ON_HOST=$HOME/document/AI_20K/project_VLM/github920/lisn_ws \
WORKSPACE_IN_CONTAINER=/root/lisn_ws \
IMAGE=lisn:noetic \
bash docker/run_lisn_container.sh
```

3. Inside the container, install/build the workspace and patch heavy RL imports
only for SFM simulation runtime:

```bash
source /opt/ros/noetic/setup.bash
cd /root/lisn_ws/src/tvss_nav

LISN_WS_DIR=/root/lisn_ws \
LISN_REMOTE=file:///root/lisn_ws/src/tvss_nav \
bash install_lisn_ws.sh

apt update
apt install -y \
  ros-noetic-nlopt \
  ros-noetic-control-box-rst \
  ros-noetic-rtabmap-rviz-plugins \
  python3-pydantic \
  python3-watchdog \
  python3-tk \
  python3-yaml \
  python3-rospkg
```

4. After the fixed workspace builds, commit the container once:

```bash
docker commit <CONTAINER_ID> lisn:sim
```

Future simulation runs should use `IMAGE=lisn:sim`.

## 4. Closed-loop sequence hien tai

```mermaid
sequenceDiagram
    autonumber
    participant CLI as main.py
    participant Env as Environment Adapter
    participant Runner as AutonomyWorkflowRunner
    participant Perc as GeometricSemanticPerception
    participant Det as Detector
    participant Plan as SemanticGraphPlanner
    participant Ctrl as GroundPathController

    CLI->>Env: create_environment(config)
    CLI->>Runner: run(env, perception, planner, controller, mission)
    Runner->>Env: reset()
    Env-->>Runner: Observation

    loop step < max_steps
        Runner->>Perc: process(observation, target, question)
        alt detector available and RGB available
            Perc->>Det: detect(rgb, target)
            Det-->>Perc: box + confidence
            Perc->>Perc: estimate depth + semantic object + obstacle map
        else no detector/RGB
            Perc->>Perc: return empty detections + available geometry only
        end
        Perc-->>Runner: PerceptionOutput

        Runner->>Plan: plan(observation, perception, mission)
        Plan-->>Runner: Plan

        Runner->>Ctrl: compute(plan, observation, perception)
        Ctrl-->>Runner: ControlCommand

        alt done or Pass
            Runner-->>CLI: stop mission
        else continue
            Runner->>Env: execute(command)
            Env-->>Runner: StepResult + next Observation
        end
    end
```

## 5. Perception logic hien tai

File: `src/perception/semantic_perception.py`

Input:

- `Observation.rgb`
- `Observation.depth`
- `Observation.point_cloud`
- `target_name`
- optional `question`
- semantic costs from `configs/hospital_scene_objects.yaml` when using
  `rosnav_hospital`

Processing:

1. Neu co detector va RGB, goi `detector.detect(rgb, target_name)`.
2. Neu co bounding box, lay median depth trong bbox.
3. Tao `Detection` va `SemanticObject`.
4. Tao `obstacle_map` tu depth:
   - `min_depth_m`
   - `median_depth_m`
   - `center_min_depth_m`
   - `blocked_ahead` neu depth vung giua nho hon `0.8m`
5. Neu co point cloud, downsample bang stride.

Output:

- `detections`
- `semantic_objects`
- `obstacle_map`
- `downsampled_point_cloud`
- `semantic_map`

Scientific object-editing rule:

- Object identity, aliases, costs, safety radius, and movability live in
  `configs/hospital_scene_objects.yaml`.
- Perception consumes the resulting cost table; it does not own hospital object
  policy.
- Planning consumes `SemanticObject.cost`; it does not parse simulator files.
- Navigation consumes only `Plan`, `Observation`, and `PerceptionOutput`, so
  controller logic stays independent of object catalog edits.

## 6. Planning logic hien tai

File: `src/planning/semantic_graph_planner.py`

Day la planner facade nhe, duoc thiet ke de sau nay thay bang GBPlanner3 output
tu `/gbplanner_path`.

Input:

- `Observation`
- `PerceptionOutput`
- `mission`

Decision:

| Dieu kien | Plan output |
| --- | --- |
| Target detected va distance <= `1.2m` | `done=True`, `mode=target_reached` |
| Target detected nhung chua gan | `mode=approach_target`, waypoint tien phia truoc |
| `obstacle_map.blocked_ahead=True` | `mode=avoid_obstacle`, waypoint quay |
| Mac dinh | `mode=explore`, waypoint tien phia truoc |

Output:

- `Plan.waypoints`
- `Plan.target_waypoint`
- `Plan.semantic_costs`
- `Plan.mode`
- `Plan.done`
- `Plan.reason`

## 7. Navigation / control logic hien tai

File: `src/navigation/ground_controller.py`

Input:

- `Plan`
- `Observation`
- `PerceptionOutput`

Decision:

| Plan mode | ControlCommand |
| --- | --- |
| `done` | `Pass`, zero motion |
| `avoid_obstacle` | rotate left, `angular_z=0.6` |
| `approach_target`, target lech trai | `RotateLeft`, `angular_z=0.6` |
| `approach_target`, target lech phai | `RotateRight`, `angular_z=-0.6` |
| `approach_target`, target can giua | `MoveAhead`, `linear_x=0.25` |
| `explore` | `MoveAhead`, `linear_x=0.25` |

Output:

- Cho AI2-THOR: `discrete_action`
- Cho hospital/ROS: `linear_x`, `angular_z`, `topic=/smb_arl/cmd/vel`

## 8. Debug media

File: `src/pipeline/autonomy_workflow.py`

Neu `Observation.rgb` ton tai:

- Ve bounding box bang `draw_detections`.
- Ghep RGB + depth bang `combine_rgb_depth`.
- Luu `step_XXX.png`.
- Ghi `episode.mp4`.

Neu khong co RGB, vi du `rosnav_hospital` contract/stub:

- Bo qua debug media.
- Van chay perception/planning/control/execution contract.

## 9. Cach chay kiem tra

AI2-THOR voi YOLO:

```bash
python3 main.py --target Cup
```

AI2-THOR voi VLM:

```bash
python3 main.py --detector vlm --target chair
```

Hospital/rosnav contract, khong can model vision:

```bash
python3 main.py \
  --env-config configs/hospital_rosnav_env.yaml \
  --detector none \
  --target bed \
  --max-steps 1 \
  --output-dir /tmp/c2_contract_cli
```

Hospital/Gazebo live ROS2 movement:

Terminal 1, start Gazebo/UGV sim:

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

Expected startup diagnostic before Gazebo launch:

```text
[c2-live] Repairing zero-byte robot_bringup launch install from source tree.
[c2-live] AMENT_PREFIX_PATH=...
[c2-live] robot_bringup prefix:
/workspace/install/robot_bringup
```

The repair line appears only when the installed launch files are empty. This is
expected for the current copied workspace state and is fixed automatically from
`/workspace/src/robot_bringup/launch`.

The same startup script also repairs zero-byte installed ROS2 Python executables
from source, including:

- `/workspace/install/robot_bringup/lib/robot_bringup/pc_sparsify.py`
- `/workspace/install/ugv_gz/lib/ugv_gz/path_tracker.py`

It also repairs zero-byte simulation resources from source packages when needed:

- `subt_cave_sim/worlds` and `subt_cave_sim/models`
- `rmf_gz/resources`
- `ugv_gz/resources`

`C2_GZ_WORLD=empty` is intentional for the current live demo. The default
upstream `pittsburgh_mine` world references a Git LFS `.dae` mesh that is only a
pointer file in this workspace, so Gazebo cannot load it until LFS assets are
fetched.

If `robot_bringup` is not visible, rebuild the sim workspace:

```bash
docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  --profile build \
  run --rm build_sim
```

Terminal 2, enter the sim container and run the current Python workflow with
live ROS2 execution:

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

python3 main.py \
  --env-config configs/hospital_rosnav_live.yaml \
  --detector none \
  --target bed \
  --max-steps 20 \
  --output-dir /tmp/c2_hospital_live
```

Expected live effect:

- `Perception` consumes latest ROS2 observation metadata.
- `Planning` chooses `explore` while no target/RGB detector is available.
- `GroundPathController` outputs `linear.x=0.25`.
- `Ros2HospitalBridge` publishes Twist to `/smb_arl/cmd/vel`.
- The `smb_arl` robot moves forward in Gazebo.

## 10. Trang thai tich hop ROS hien tai

Da co:

- Adapter moi truong co topic contract cho hospital/rosnav.
- Editable hospital object catalog in `configs/hospital_scene_objects.yaml`.
- Typed scene/object loader in `src/env/hospital_scene.py`.
- Semantic cost injection from hospital env -> perception -> planner.
- ROS2 live execution bridge in `src/env/ros2_hospital_bridge.py`.
- Live config `configs/hospital_rosnav_live.yaml`.
- Real Twist publishing to `/smb_arl/cmd/vel`.
- Real odometry/LiDAR subscription from `/smb_arl/odom` and
  `/smb_arl/lidar/points`.
- Module boundary ro rang giua environment, perception, planning, control.
- `ControlCommand` da co truong `topic` va twist fields de publish sang ROS.
- Config tro den compose/service/source trong `unified_autonomy_stack`.

Chua co:

- Parser thuc cho `sensor_msgs/Image`, `PointCloud2`, `Odometry`, `TF`.
- Connector thuc den `/gbplanner_path`.
- RGB/depth image bridge is commented out in `ugv_topics.launch.xml`, so current
  live perception is geometry/contract first until camera topics are bridged.

Vi vay workflow hien tai chay live voi AI2-THOR, chay contract/stub voi
hospital/rosnav, va co the chay live ROS2 hospital movement khi duoc launch ben
trong moi truong ROS2/Gazebo da source dung workspace.
