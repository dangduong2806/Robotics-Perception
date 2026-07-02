# CHANGELOG kỹ thuật: Hospital Semantic Scene

Tài liệu này mô tả toàn bộ thay đổi từ bản trước khi thêm người/vật cản semantic đến bản cuối hiện tại.

Phạm vi chính:
- Bật được lớp semantic augmentation cho world `hospital`.
- Thêm biển phòng, vật cản tĩnh, 20 người động.
- Bỏ kiến trúc `ped_* + ped_*_blocker`; bản cuối dùng một entity `ped_*` duy nhất có cả visual và collision.
- Thêm self-check để debug nhanh khi người không hiện, sinh nhầm blocker, hoặc visual/collision lệch nhau.

Trạng thái mốc ổn định trước khi mở rộng scene:
```text
SEMANTIC_HEALTH PASS pedestrians=10 mode=visual+collision no_blockers=true
```

Trạng thái sau lần mở rộng mật độ scene ngày 2026-07-01:
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

---

## 1. `scripts/launch_c2_ugv_sim.sh`

### Đường dẫn file
`scripts/launch_c2_ugv_sim.sh`

### Mục đích ban đầu
Entry script trong container để source ROS 2 workspace, sửa các lỗi install/share bị thiếu, rồi chạy `ros2 launch robot_bringup ugv_sim.launch.xml`.

### Nội dung đã thay đổi
- Thêm biến `C2_SEMANTIC_SCENE`.
- Nếu `C2_GZ_WORLD=hospital` và người dùng không override, tự bật semantic scene.
- Truyền `semantic_scene:=...` vào `ugv_sim.launch.xml`.
- Bổ sung repair logic để copy các script Python trong `robot_bringup/scripts/ros2` sang install tree nếu executable bị thiếu/zero-byte.

### Lý do thay đổi
Semantic scene phải bật tự động khi chạy hospital demo, nhưng vẫn có thể tắt để debug world gốc.

### Phần code quan trọng nhất
```bash
world_name="${C2_GZ_WORLD:-empty}"
semantic_scene="${C2_SEMANTIC_SCENE:-}"
if [[ -z "$semantic_scene" ]]; then
  if [[ "$world_name" == "hospital" ]]; then
    semantic_scene="true"
  else
    semantic_scene="false"
  fi
fi

exec ros2 launch robot_bringup ugv_sim.launch.xml world:="$world_name" semantic_scene:="$semantic_scene"
```

### Cách kiểm tra thay đổi hoạt động
```bash
export C2_GZ_WORLD=hospital
unset C2_SEMANTIC_SCENE

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up -d --force-recreate ros2_launch_ugv_sim

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  logs --tail=80 ros2_launch_ugv_sim | grep "semantic_scene=true"
```

### Lỗi có thể xảy ra nếu file này sai
- Semantic scene không tự bật khi chạy hospital.
- Launch file nhận thiếu arg `semantic_scene`.
- Container chạy nhưng không có người/vật cản semantic.
- Script spawner không được copy vào install tree.

### Cách rollback thủ công
- Set thủ công:
```bash
export C2_SEMANTIC_SCENE=false
```
- Hoặc sửa dòng launch cuối về dạng cũ:
```bash
exec ros2 launch robot_bringup ugv_sim.launch.xml world:="$world_name"
```

---

## 2. `workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`

### Đường dẫn file
`workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`

### Mục đích ban đầu
Launch Gazebo world, robot, bridge topics, point-cloud sparsifier và path tracker cho UGV simulator.

### Nội dung đã thay đổi
- Thêm arg:
  - `semantic_scene`
  - `semantic_scene_config`
- Include `semantic_scene.launch.xml` khi `semantic_scene=true`.

### Lý do thay đổi
Cần một hook chính thức trong launch graph để bật/tắt lớp semantic mà không sửa trực tiếp `hospital.sdf`.

### Phần code quan trọng nhất
```xml
<arg name="semantic_scene" default="false"/>
<arg name="semantic_scene_config" default="$(find-pkg-share robot_bringup)/config/ros2/hospital_semantic_scene.yaml"/>

<include file="$(find-pkg-share robot_bringup)/launch/ros2/semantic_scene.launch.xml" if="$(var semantic_scene)">
    <arg name="scene_config" value="$(var semantic_scene_config)"/>
    <arg name="world_name" value="map"/>
</include>
```

### Cách kiểm tra thay đổi hoạt động
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && \
 ros2 launch robot_bringup ugv_sim.launch.xml world:=hospital semantic_scene:=true --show-args"
