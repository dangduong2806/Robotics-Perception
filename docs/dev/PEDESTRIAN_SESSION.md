# Pedestrian Runtime Session

## Current Goal

Convert hospital semantic pedestrians from static models moved by `/world/<world>/set_pose` into runtime dynamic physics pedestrians that:

- block the robot physically
- keep existing semantic scene YAML roles, labels, speeds, waypoints, and spawn logic
- preserve perception-facing names and labels
- avoid old failures: disappearing additions, capsule-only visuals, visual/collision drift, missing collisions, and unstable simulator startup

## Repository State Snapshot

Commands requested at session restore:

- `git status --short` shows a dirty tree with unrelated modified files plus semantic-scene additions.
- `semantic_scene_spawner.py` is currently untracked, so `git diff -- unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py` prints no diff even though this file contains the current pedestrian implementation.
- `ugv_sim.launch.xml` is tracked and modified.
- Latest commit: `77259473 fix motion for user chat workflow`.

Relevant dirty files:

- `src/backend/api.py` modified so API-spawned robots start on the first straight segment of `ped_doctor_01`
- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py` untracked, current pedestrian runtime implementation
- `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml` tracked, modified
- `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml` untracked
- `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/semantic_scene.launch.xml` untracked
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_*` untracked model directories
- `unified_autonomy_stack/CHANGELOG_SEMANTIC_SCENE.md` untracked
- `unified_autonomy_stack/THAY_DOI_HETHONG.md` modified

Do not rollback unrelated dirty files.

## Completed Work

- Changed pedestrian runtime away from static model plus `/world/map/set_pose`.
- Reused project pedestrian model families:
  - `semantic_pedestrian_doctor`
  - `semantic_pedestrian_nurse`
  - `semantic_pedestrian_patient`
  - `semantic_pedestrian_visitor`
- Tried dynamic DiffDrive pedestrians first.
- Added spawn retry and health checks in `semantic_scene_spawner.py`.
- Added validation for canonical link, visual, collision, and inertial.
- Added 20 pedestrian semantic scene setup with existing roles, speeds, and waypoint data.
- Added static hallway and rear obstacles separately; do not remove them.
- Reworked current implementation toward dynamic `VelocityControl` pedestrians.
- Removed the previous 20 per-pedestrian bridge-process approach.
- Current spawner publishes directly to Gazebo transport cmd topics while also keeping ROS topic publishers for compatibility.
- Fixed Gazebo world launch path in `ugv_sim.launch.xml` to load the hospital world through package share:
  - from relative `worlds/$(var world).sdf`
  - to `$(find-pkg-share subt_cave_sim)/worlds/$(var world).sdf`
- Build passed after the launch-path fix.

## Tried And Rejected

- Static model plus `set_pose`:
  - rejected because robot can pass through or contact behavior is not physically reliable.
- Animated actor for one pedestrian:
  - rejected for now because earlier testing destabilized `ros2_launch_ugv_sim` before health became stable.
- Dynamic DiffDrive wheel chassis:
  - rejected for current direction because many pedestrian models tilted or rolled.
  - lowering COM plus damping improved tilt but waypoints still did not execute reliably.
- Returning to static teleport:
  - explicitly not allowed for the next step.

## Files Changed

Main runtime file:

- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`

Current known behavior:

- Generates dynamic pedestrian SDFs from existing semantic pedestrian models.
- Replaces DiffDrive plugin with `libgz-sim-velocity-control-system.so`.
- Uses absolute `/model/<ped>/cmd/vel` topics.
- Removes wheel links and joints from runtime pedestrian SDFs.
- Keeps human visual, canonical collision, and inertial data on the canonical link.
- Sets canonical link gravity false for stability.
- Publishes Gazebo `Twist` messages directly through Gazebo Python transport.
- Publishes ROS `Twist` as compatibility telemetry.

Launch file:

- `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`

Current known behavior:

- Adds semantic scene launch arguments.
- Includes `semantic_scene.launch.xml` when enabled.
- Uses an absolute package-share world path so `hospital.sdf` actually loads.

## Last Runtime State

After build and clean restart:

- Gazebo loaded:
  - `/workspace/install/subt_cave_sim/share/subt_cave_sim/worlds/hospital.sdf`
- World services and topics existed:
  - `/world/map/control`
  - `/world/map/pose/info`
  - `/world/map/stats`
- Semantic scene health passed:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
- `pose/info` contained 20 `ped_*` model entities.
- Gazebo server log contained 20 `VelocityControl subscribing to twist messages on ...` entries.
- Gazebo topic list contained 20 `/model/ped_*/cmd/vel` topics.
- All 20 cmd topics emitted real `Twist` messages.
- Example `ped_doctor_01` command sample:
  - `linear.x: 0.32`
  - small `angular.z` correction
- `world/map/stats` was responsive after the world-path fix.

## Current Blocker

The first collision test pass has completed, but contact-level proof is still limited.

Current evidence proves:

- scene loads
- 20 pedestrian entities exist
- 20 VelocityControl subscribers exist
- 20 command topics are active
- semantic health passes

Current evidence now proves:

- hospital semantic scene can stay up with dynamic `VelocityControl` pedestrians
- 20 pedestrian entities exist in `pose/info`
- 20 `/model/ped_*/cmd/vel` topics exist and publish `Twist`
- `/world/map/stats` remains responsive
- a real `smb_arl` test robot can be spawned on the first straight segment of `ped_doctor_01`
- with the robot at `(-6.52, -4.4)`, `ped_doctor_01` stayed close to the robot at `0.448-0.470 m` for 20 seconds
- the test robot did not move under pedestrian interaction: `robot_xy_move=0.000`
- `ped_doctor_01` did not pass through the robot during that 20 second sample: `ped_xy_move=0.022`
- the temporary robot was removed after the test: `remaining_robot_count=0`

Current evidence does not yet directly prove:

- contact solver pair data between robot and pedestrian
- visual/collision alignment during collision is acceptable

Important observed limitation:

- `xwd` screenshot capture failed with `BadMatch`, and `/gui/screenshot` returned `data: true` but did not write the requested file.
- Gazebo did not expose a `/world/map/contacts` stream in this run.
- Console logs contained repeated `The geometry element of collision [collision] couldn't be created` messages and ODE `Trimesh-trimesh contact hash table bucket overflow` messages after robot/collision testing. This needs targeted follow-up before claiming full physics correctness.

## Exact Next Step

Do not audit from scratch.

Next work should be:

1. Read this file.
2. Confirm current git diff only enough to avoid touching unrelated changes.
3. Investigate the collision geometry warning for generated dynamic pedestrians.
4. Strengthen the health check so it verifies collision geometry was actually created, not only that `<collision>` exists in SDF.
5. Add a reliable screenshot or scene-state capture path if visual evidence is required.
6. Repeat collision test after collision-geometry verification.

Do not return to set_pose.
Do not return to DiffDrive wheel chassis unless new evidence clearly requires it.
Do not redesign the whole pedestrian system.

## Latest Runtime Evidence

Scene verification before collision test:

- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
- `ped_entities=20`
- `ped_cmd_topics=20`
- all 20 cmd topics emitted non-empty `Twist`
- example `ped_doctor_01`: `linear.x=0.32`, small `angular.z`
- `/world/map/stats` responsive, RTF around `0.06-0.18`

Collision test samples:

- Robot first placed at `(-5.2, -4.4)` on the first route segment. No collision occurred within 20 seconds; distance stayed around `1.37 m`.
- Robot then placed at `(-6.52, -4.4)` on the same segment, close to the current `ped_doctor_01` pose.
- 20 second summary:
  - `min_dist=0.448`
  - `max_dist=0.470`
  - `final_dist=0.470`
  - `robot_xy_move=0.000`
  - `ped_xy_move=0.022`
- Interpretation: `ped_doctor_01` did not pass through the stationary robot in this test, but direct contact-solver proof is unavailable and collision geometry warnings remain unresolved.

Rerun on 2026-07-02:

- Scene was still running without restart.
- Health/log/topic checks matched the prior run:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
  - `ped_entities=20`
  - `ped_cmd_topics=20`
  - `active_cmd_topics=20`
  - `/world/map/stats` responsive, sample `real_time_factor=0.15385363349972092`
- Spawned `smb_arl_collision_test` again at `(-6.52, -4.4, z=0.5)` on the first straight segment of `ped_doctor_01`.
- 20 second rerun summary:
  - `min_dist=0.369`
  - `max_dist=0.410`
  - `final_dist=0.410`
  - `robot_xy_move=0.000`
  - `ped_xy_move=0.053`
- Rerun interpretation: result is consistent with the previous test. The pedestrian did not pass through the stationary robot; the robot stayed fixed; pedestrian motion remained very small near the robot.
- Temporary robot was removed after rerun: `remaining_robot_count=0`.

Backend spawn update:

- `src/backend/api.py` now spawns API robots on the first straight segment of `ped_doctor_01`:
  - robot 1: `(-6.52, -4.40, z=0.5, yaw=0.0)`
  - robot 2: `(-5.92, -4.40, z=0.5, yaw=0.0)`
  - robot 3: `(-5.32, -4.40, z=0.5, yaw=0.0)`
- This is intended for self-testing collision behavior through the normal robot spawn flow.