```

### Lỗi có thể xảy ra nếu file này sai
- `semantic_scene_spawner.py` không chạy.
- `scene_config` không được truyền vào node.
- Semantic scene chạy sai world name.

### Cách rollback thủ công
- Xóa hai arg `semantic_scene*`.
- Xóa block include `semantic_scene.launch.xml`.
- Chạy lại world gốc:
```bash
export C2_SEMANTIC_SCENE=false
```

---

## 3. `workspaces/robot_bringup/launch/ros2/semantic_scene.launch.xml`

### Đường dẫn file
`workspaces/robot_bringup/launch/ros2/semantic_scene.launch.xml`

### Mục đích ban đầu
File mới, không tồn tại trước đó.

### Nội dung đã thay đổi
- Tạo launch riêng cho node semantic scene.
- Truyền `scene_config` và `world_name` vào node.

### Lý do thay đổi
Tách lớp semantic khỏi launch chính để dễ bật/tắt và debug độc lập.

### Phần code quan trọng nhất
```xml
<node pkg="robot_bringup" exec="semantic_scene_spawner.py" name="semantic_scene_spawner" output="screen">
  <param name="scene_config" value="$(var scene_config)"/>
  <param name="world_name" value="$(var world_name)"/>
</node>
```

### Cách kiểm tra thay đổi hoạt động
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ps -ef | grep semantic_scene_spawner | grep -v grep"
```

### Lỗi có thể xảy ra nếu file này sai
- Node không start.
- Node start nhưng không đọc đúng YAML config.
- World name không khớp với Gazebo service `/world/map/...`.

### Cách rollback thủ công
- Xóa include trong `ugv_sim.launch.xml`.
- Hoặc giữ file nhưng tắt:
```bash
export C2_SEMANTIC_SCENE=false
```

---

## 4. `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`

### Đường dẫn file
`workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`

### Mục đích ban đầu
File mới, không tồn tại trước đó.

### Nội dung đã thay đổi
Khai báo toàn bộ scene semantic:
- `world_name: map`
- delay spawn và control rate.
- 5 biển phòng.
- 15 vật cản tĩnh.
- 20 người động với role, task, start, waypoints, speed, dwell time.

### Lý do thay đổi
Đưa dữ liệu scene ra YAML để chỉnh số lượng người, tuyến đường, tốc độ, vật cản mà không phải sửa code Python.

### Phần code quan trọng nhất
```yaml
pedestrians:
  - name: ped_doctor_01
    role: doctor
    task: lobby_west_round
    start: {x: -6.4, y: -5.8, z: 0.0, yaw: 0.0}
    waypoints: [{x: -3.4, y: -5.8}, {x: -3.4, y: -1.6}, {x: -6.4, y: -1.6}]
    speed_mps: 0.55
    dwell_s: 1.5
```

### Cách kiểm tra thay đổi hoạt động
```bash
python3 - <<'PY'
import yaml
from pathlib import Path
p = Path("workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml")
data = yaml.safe_load(p.read_text())
print(data["world_name"], len(data["pedestrians"]), len(data["static_obstacles"]), len(data["room_signs"]))
PY
```

Kỳ vọng:
```text
map 20 15 5
```

### Lỗi có thể xảy ra nếu file này sai
- YAML parse fail làm node chết.
- Waypoints đi xuyên tường nếu tọa độ sai.
- Trùng tên entity làm Gazebo spawn lỗi.
- `world_name` sai làm `/world/<name>/set_pose` fail.

### Cách rollback thủ công
- Tắt semantic scene:
```bash
export C2_SEMANTIC_SCENE=false
```
- Hoặc giảm scene về rỗng:
```yaml
room_signs: []
static_obstacles: []
pedestrians: []
```

---

## 5. `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`

### Đường dẫn file
`workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`

### Mục đích ban đầu
File mới, không tồn tại trước đó.

### Nội dung đã thay đổi
Node ROS 2 Python mới để:
- Đọc YAML scene.
- Spawn room signs bằng runtime SDF.
- Spawn static obstacles từ model có sẵn.
- Spawn người động bằng runtime SDF.
- Mỗi người là một entity duy nhất `ped_*` có:
  - visual mesh người gốc,
  - cylinder collision nhẹ,
  - không có `*_blocker`.
- Điều khiển pose người bằng Gazebo transport `/world/map/set_pose`.
- Publish debug topic `/model/ped_*/cmd/vel`.
- Ghi health report vào `/tmp/c2_semantic_scene_health.log`.

### Lý do thay đổi
Gazebo Actor có animation nhưng không có collision vật lý sạch. Kiến trúc actor + blocker gây:
- entity tree rối,
- viên nhộng chạy quanh map,
- visual/collision có thể lệch.

Bản cuối dùng runtime SDF `visual mesh + cylinder collision` trong cùng entity để ưu tiên ổn định.

### Phần code quan trọng nhất
```python
PEDESTRIAN_PROFILES = {
    "doctor": {
        "model": "Scrubs",
        "visual": "model://Scrubs/meshes/scrubs.obj",
        "radius": 0.34,
        "height": 1.65,
    },
    ...
}
```

```python
def _write_pedestrian_model(self, item):
    ...
    <model name="{name}">
      <static>true</static>
      <link name="body">
        <visual name="visual">
          <geometry><mesh><uri>{visual}</uri></mesh></geometry>
        </visual>
        <collision name="collision">
          <pose>0 0 {height / 2.0:.3f} 0 0 0</pose>
          <geometry><cylinder><radius>{radius:.3f}</radius><length>{height:.3f}</length></cylinder></geometry>
        </collision>
      </link>
    </model>
```

```python
def _command_for_pedestrian(self, ped, dt, now):
    pose, linear = self._sample_trajectory(ped, now)
    cmd.linear.x = float(linear)
    self._set_kinematic_pose(ped["name"], pose)
    return cmd
```

```python
message = f"SEMANTIC_HEALTH PASS pedestrians={len(expected)} mode=visual+collision no_blockers=true"
self._write_health_report(message)
```

### Cách kiểm tra thay đổi hoạt động
```bash
python3 -m py_compile workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py
```

Trong container:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"cat /tmp/c2_semantic_scene_health.log"
```

Kỳ vọng:
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

Kiểm tra entity di chuyển:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'; sleep 2; gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'"
```

### Lỗi có thể xảy ra nếu file này sai
- Không spawn người/vật cản.
- Sinh lại `*_blocker`.
- Visual không hiện nếu URI mesh sai.
- Collision quá nặng nếu dùng mesh collision thay vì cylinder.
- `DOMAIN_ID` đúng nhưng không có debug topics nếu publisher không tạo.
- `set_pose` fail nếu Gazebo transport import sai.

### Cách rollback thủ công
- Tắt node bằng env:
```bash
export C2_SEMANTIC_SCENE=false
```
- Hoặc xóa include semantic scene khỏi `ugv_sim.launch.xml`.
- Nếu chỉ muốn disable people, sửa YAML:
```yaml
pedestrians: []
```

---

## 6. `workspaces/robot_bringup/package.xml`

### Đường dẫn file
`workspaces/robot_bringup/package.xml`

### Mục đích ban đầu
Khai báo metadata và dependency của package `robot_bringup`.

### Nội dung đã thay đổi
Thêm ROS 2 dependencies:
```xml
<depend condition="$ROS_VERSION == 2">geometry_msgs</depend>
<depend condition="$ROS_VERSION == 2">ament_index_python</depend>
```

### Lý do thay đổi
`semantic_scene_spawner.py` dùng:
- `geometry_msgs.msg.Twist` để publish debug velocity topics.
- `ament_index_python.packages.get_package_share_directory` để tìm package share path.

### Phần code quan trọng nhất
```xml
<depend condition="$ROS_VERSION == 2">geometry_msgs</depend>
<depend condition="$ROS_VERSION == 2">ament_index_python</depend>
```

### Cách kiểm tra thay đổi hoạt động
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && \
 python3 - <<'PY'
from geometry_msgs.msg import Twist
from ament_index_python.packages import get_package_share_directory
print(Twist)
print(get_package_share_directory('robot_bringup'))
PY"
```

### Lỗi có thể xảy ra nếu file này sai
- Build/install thiếu dependency.
- Runtime import lỗi `geometry_msgs` hoặc `ament_index_python`.
- Node chết ngay khi launch.

### Cách rollback thủ công
- Có thể xóa dependency nếu xóa hoàn toàn `semantic_scene_spawner.py`.
- Không nên rollback riêng file này khi semantic scene vẫn bật.

---

## 7. `workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_*`

### Đường dẫn file
`workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_doctor/`
`workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_nurse/`
`workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_patient/`
`workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_visitor/`

Các thư mục:
- `semantic_pedestrian_doctor/`
- `semantic_pedestrian_nurse/`
- `semantic_pedestrian_patient/`
- `semantic_pedestrian_visitor/`

### Mục đích ban đầu
Model thử nghiệm để mô phỏng người như robot diff-drive có visual/collision và topic `cmd/vel`.

### Nội dung đã thay đổi
Tạo `model.sdf` và `model.config` cho từng role:
- doctor dùng visual `Scrubs`.
- nurse dùng visual `Nurse`.
- patient dùng visual `ElderMalePatient`.
- visitor dùng visual `FemaleVisitor`.
- Có cylinder body collision, wheel links, wheel joints, DiffDrive plugin.

### Lý do thay đổi
Đây là hướng thử nghiệm ban đầu để có collision và điều khiển bằng velocity giống robot.

### Phần code quan trọng nhất
```xml
<plugin filename="libgz-sim-diff-drive-system.so" name="gz::sim::systems::DiffDrive">
  <left_joint>left_wheel_joint</left_joint>
  <right_joint>right_wheel_joint</right_joint>
  <wheel_separation>0.44</wheel_separation>
  <wheel_radius>0.14</wheel_radius>
  <topic>cmd/vel</topic>
</plugin>
```

### Cách kiểm tra thay đổi hoạt động
Bản cuối không dùng các model này trong runtime. Nếu muốn test riêng:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ros2 run ros_gz_sim create -world map -name test_semantic_ped \
 -file /workspace/install/subt_cave_sim/share/subt_cave_sim/models/semantic_pedestrian_doctor/model.sdf \
 -x 0 -y 0 -z 0"
```

### Lỗi có thể xảy ra nếu file này sai
- Nếu ai đó quay lại dùng các model này, người có thể nghiêng/ngã hoặc trôi không ổn định.
- Có thể sinh topic Gazebo không khớp với ROS topic nếu bridge không cấu hình.

### Cách rollback thủ công
- Xóa 4 thư mục này nếu không muốn giữ artifact thử nghiệm.
- Bản cuối không phụ thuộc chúng.

---

## 8. `THAY_DOI_HETHONG.md`

### Đường dẫn file
`THAY_DOI_HETHONG.md`

### Mục đích ban đầu
Nhật ký thay đổi hệ thống hiện có của project.

### Nội dung đã thay đổi
Thêm các section:
- Section 14: lịch sử thử nghiệm semantic scene bằng `actor + *_blocker`.
- Section 15: chuyển sang một entity `visual+collision`, bỏ blocker.
- Section 16: quy trình debug ưu tiên và health-check.

### Lý do thay đổi
Người sau cần hiểu vì sao không dùng actor+blocker nữa, và nếu lỗi quay lại thì debug theo thứ tự nào.

### Phần code/tài liệu quan trọng nhất
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

### Cách kiểm tra thay đổi hoạt động
Mở file và tìm:
```bash
grep -n "Khóa quy trình debug Semantic Pedestrians" THAY_DOI_HETHONG.md
```

### Lỗi có thể xảy ra nếu file này sai
- Người sau đọc nhầm Section 14 là kiến trúc cuối và quay lại `*_blocker`.
- Quy trình debug thiếu `DOMAIN_ID=0`, dẫn tới hiểu nhầm là topic không tồn tại.

### Cách rollback thủ công
- Xóa các section 14, 15, 16 nếu rollback toàn bộ semantic scene.
- Không ảnh hưởng runtime.

---

## Danh sách lệnh chạy simulator

### Chạy Hospital với semantic scene
```bash
cd /home/dat-tufdash/document/AI_20K/project_VLM/new_github/unified_autonomy_stack

export DOMAIN_ID=0
export DISPLAY=:0
export C2_GZ_WORLD=hospital
export C2_SEMANTIC_SCENE=true

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up -d --force-recreate ros2_launch_ugv_sim
```

### Chạy foreground để xem log trực tiếp
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up --force-recreate ros2_launch_ugv_sim
```

### Tắt semantic scene
```bash
export C2_GZ_WORLD=hospital
export C2_SEMANTIC_SCENE=false

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up -d --force-recreate ros2_launch_ugv_sim
```

### Build lại package sau khi sửa code
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"source /opt/ros/humble/setup.bash && cd /workspace && colcon build --packages-select robot_bringup --symlink-install"
```

---

## Danh sách lệnh debug ROS/Gazebo

### Kiểm tra semantic scene có bật
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  logs --tail=300 ros2_launch_ugv_sim | grep "semantic_scene=true"
```

### Kiểm tra process spawner
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ps -ef | grep -E 'semantic_scene_spawner|ros2 launch|ruby.*gz' | grep -v grep"
```

### Đọc health report
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"cat /tmp/c2_semantic_scene_health.log 2>/dev/null || echo 'no health report yet'"
```

### Kiểm tra đủ topic pedestrian
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"export DOMAIN_ID=0; source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && ros2 topic list | grep ped_ | sort"
```

### Kiểm tra không còn blocker
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep 'name: \"ped_.*blocker' || true"
```

### Kiểm tra người có di chuyển
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'; sleep 2; gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'"
```

### Kiểm tra runtime SDF mới nhất
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ls -td /tmp/c2_semantic_scene_* | head -1 | xargs -I{} sh -c 'echo {}; sed -n \"1,100p\" {}/ped_doctor_01.sdf'"
```

### Kiểm tra log lỗi thường gặp
```bash
docker logs --tail 300 unified_autonomy_stack-ros2_launch_ugv_sim-1 | \
  grep -E "SEMANTIC_HEALTH|Command failed|Traceback|Exception|ODE Message|blocker|actor\\+blocker"
```

---

## Sơ đồ luồng dữ liệu từ Gazebo đến robot movement

```text
hospital.sdf
  |
  v
Gazebo Harmonic world /world/map
  |
  |  sensor data
  |  /world/map/model/smb_arl_*/link/base_link/sensor/rgb_cam/image
  |  /world/map/model/smb_arl_*/link/base_link/sensor/depth_cam/depth_image
  |  /world/map/model/smb_arl_*/link/base_link/sensor/lidar/scan/points
  v
ros_gz_bridge / ugv_topics.launch.xml
  |
  v
ROS 2 robot topics
  |
  |  point cloud
  v
pc_sparsify.py
  |
  |  /smb_arl_*/lidar/points_downsampled
  v
Planner / navigation stack
  |
  |  /smb_arl_*/gbplanner_path
  v
ugv_gz/path_tracker.py
  |
  |  /smb_arl_*/cmd/vel
  v
Gazebo robot model movement
```

Semantic scene side path:
```text
hospital_semantic_scene.yaml
  |
  v
semantic_scene_spawner.py
  |
  | spawn signs/static obstacles/ped_*
  | set_pose ped_* via /world/map/set_pose
  | publish debug /model/ped_*/cmd/vel
  v
Gazebo world /world/map
  |
  | pedestrians are visible/collidable objects in robot sensors
  v
Robot perception/navigation sees semantic obstacles
```

Important:
- `ped_*` movement is kinematic through Gazebo `set_pose`, not through DiffDrive.
- `/model/ped_*/cmd/vel` is debug/telemetry only in the final architecture.
- Robot movement still goes through normal robot `/smb_arl_*/cmd/vel`.

---

## Cập nhật route an toàn ngày 2026-07-01

Sau khi đối chiếu lại changelog, docs luồng chính và bố cục Hospital world, vùng sửa được giới hạn ở:
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`: chỉnh dữ liệu spawn/waypoint/tốc độ.
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`: chỉ giữ guard/debug nếu cần, không đổi kiến trúc.

Không sửa controller, planner, bridge, Docker hay base `hospital.sdf` trong lần route-tuning này, để tránh làm thay đổi luồng robot chính.

Nguyên tắc route mới:
- Mỗi người vẫn là một entity duy nhất `ped_*` có cả visual mesh và collision cylinder trong cùng link.
- Không tạo `ped_*_blocker`.
- Không dùng actor+blocker, tránh lỗi viên nhộng và visual/collision lệch nhau.
- Waypoint được giữ thành các đoạn ngắn theo trục hành lang/lobby, tránh các đoạn chéo dài xuyên phòng.
- Route tránh vùng quầy tiếp tân trung tâm, cụm ghế chờ, drawer/furniture và các phòng có tường dày.

Route hiện tại:
- `ped_doctor_01`: vòng khám phía tây, đi giữa `(-6.6,-4.4)`, `(-4.4,-4.4)`, `(-4.4,-1.7)`, `(-6.6,-1.7)`.
- `ped_doctor_02`: vòng khám phía đông, đi giữa `(4.4,-4.4)`, `(6.5,-4.4)`, `(6.5,-1.7)`, `(4.4,-1.7)`.
- `ped_nurse_01`: tuần tra reception phía tây, đi giữa `(-4.4,2.9)`, `(-4.4,5.1)`, `(-2.4,5.1)`, `(-2.4,2.9)`.
- `ped_nurse_02`: tuần tra reception phía đông, đi giữa `(2.4,2.9)`, `(2.4,5.1)`, `(4.4,5.1)`, `(4.4,2.9)`.
- `ped_patient_01`: đi chậm trước khu ghế chờ phía tây, `y=4.8..5.2`, tránh hàng ghế ở `y≈6.5..8.0`.
- `ped_patient_02`: đi chậm trước khu ghế chờ phía đông, `x=5.5..7.3`, `y=4.8..5.2`, tránh hàng ghế ở `y≈6.6..8.2` và rack phía đông.
- `ped_patient_03`: đi ngắn vùng khám trung tâm dưới lobby, `x=-1.7..1.7`, `y=-3.5..-2.3`.
- `ped_visitor_01`: khách đi phía tây dưới hàng ghế, `x=-8.4..-4.4`, `y=3.8..4.6`.
- `ped_visitor_02`: khách đi phía đông dưới hàng ghế, `x=4.4..7.3`, `y=3.8..4.6`, lùi vào trong để tránh StorageRack gần `x≈9.1`.
- `ped_visitor_03`: khách đi dọc lane phía đông, `x=4.6`, `y=-9.2..3.4`.

Kiểm tra nhanh sau route-tuning:
```bash
python3 -m py_compile workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py

python3 - <<'PY'
import yaml
from pathlib import Path
p = Path("workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml")
data = yaml.safe_load(p.read_text())
print(data["world_name"], len(data["pedestrians"]))
for ped in data["pedestrians"]:
    print(ped["name"], ped["task"], ped["start"], ped["waypoints"])
PY
```

Sau khi restart simulator, health report vẫn phải là:
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

Clearance check tĩnh sau lần chỉnh này:
- YAML parse và `semantic_scene_spawner.py` compile: pass.
- Không có pedestrian trùng tên hoặc tên chứa `blocker`: pass.
- Không có route ra ngoài vùng làm việc Hospital chính: pass.
- Khoảng cách gần nhất từ route tới object pose trong `hospital.sdf`: tối thiểu khoảng `1.4m`, đủ để tránh các cụm ghế/rack/drawer trong kiểm tra tĩnh.

---

## Mở rộng mật độ người và vật cản ngày 2026-07-01

Mục tiêu:
- Tăng scene từ 10 lên 20 người động.
- Tăng vật cản semantic từ 5 lên 15 vật tĩnh.
- Giữ nguyên kiến trúc ổn định: mỗi người là một entity duy nhất `ped_*` có visual mesh và cylinder collision trong cùng link; không quay lại `ped_*_blocker`.
- Route đặt theo lane ngắn trong lobby/hành lang, tránh nối chéo xuyên phòng hoặc sát cụm furniture.

File sửa chính:
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`

Người mới thêm:
- `ped_doctor_03`: bác sĩ đi vòng ngắn khu ward tây.
- `ped_doctor_04`: bác sĩ đi vòng ngắn khu ward đông.
- `ped_nurse_03`: y tá kiểm tra supply phía tây.
- `ped_nurse_04`: y tá kiểm tra supply phía đông.
- `ped_patient_04`: bệnh nhân đi chậm hành lang thấp phía tây.
- `ped_patient_05`: bệnh nhân đi chậm hành lang thấp phía đông.
- `ped_patient_06`: bệnh nhân đi chậm lane reception phía tây.
- `ped_visitor_04`: khách đi từ entry tây vào waiting lane.
- `ped_visitor_05`: khách đi từ entry đông vào waiting lane.
- `ped_visitor_06`: khách đi ngang khu lobby phía nam.

Vật cản tĩnh mới thêm:
- `semantic_hall_cart_03`
- `semantic_hall_cart_04`
- `semantic_hall_wheelchair_01`
- `semantic_hall_wheelchair_02`
- `semantic_hall_ivstand_01`
- `semantic_hall_ivstand_02`
- `semantic_hall_chair_02`
- `semantic_hall_chair_03`
- `semantic_hall_bp_cart_01`
- `semantic_hall_bp_cart_02`

Điều chỉnh tránh va/sát tuyến:
- `semantic_bed_table_01` được đẩy sang vùng ward đông rõ hơn tại `(9.1, -12.8)`.
- `semantic_hall_chair_03` được đẩy từ `(4.2, -8.7)` sang `(3.1, -8.7)` vì route `ped_visitor_03` đi dọc lane `x=4.6`; khoảng cách tĩnh tăng từ khoảng `0.4m` lên khoảng `1.5m`.
- Một số route người phía đông/tây được giữ thành vòng ngắn theo trục x/y để giảm rủi ro xuyên tường khi quan sát UI từ trên cao.

Kiểm tra tĩnh đã chạy:
```bash
python3 -m py_compile workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py
```

Kết quả YAML:
```text
room_signs 5
static_obstacles 15
pedestrians 20
PASS
```

Kết quả clearance check:
```text
checked_static_points 15
issues
PASS 0
```

Kiểm tra runtime đã chạy sau restart simulator:
```text
Semantic scene active: 20 moving pedestrians, 15 static obstacles, 5 room signs.
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

Kiểm tra topic:
```text
20 /tmp/ped_topics.txt
```

Kiểm tra movement:
- `ped_doctor_03` đổi pose trong `/world/map/pose/info` sau 2 giây, ví dụ `y=-9.77` sang `y=-9.20`.

Lưu ý vận hành:
- Các người động được di chuyển kinematic bằng `/world/map/set_pose`, không tự né nhau như social-force.
- Collision cylinder đi cùng visual trong cùng entity, nên robot/sensor có vật cản vật lý nhẹ để tránh.
- Vì route đã tách lane, không kỳ vọng người tự xử lý nếu người dùng tự sửa route cho hai pedestrian cắt nhau.

---

## Phân bố lại người về phía sau và giảm tốc ngày 2026-07-01

Mục tiêu:
- Giảm hiện tượng người tập trung ở front/lobby.
- Đưa một nhóm người xuống nửa sau bệnh viện (`y < -12`) theo vai trò.
- Giữ `BedTable`/giường-vật-cản ở `static_obstacles`, không đưa vào `pedestrians`.
- Giảm tốc từng người theo mức khác nhau, cao nhất chỉ `0.32m/s`, thấp hơn 2/3 tốc độ cao nhất cũ.
- Không bật lại actor animation vì yêu cầu ổn định visual+collision được ưu tiên hơn.

File sửa:
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
- `docs/engineering_map/*` được regenerate bằng `docs/engineering_map/generate_engineering_map.py`.

Nhóm người được đưa xuống nửa sau:
- `ped_visitor_03`: chuyển từ lane lobby dọc phía đông sang `rear_central_hall_visit_slow_walk`, đi trong vùng `x=5.0..5.8`, `y=-15.6..-20.6`.
- `ped_doctor_03`: chuyển sang `rear_west_ward_doctor_round`, vùng `x=-9.2..-7.8`, `y=-13.2..-15.6`.
- `ped_doctor_04`: chuyển sang `rear_east_ward_doctor_round`, vùng `x=6.9..8.2`, `y=-15.2..-18.2`.
- `ped_nurse_03`: chuyển sang `rear_west_supply_check`, vùng `x=-10.0..-8.8`, `y=-17.0..-18.5`.
- `ped_nurse_04`: chuyển sang `rear_east_supply_check`, vùng `x=7.7..9.2`, `y=-18.8..-20.1`.
- `ped_patient_04`: chuyển sang `rear_west_patient_slow_walk`, vùng `x=-6.6..-5.3`, `y=-18.8..-20.2`.
- `ped_patient_05`: chuyển sang `rear_east_patient_slow_walk`, vùng `x=6.2..7.3`, `y=-21.4..-22.6`.
- `ped_visitor_06`: chuyển sang `rear_service_corridor_visit`, vùng `x=2.2..3.8`, `y=-24.2..-27.2`.

Tốc độ mới:
- Doctor: khoảng `0.29..0.32m/s`.
- Nurse: khoảng `0.24..0.25m/s`.
- Patient: khoảng `0.13..0.18m/s`.
- Visitor: khoảng `0.21..0.28m/s`.

Kết quả kiểm tra tĩnh:
```text
PASS counts speeds rear_starts 20 15 5 0.32 8
PASS 0
```

Ý nghĩa:
- 20 người, 15 vật tĩnh, 5 biển phòng.
- Max speed `0.32m/s`.
- 8 người có spawn ở nửa sau bệnh viện.
- Không có route sát object center dưới `0.75m`.
- Không có cặp route sát nhau dưới `0.55m`.

Về animation:
- Chưa bật animation actor cho nhóm `ped_*` trong lần này.
- Lý do: actor animation từng tạo đúng các lỗi cần tránh: visual/collision tách nhau, `*_blocker`, viên nhộng, actor không có collision vật lý sạch.
- Kiến trúc hiện tại vẫn giữ một entity `ped_*` duy nhất với visual mesh + cylinder collision trong cùng link; đây là lựa chọn ổn định hơn cho robot tránh vật cản.

---

## Danh sách topic chính và ý nghĩa

### Gazebo world topics
- `/world/map/pose/info`
  - Pose của models trong world. Dùng để kiểm `ped_*` có tồn tại và di chuyển.
- `/world/map/clock`
  - Simulation clock.
- `/world/map/stats`
  - Thống kê world/sim.
- `/world/map/scene/info`
  - Scene graph lớn, nặng; chỉ dùng khi cần debug sâu.

### Semantic pedestrian debug topics
- `/model/ped_doctor_01/cmd/vel`
- `/model/ped_doctor_02/cmd/vel`
- `/model/ped_doctor_03/cmd/vel`
- `/model/ped_doctor_04/cmd/vel`
- `/model/ped_nurse_01/cmd/vel`
- `/model/ped_nurse_02/cmd/vel`
- `/model/ped_nurse_03/cmd/vel`
- `/model/ped_nurse_04/cmd/vel`
- `/model/ped_patient_01/cmd/vel`
- `/model/ped_patient_02/cmd/vel`
- `/model/ped_patient_03/cmd/vel`
- `/model/ped_patient_04/cmd/vel`
- `/model/ped_patient_05/cmd/vel`
- `/model/ped_patient_06/cmd/vel`
- `/model/ped_visitor_01/cmd/vel`
- `/model/ped_visitor_02/cmd/vel`
- `/model/ped_visitor_03/cmd/vel`
- `/model/ped_visitor_04/cmd/vel`
- `/model/ped_visitor_05/cmd/vel`
- `/model/ped_visitor_06/cmd/vel`

Ý nghĩa:
- Debug velocity do `semantic_scene_spawner.py` publish.
- Không điều khiển Gazebo pedestrian trong bản cuối.
- Dùng để xác nhận node semantic control loop vẫn chạy.

---

## 20. Khôi phục/giữ vật tĩnh và sửa lỗi "giường bệnh di chuyển"

**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Người dùng thấy ghế/monitor/vật cản tĩnh như bị mất, trong khi health-check cũ chỉ xác nhận pedestrian nên khó debug.
- Nhóm `patient` dùng visual `ElderMalePatient`; asset này là bệnh nhân nằm trên giường, làm các patient động nhìn như giường bệnh đang di chuyển.
- Cần thêm vật tĩnh ở phía sau map nhưng không biến giường/bed-table thành pedestrian.

**File đã sửa:**
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Role `patient` đổi sang visual/model `PatientFSit`.
  - Health-check giờ kiểm cả `pedestrians`, `static_obstacles`, `room_signs`.
  - PASS mới có dạng `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=20 room_signs=5 mode=visual+collision no_blockers=true`.
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Giữ toàn bộ 15 vật tĩnh hành lang đã ổn trước đó.
  - Thêm 5 vật tĩnh phía sau map: `semantic_rear_cart_05`, `semantic_rear_wheelchair_03`, `semantic_rear_monitor_02`, `semantic_rear_chair_04`, `semantic_rear_ivstand_03`.
- `../docs/engineering_map/generate_engineering_map.py`
  - Mapping role `patient` đổi sang `PatientFSit` để bản đồ kỹ thuật khớp simulator.
- `docs/engineering_map/hospital_engineering_map.*`
  - Regenerate lại sau khi đổi model patient và thêm vật tĩnh phía sau.

**Kết quả runtime đã kiểm tra:**
```text
Semantic scene active: 20 moving pedestrians, 20 static obstacles, 5 room signs.
SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=20 room_signs=5 mode=visual+collision no_blockers=true
```

**Ghi chú quan trọng:**
- `semantic_bed_table_01` vẫn ở `static_obstacles`; pose chỉ có dao động z rất nhỏ do physics settling, không có route/controller nào điều khiển nó.
- Các patient động hiện dùng visual `PatientFSit`, nên không còn dùng asset giường bệnh `ElderMalePatient` cho người đang đi.

---

## 21. Thêm monitor/ghế hành lang và chuẩn bị thử nghiệm animation actor có rollback

**Thời điểm:** 2026-07-02.

**Lý do thực hiện:**
- Cần thêm monitor và ghế ở hành lang, không đụng vào pedestrian/route/tốc độ đang chạy ổn.
- Cần một cách thử animation kiểu `male_visitor` trên một người mới thêm, nhưng có undo rõ ràng để không làm hỏng scene ổn định.

**File đã sửa:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Tăng `static_obstacles` từ 20 lên 26.
  - Thêm 6 vật tĩnh:
    - `semantic_hall_monitor_03`
    - `semantic_hall_chair_05`
    - `semantic_hall_monitor_04`
    - `semantic_hall_chair_06`
    - `semantic_rear_monitor_03`
    - `semantic_rear_chair_05`
  - Thêm block `animation_experiment` mặc định `enabled: false`, target thử nghiệm là `ped_visitor_06`.
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Thêm nhánh opt-in cho animated actor experiment.
  - Khi tắt, hành vi cũ giữ nguyên: mỗi `ped_*` là một entity có visual mesh + collision cùng link.
  - Khi bật cho một target, spawner sinh:
    - `ped_visitor_06`: collision proxy vô hình, vẫn được kinematic controller cập nhật pose để robot tránh vật lý.
    - `ped_visitor_06_actor`: actor visual có script animation walking theo cùng trajectory.

**Undo rõ ràng:**
```yaml
animation_experiment:
  enabled: false
```

Chỉ cần để `enabled: false` rồi restart simulator là quay lại đường ổn định, không có actor visual thử nghiệm.

**Cách bật thử nghiệm một người:**
```yaml
animation_experiment:
  enabled: true
  targets: [ped_visitor_06]
```

**Kết quả thử runtime ngày 2026-07-02:**
- Đã bật tạm `enabled: true` cho `ped_visitor_06`, build `robot_bringup`, restart `ros2_launch_ugv_sim`.
- Service `ros2_launch_ugv_sim` bị rơi trước khi có health report ổn định.
- Đã rollback ngay về `enabled: false` và restart lại scene ổn định.
- Sau rollback health pass:
```text
SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true
```
- Không thấy entity `ped_visitor_06_actor` hoặc `ped_visitor_06_blocker` sau rollback.

**Rủi ro đã khoanh vùng:**
- Gazebo actor có animation đẹp nhưng không cung cấp collision vật lý sạch như model thường.
- Vì vậy collision được giữ ở proxy riêng cùng tên `ped_visitor_06`, còn actor chỉ là visual.
- Có thể có lệch nhỏ giữa actor visual và collision proxy do actor script và kinematic controller là hai cơ chế khác nhau; nếu thấy lệch, rollback bằng `enabled: false`.
- Hiện chưa khuyến nghị bật actor experiment trong demo chính; giữ mặc định `enabled: false`.

**Kiểm tra đã chạy:**
```text
static_obstacles 26
pedestrians 20
route_center_issues_under_0.75m 0
```

### Robot control topics
- `/smb_arl_1/cmd/vel`, `/smb_arl_2/cmd/vel`, `/smb_arl_3/cmd/vel`
  - Velocity command cho robot.
- `/smb_arl_1/odom`, `/smb_arl_2/odom`, `/smb_arl_3/odom`
  - Odometry của robot.
- `/smb_arl_1/gbplanner_path`, `/smb_arl_2/gbplanner_path`, `/smb_arl_3/gbplanner_path`
  - Path planner output, được `path_tracker.py` theo dõi.

### Robot perception topics
- `/smb_arl_*/lidar/points`
  - Point cloud gốc.
- `/smb_arl_*/lidar/points_downsampled`
  - Point cloud sau `pc_sparsify.py`.
- `/world/map/model/smb_arl_*/link/base_link/sensor/rgb_cam/image`
  - Gazebo RGB camera stream.
- `/world/map/model/smb_arl_*/link/base_link/sensor/depth_cam/depth_image`
  - Gazebo depth image.
- `/world/map/model/smb_arl_*/link/base_link/sensor/lidar/scan/points`
  - Gazebo lidar points.

### TF topics
- `/tf`
  - Dynamic transforms.
- `/tf_static`
  - Static transforms, gồm map -> odom và camera optical transforms trong launch.
