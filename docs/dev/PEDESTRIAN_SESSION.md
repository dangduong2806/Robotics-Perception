# Pedestrian Runtime Session

## Current Goal

Convert hospital semantic pedestrians from static models moved by `/world/<world>/set_pose` into runtime dynamic physics pedestrians that:

- block the robot physically
- keep existing semantic scene YAML roles, labels, speeds, waypoints, and spawn logic
- preserve perception-facing names and labels
- avoid old failures: disappearing additions, capsule-only visuals, visual/collision drift, missing collisions, and unstable simulator startup

Current task: route-first pedestrian motion fix while preserving the existing collision blocking behavior.

Current hypothesis: the generated runtime SDF body/link/collision/visual alignment causes the dynamic body to pitch, sink below floor level, and convert valid `VelocityControl` commands into almost no XY motion.

Next exact step: verify and minimally adjust `ped_doctor_01` route before trying any SDF normalization.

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

## Motion Fix Attempt - 2026-07-02

Completed:

- Read `PEDESTRIAN_SESSION.md`, `PEDESTRIAN_COLLISION_FIX_NOTES.md`, and engineering map artifacts.
- Checked `ped_doctor_01` route against `hospital_engineering_map.json`.
- `ped_doctor_01` route points are `(-6.6,-4.4) -> (-4.4,-4.4) -> (-4.4,-1.7) -> (-6.6,-1.7)`.
- Route clearance check, excluding semantic pedestrians themselves:
  - segment 1 nearest non-ped collision: none within `1.2 m`
  - segment 2 nearest non-ped collision: `aws_robomaker_residential_PortraitE_02_5` at about `1.0 m`
  - segment 3 nearest non-ped collision: none within `1.2 m`
- No YAML waypoint change was made because the route does not cut a wall/object and already has enough clearance for the `0.34 m` pedestrian radius.
- Removed the previous scoped `ped_doctor_01` runtime SDF normalization patch so the next test follows the route-first order requested by the user.
- Restarted hospital semantic scene and confirmed `ped_doctor_01` pose, `/model/ped_doctor_01/cmd/vel`, and Twist traffic exist.
- Ran 20 second route-only motion test for `ped_doctor_01`.

Validation so far:

- `python3 -m py_compile unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py` passed.
- Route-only motion test summary:
  - `total_xy_displacement=0.0785 m`
  - `z_min=-0.1038`, `z_max=-0.0512`
  - `max_abs_roll=0.0445`, `max_abs_pitch=0.3738`
  - `yaw_span=0.2839`
  - `cmd_nonzero=34/40`, final command `linear.x=0.320`, `angular.z=0.000`
- Applied scoped Task 3 runtime SDF normalization for `ped_doctor_01` only:
  - `base_link` pose normalized to `0 0 0 0 0 0`
  - `body_collision` pose normalized to `0 0 height/2 0 0 0`
  - `human_visual` pose normalized to `0 0 0 0 0 0`
  - inertial pose normalized to `0 0 height/2 0 0 0`
  - kept `static=false`, canonical `base_link`, `gravity=false`, `body_collision`, visual same parent, and VelocityControl topic unchanged.
- Restarted hospital semantic scene after the scoped SDF change.
- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`.
- Task 4 scoped motion test for `ped_doctor_01` after SDF normalization:
  - `total_xy_displacement=0.0472 m`
  - `z_min=0.0085`, `z_max=0.0128`
  - `max_abs_roll=0.0016`, `max_abs_pitch=0.0098`
  - `yaw_span=0.3250`

## Closed-Loop Controller Fix - 2026-07-02

Current task:

- Convert pedestrian waypoint controller from open-loop internal pose integration to closed-loop control using actual Gazebo pose.

Files changed:

- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`

Completed:

- `_control_loop` now reads actual pedestrian poses from `/world/map/pose/info` each control tick.
- `_command_for_pedestrian` now receives the actual Gazebo pose before computing waypoint distance, desired yaw, yaw error, `linear.x`, and `angular.z`.
- `ped["pose"]` is synced from actual Gazebo pose for compatibility and trace logging.
- Removed the old internal pose integration from `_command_for_pedestrian`; it no longer advances `ped["pose"]` as the primary control source.
- Added lightweight fallback counters/warnings if actual Gazebo pose is temporarily unavailable.
- Kept direct Gazebo `Twist` publishing and the existing dynamic collision mechanism.

Validation:

- `python3 -m py_compile unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py` passed.
- `colcon build --packages-select robot_bringup --symlink-install` passed in `ros2_launch_ugv_sim`.
- Clean restart completed.
- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`.
- `pose/info` contained 20 `ped_*` entities.
- Gazebo topic list contained 20 `/model/ped_*/cmd/vel` topics.
- `/world/map/stats` remained responsive, sample `real_time_factor=0.15423404059409102`.
- 30 second controller trace after the closed-loop fix:
  - `ped_doctor_02`: 175 samples over 29.692s, `max_delta_xy=0.0`, `mean_delta_xy=0.0`, `max_delta_yaw=0.0`, `xy_displacement=0.6663 m`, `cmd_linear_x=0.41`, `actual_speed_avg=0.0230 m/s`, `actual_speed_max=0.1011 m/s`, `max_abs_pitch=0.249`.
  - `ped_visitor_02`: 175 samples over 29.692s, `max_delta_xy=0.0`, `mean_delta_xy=0.0`, `max_delta_yaw=0.0`, `xy_displacement=0.8610 m`, `cmd_linear_x=0.38`, `actual_speed_avg=0.0298 m/s`, `actual_speed_max=0.0866 m/s`, `max_abs_pitch=0.2807`.
  - Before this fix, the same trace showed drift above `0.34 m` within about one second; after this fix, the control pose is synced to actual Gazebo pose for the full trace window.
- Quick collision regression:
  - Spawned temporary `smb_arl_collision_test` from `/workspace/install/ugv_gz/share/ugv_gz/resources/robots/smb_arl/model.sdf` at `(6.35, -4.40, 0.5)` on the `ped_doctor_02` route.
  - 24 samples, 0 pose read failures.
  - `min_dist=0.120`, `max_dist=0.125`, `final_dist=0.125`.
  - `robot_xy_move=0.0006`, `ped_xy_move=0.0049`.
  - Interpretation: the pedestrian did not pass through the stationary test robot during this short regression; both remained effectively blocked/stationary at contact.
  - Removed the temporary robot by entity id after name-based remove initially reported success but left the model visible in `pose/info`.
  - Final cleanup check: `smb_arl_collision_test` count is 0.
- Final post-cleanup check:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`.
  - `ped_entities=20`.
  - `/world/map/stats` responsive, sample `real_time_factor=0.12467761485738252`.

Current blocker:

- No current blocker for the closed-loop controller patch.

Next exact step:

- User visual test in UI, then decide whether to improve low actual speed / pitch separately without changing the collision mechanism.
  - `cmd_nonzero=33/40`, final command `linear.x=0.320`, `angular.z=0.427`

Current blocker:

- Route-only test did not fix motion.
- Scoped SDF normalization fixed body stability (`z`, roll, pitch) for `ped_doctor_01`, but did not restore translation. The model still receives Twist commands and yaws, but barely moves in XY.

Next exact step:

- Debug the VelocityControl translation path for the scoped `ped_doctor_01` model without changing YAML, perception, set_pose, DiffDrive, or collision blocking. Check generated runtime SDF/plugin parameters and whether VelocityControl is applying linear velocity to the model/link as expected.

## Phase 1 Pedestrian Comparison - 2026-07-02

Completed:

- Compared `ped_visitor_02`, `ped_nurse_01`, and `ped_doctor_01` for 20 seconds without changing code/YAML.
- Confirmed current runtime topics exist:
  - `/model/ped_visitor_02/cmd/vel`
  - `/model/ped_nurse_01/cmd/vel`
  - `/model/ped_doctor_01/cmd/vel`
  - `/world/map/pose/info`
  - `/world/map/stats`
- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`.

Runtime motion evidence:

- `ped_visitor_02`:
  - config model `semantic_pedestrian_visitor`, speed `0.28`, start `(4.80,3.60)`, nominal W1 `(6.20,3.60)`
  - runtime first `(4.252,2.218,-0.056)`, last `(4.043,3.311,-0.147)`
  - `disp=1.1129 m` over 20 seconds
  - `z=[-0.147,-0.055]`, `max_roll=0.111`, `max_pitch=0.112`
  - `cmd_nonzero=32/40`, final cmd `(linear.x=0.280, angular.z=0.002)`
  - Conclusion: this pedestrian is moving clearly, although it is not perfectly level and is below zero z.
- `ped_nurse_01`:
  - config model `semantic_pedestrian_nurse`, speed `0.24`, start `(-3.80,2.90)`, nominal W1 `(-3.80,5.10)`
  - runtime first `(-3.547,3.601,-0.050)`, last `(-3.546,3.598,-0.048)`
  - `disp=0.0036 m` over 20 seconds
  - `z=[-0.050,-0.048]`, `max_roll=0.142`, `max_pitch=0.568`
  - `cmd_nonzero=36/40`, final cmd `(linear.x=0.240, angular.z=-0.326)`
  - Conclusion: this pedestrian is receiving commands but is effectively stuck and pitches hard.
- `ped_doctor_01`:
  - config model `semantic_pedestrian_doctor`, speed `0.32`, start `(-6.60,-4.40)`, nominal W1 `(-4.40,-4.40)`
  - runtime first `(-6.827,-4.421,0.067)`, last `(-6.834,-4.413,0.066)`
  - `disp=0.0100 m` over 20 seconds
  - `z=[0.066,0.067]`, `max_roll=0.011`, `max_pitch=0.041`
  - `cmd_nonzero=32/40`, final cmd `(linear.x=0.320, angular.z=0.051)`
  - Conclusion: scoped SDF normalization stabilized roll/pitch/z, but it still does not translate.

Route / clearance evidence from engineering map:

- `ped_visitor_02` YAML route:
  - start `(4.80,3.60)`: wall clearance `0.274 m`, nearest ground obstacle `aws_robomaker_hospital_nursesstation_01_1` clearance `0.617 m`, no ground overlaps
  - W1 `(6.20,3.60)`: wall clearance `0.274 m`, nearest ground obstacle clearance `1.356 m`, no ground overlaps
  - W2 `(7.00,3.60)`: wall clearance `0.274 m`, nearest ground obstacle clearance `1.046 m`, no ground overlaps
  - W3 `(7.00,4.00)`: wall clearance `0.674 m`, nearest ground obstacle clearance `1.168 m`, no ground overlaps
- `ped_nurse_01` YAML route:
  - start `(-3.80,2.90)`: inside coarse wall footprint AABB, wall clearance `-0.340 m`; nearest ground obstacle `Scrubs_3` clearance `1.261 m`; no ground overlaps
  - W1 `(-3.80,5.10)`: wall clearance `1.774 m`; nearest ground obstacle `PotatoChipChair_7` clearance `0.650 m`; no ground overlaps
  - W2 `(-2.20,5.10)`: wall clearance `1.774 m`; nearest ground obstacle clearance `1.866 m`; no ground overlaps
  - W3 `(-2.20,2.90)`: inside coarse wall footprint AABB, wall clearance `-0.340 m`; nearest ground obstacle clearance `1.514 m`; no ground overlaps
- `ped_doctor_01` YAML route:
  - start and W1 have good wall/object clearance.
  - W2 and W3 are inside the same coarse wall footprint AABB, but no ground obstacle overlap.

Model comparison:

- Source SDFs for `semantic_pedestrian_visitor`, `semantic_pedestrian_nurse`, and `semantic_pedestrian_doctor` are structurally the same:
  - canonical `base_link`
  - `static=false`
  - `base_link` pose `0 0 1.0 0 0 0`
  - `body_collision` cylinder radius `0.34`, length `1.45`
  - `human_visual` pose `0 0 -1.0 0 0 0`
  - main differences are visual mesh and mass (`visitor=28`, `nurse=30`, `doctor=32`).
- Generated runtime SDF differs currently because `ped_doctor_01` has scoped normalization:
  - `ped_doctor_01`: normalized link pose/collision/inertial/visual.
  - `ped_nurse_01` and `ped_visitor_02`: still use old generated body layout with link pose `z=1.0`, visual pose `z=-1.0`, inertial pose `z=-0.82`.

Current interpretation:

- `ped_visitor_02` is confirmed to move much better than `ped_nurse_01`.
- `ped_nurse_01` does not overlap any ground-level object according to the engineering map, but its start and final waypoint are inside the coarse wall footprint AABB near the front wall/nurses-station zone.
- `ped_nurse_01` being stuck is plausibly related to spawn/route clearance near that wall footprint region, but this is not proven as the sole cause because `ped_doctor_01` also remains stuck after body normalization even with good start clearance.
- `ped_nurse_01` specifically is not proven to be inside the nurses-station object footprint; nearest ground-level object at YAML start is `Scrubs_3`, not the nurses station.

Files changed:

- `docs/dev/PEDESTRIAN_SESSION.md` only for this Phase 1 record.

Next exact step:

- If continuing with clearance-first, test a minimal temporary `ped_nurse_01` route/spawn adjustment away from the coarse wall footprint AABB, without changing SDF/controller/global architecture.
- If that does not improve motion, rollback the route/spawn test and return to scoped runtime-body/control-path debugging for one pedestrian only.

## Phase 2 Ped Nurse Clearance Test - 2026-07-02

Completed:

- Applied a minimal YAML-only route/spawn test for `ped_nurse_01`.
- Changed only `ped_nurse_01` start and final waypoint y coordinate:
  - start `(-3.80,2.90)` -> `(-3.80,3.80)`
  - W3 `(-2.20,2.90)` -> `(-2.20,3.80)`
- Kept role, model, task, speed, dwell, controller, SDF, perception, and robot pipeline unchanged.
- Built package in container:
  - `colcon build --packages-select robot_bringup --symlink-install`
- Restarted hospital semantic scene cleanly.
- Health after restart:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`

Motion test result for `ped_nurse_01` after route shift:

- Config route after test:
  - start `(-3.80,3.80)`
  - W1 `(-3.80,5.10)`
  - W3 `(-2.20,3.80)`
- Runtime 20 second sample:
  - first `(-3.760,4.579,0.802)`
  - last `(-3.732,5.354,0.757)`
  - `disp=0.7754 m`
  - `z=[0.000,0.842]`
  - `max_roll=0.000`, `max_pitch=0.000`
  - `yaw_span=0.828`
  - `cmd_nonzero=36/40`
  - final cmd `(linear.x=0.240, angular.z=0.544)`
- Interpretation:
  - The route/spawn clearance shift fixed the severe `ped_nurse_01` stuck/tilt symptom for this scoped test.
  - This supports the clearance/spawn hypothesis for `ped_nurse_01`.

Quick collision regression:

- Test 1 robot at `(-3.2,5.1)`:
  - `min_dist=1.100`, `final_dist=1.533`
  - pedestrian moved `0.441 m`
  - robot moved `0.002 m`
  - no direct collision occurred; robot was removed.
- Test 2 robot at `(-4.05,6.70)` near the runtime path:
  - `min_dist=0.587`, `final_dist=0.830`
  - pedestrian moved `0.245 m`
  - robot moved `0.000 m`
  - no pass-through observed, but this still did not create a strong blocking/contact event; robot was removed.

Files changed:

- `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
- `docs/dev/PEDESTRIAN_SESSION.md`

Current blocker:

- `ped_nurse_01` motion improved with the route/spawn clearance test, but collision regression for this specific pedestrian is not yet a direct blocking proof because the quick robot placements did not force a clean pedestrian-robot stop.
- `ped_doctor_01` remains a separate issue: SDF normalization stabilized roll/pitch/z but did not restore translation.

Next exact step:

- For `ped_nurse_01`, run one more targeted collision regression only if needed, placing the robot directly on the confirmed post-shift runtime path while avoiding chairs/walls.
- Do not apply the route change globally.
- Investigate `ped_doctor_01` separately; do not infer its failure from `ped_nurse_01` after the route fix.

## Pedestrian Clearance Fix Rollout - 2026-07-02

Backup:

- Created `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml.before_ped_clearance_fix`.

Scope:

- YAML-only clearance fix.
- No SDF changes.
- No VelocityControl changes.
- No set_pose/DiffDrive rollback.
- Roles, labels/tasks, speeds, dwell values, model families, and perception-facing names were kept.

Changed pedestrian coordinates:

- `ped_doctor_01`
  - W2 `(-4.40,-1.70)` -> `(-4.40,-3.80)`, shift `2.10 m`
  - W3 `(-6.60,-1.70)` -> `(-6.60,-3.80)`, shift `2.10 m`
- `ped_doctor_02`
  - W2 `(6.90,-1.70)` -> `(6.90,-3.80)`, shift `2.10 m`
  - W3 `(5.50,-1.70)` -> `(5.50,-3.80)`, shift `2.10 m`
- `ped_nurse_01`
  - Already changed in Phase 2:
  - start `(-3.80,2.90)` -> `(-3.80,3.80)`, shift `0.90 m`
  - W3 `(-2.20,2.90)` -> `(-2.20,3.80)`, shift `0.90 m`
- `ped_nurse_02`
  - start `(1.80,2.90)` -> `(1.80,3.80)`, shift `0.90 m`
  - W3 `(3.40,2.90)` -> `(3.40,3.80)`, shift `0.90 m`
- `ped_patient_03`
  - start `(-1.70,-3.50)` -> `(-1.70,-3.80)`, shift `0.30 m`
  - W1 `(1.70,-3.50)` -> `(1.70,-3.80)`, shift `0.30 m`
  - W2 `(1.70,-2.30)` -> `(1.70,-4.40)`, shift `2.10 m`
  - W3 `(-1.70,-2.30)` -> `(-1.70,-4.40)`, shift `2.10 m`
- `ped_visitor_04`
  - start `(-7.60,2.20)` -> `(-7.60,3.60)`, shift `1.40 m`
  - W1 `(-6.40,2.20)` -> `(-6.40,3.60)`, shift `1.40 m`
  - W2 `(-6.40,2.80)` -> `(-6.40,4.10)`, shift `1.30 m`
  - W3 `(-7.60,2.80)` -> `(-7.60,4.10)`, shift `1.30 m`
- `ped_visitor_05`
  - start `(5.40,2.00)` -> `(5.40,3.60)`, shift `1.60 m`
  - W1 `(6.60,2.00)` -> `(6.60,3.60)`, shift `1.60 m`
  - W2 `(6.60,2.50)` -> `(6.60,4.10)`, shift `1.60 m`
  - W3 `(5.40,2.50)` -> `(5.40,4.10)`, shift `1.60 m`

Pre-runtime sanity:

- YAML parse passed with `20` pedestrians.
- Post-fix wall AABB check for changed pedestrians found no remaining points inside the coarse wall footprint AABB.

Next exact step:

- Run light runtime sanity: install/share update if needed, restart hospital semantic scene, confirm `SEMANTIC_HEALTH PASS` and 20 pedestrian entities.

Runtime sanity result:

- Built `robot_bringup` in the running container:
  - `colcon build --packages-select robot_bringup --symlink-install`
  - result: package finished successfully.
- Restarted `ros2_launch_ugv_sim` cleanly with hospital semantic scene enabled.
- Spawn progression reached `ped_entities=20`.
- Health result:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`

Current status:

- Clearance-fix rollout is installed and runtime sanity passed.
- No per-actor motion/collision tests were run after rollout, per user instruction.

Next exact step:

- If a specific actor still behaves badly, use the backup file and this coordinate list to rollback or tune that actor only.

## Speed Tuning - 2026-07-02

Completed:

- Created speed backup:
  - `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml.before_speed_tuning`
- Increased pedestrian speeds by about `1.33x` to `1.38x`.
- Kept different speeds per pedestrian.
- Did not change role, label/task, model, route, controller, SDF, UI, backend, perception, planner, or navigation.

Speed changes:

- `ped_doctor_01`: `0.32 -> 0.43`
- `ped_doctor_02`: `0.30 -> 0.41`
- `ped_nurse_01`: `0.24 -> 0.32`
- `ped_nurse_02`: `0.25 -> 0.34`
- `ped_patient_01`: `0.17 -> 0.23`
- `ped_patient_02`: `0.18 -> 0.24`
- `ped_patient_03`: `0.15 -> 0.20`
- `ped_visitor_01`: `0.26 -> 0.35`
- `ped_visitor_02`: `0.28 -> 0.38`
- `ped_visitor_03`: `0.22 -> 0.30`
- `ped_doctor_03`: `0.29 -> 0.39`
- `ped_doctor_04`: `0.30 -> 0.40`
- `ped_nurse_03`: `0.24 -> 0.33`
- `ped_nurse_04`: `0.25 -> 0.34`
- `ped_patient_04`: `0.14 -> 0.19`
- `ped_patient_05`: `0.15 -> 0.20`
- `ped_patient_06`: `0.13 -> 0.18`
- `ped_visitor_04`: `0.23 -> 0.31`
- `ped_visitor_05`: `0.24 -> 0.32`
- `ped_visitor_06`: `0.21 -> 0.28`

Validation:

- YAML parse passed with `20` pedestrians.
- `colcon build --packages-select robot_bringup --symlink-install` passed.
- Restarted hospital semantic scene.
- Runtime health:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
- Quick 12 second samples:
  - `ped_doctor_02`: speed `0.41`, `disp=0.134 m`, `max_roll=0.064`, `max_pitch=0.268`, `cmd_nonzero=20/24`
  - `ped_nurse_01`: speed `0.32`, `disp=0.816 m`, `max_roll=0.000`, `max_pitch=0.000`, `cmd_nonzero=23/24`
  - `ped_visitor_02`: speed `0.38`, `disp=0.765 m`, `max_roll=0.014`, `max_pitch=0.009`, `cmd_nonzero=20/24`

Current blocker:

- Speed tuning did not break health. `ped_doctor_02` still shows limited displacement and pitch near the anti-tilt threshold, so Task 2 stuck/anti-tilt recovery is needed.

Next exact step:

- Implement controller-only smart stuck recovery without SDF, set_pose, DiffDrive, route, UI/backend/perception/planner changes.

## Smart Stuck Recovery Attempt - 2026-07-02

Attempted:

- Added controller-side stuck/anti-tilt recovery in `semantic_scene_spawner.py`.
- Recovery design was limited to command output only:
  - stop
  - reverse
  - skip waypoint after repeated failures
  - final stop plus warning
- Did not use `set_pose`.
- Did not return to DiffDrive.
- Did not change SDF, YAML routes, UI, backend, perception, planner, or navigation.

Runtime result:

- `python3 -m py_compile` passed.
- `colcon build --packages-select robot_bringup --symlink-install` passed.
- Restarted hospital semantic scene.
- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`.
- The recovery logic over-triggered globally:
  - logs showed repeated high-level recovery for many/all pedestrians
  - reason pattern: `stuck displacement=0.000 over 2.5s`
  - motion got worse because commands were frequently forced to zero.

Fallback applied:

- Rolled back only the smart stuck recovery code from `semantic_scene_spawner.py`.
- Kept speed tuning.
- Kept dynamic pedestrian collision mechanism.
- Kept VelocityControl.
- Kept `body_collision`, canonical `base_link`, `gravity=false`, and the current clearance-fix rollout.
- Kept existing scoped `ped_doctor_01` runtime SDF normalization from prior work.

Post-rollback validation:

- `python3 -m py_compile unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py` passed.
- No recovery-state references remain in `semantic_scene_spawner.py`.
- `colcon build --packages-select robot_bringup --symlink-install` passed.
- Restarted hospital semantic scene.
- Runtime health:
  - `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
- Runtime counts:
  - `ped_pose_entities=20`
  - `ped_cmd_topics=20`
  - `/world/map/stats` responsive.
- No new `recovery` log lines after rollback.

Post-rollback 12 second sample:

- `ped_doctor_02`: speed `0.41`, `disp=0.018 m`, `z=[-0.109,-0.107]`, `max_roll=0.076`, `max_pitch=0.431`
- `ped_nurse_01`: speed `0.32`, `disp=0.056 m`, `z=[-0.101,-0.088]`, `max_roll=0.166`, `max_pitch=0.448`
- `ped_visitor_02`: speed `0.38`, `disp=0.431 m`, `z=[-0.018,-0.015]`, `max_roll=0.017`, `max_pitch=0.011`

Current blocker:

- Speed tuning is installed and scene health is stable.
- Recovery was not kept because it made motion worse.
- `ped_visitor_02` still moves acceptably.
- `ped_doctor_02` and `ped_nurse_01` still show poor displacement and high pitch, so the remaining motion bug is likely model/body stability for some runtime pedestrian families, not speed and not the reverted recovery logic.

Next exact step:

- Do not re-enable the reverted recovery logic as-is.
- If continuing motion work, scope the next fix to the unstable model/body path for one failing pedestrian first, while preserving the proven collision-blocking mechanism.

## FORENSIC COMPARISON - ped_visitor_02 vs ped_doctor_02 - 2026-07-02

Scope:

- No code changes.
- No YAML changes.
- No SDF changes.
- No controller changes.
- No build.
- No simulator restart.
- Read-only comparison of current files, generated runtime SDFs, scene graph, logs, and live Gazebo topics.

Files read:

- `docs/dev/PEDESTRIAN_SESSION.md`
- `docs/dev/PEDESTRIAN_COLLISION_FIX_NOTES.md`
- `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_doctor/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_visitor/model.sdf`
- generated runtime SDFs:
  - `/tmp/c2_semantic_scene_cjp9s18r/ped_doctor_02_dynamic.sdf`
  - `/tmp/c2_semantic_scene_cjp9s18r/ped_visitor_02_dynamic.sdf`

Evidence:

- YAML differences:
  - `ped_doctor_02`
    - role/model: `doctor` / `semantic_pedestrian_doctor`
    - start `(5.5,-4.4, yaw=0)`
    - route `(5.5,-4.4) -> (6.9,-4.4) -> (6.9,-3.8) -> (5.5,-3.8)`
    - segment lengths `[1.4, 0.6, 1.4]`
    - speed `0.41`, dwell `1.0`
  - `ped_visitor_02`
    - role/model: `visitor` / `semantic_pedestrian_visitor`
    - start `(4.8,3.6, yaw=0)`
    - route `(4.8,3.6) -> (6.2,3.6) -> (7.0,3.6) -> (7.0,4.0)`
    - segment lengths `[1.4, 0.8, 0.4]`
    - speed `0.38`, dwell `0.8`
- Source SDF diff, doctor vs visitor:
  - model name differs
  - mass differs: doctor `32.0`, visitor `28.0`
  - visual mesh differs: `Scrubs/meshes/scrubs.obj` vs `FemaleVisitor/meshes/FemaleVisitor.obj`
  - same canonical link: `base_link`
  - same base link pose: `0 0 1.0 0 0 0`
  - same collision cylinder: radius `0.34`, length `1.45`
  - same visual pose: `0 0 -1.0 0 0 0`
  - same wheel links/joints and DiffDrive source structure before runtime rewrite.
- Generated runtime SDF diff, `ped_doctor_02` vs `ped_visitor_02`:
  - name/topic differs
  - mass differs: doctor `32.0`, visitor `28.0`
  - mesh differs: Scrubs vs FemaleVisitor
  - same `<static>false</static>`
  - same `canonical_link="base_link"`
  - same single remaining link: `base_link`
  - same `gravity=false`
  - same link pose: `0 0 1.0 0 0 0`
  - same inertial pose: `0 0 -0.82 0 0 0`
  - same inertia matrix: `ixx=12.0`, `iyy=12.0`, `izz=1.8`
  - same collision: `body_collision`, cylinder radius `0.34`, length `1.45`, no explicit collision pose
  - same visual pose: `0 0 -1.0 0 0 0`
  - same VelocityControl plugin, only topic differs
  - same velocity decay: linear `0.05`, angular `1.0`
  - both runtime SDFs have wheel links/joints removed.
- Scene graph:
  - `ped_doctor_02`: model entity `1034` -> `base_link` entity `1035` -> `human_visual` entity `1036`
  - `ped_visitor_02`: model entity `1062` -> `base_link` entity `1063` -> `human_visual` entity `1064`
  - `ped_nurse_01`: model entity `1038` -> `base_link` entity `1039` -> `human_visual` entity `1040`
  - collision entities are not exposed in this scene graph for either doctor or visitor, so scene graph does not show a doctor-vs-visitor collision hierarchy difference.
- Spawn/log evidence:
  - both `ped_doctor_02` and `ped_visitor_02` were prepared from their generated runtime SDFs
  - both spawned successfully
  - both passed current health checks for model/canonical link/visual
  - both got VelocityControl subscribers on `/model/<name>/cmd/vel`
- Clearance evidence from engineering map:
  - `ped_doctor_02` route points are not inside a detected object bbox.
  - nearest reported obstacle distance at doctor start is about `0.796 m` to `TrolleyBed_1`, greater than pedestrian radius `0.34 m`.
  - `ped_visitor_02` route points are also not inside a detected object bbox.
  - nearest reported obstacle distance at visitor start is about `0.957 m` to the nurses station, greater than pedestrian radius `0.34 m`.
  - route/object clearance alone does not explain the doctor-vs-visitor behavioral difference.
- Runtime sample in current long-running scene:
  - `ped_doctor_02`:
    - 12 second displacement `0.053 m`
    - actual velocity about `0.005 m/s`
    - z about `-0.095 m`
    - max roll `0.135`
    - max pitch `0.462`
    - command sample `(linear.x=0.080, angular.z=-1.200)` in one sample and `(0.410,-0.620)` later
  - `ped_visitor_02`:
    - 12 second displacement `0.312 m`
    - actual velocity about `0.027 m/s`
    - z range `[-0.147,-0.109]`
    - max roll `0.236`
    - max pitch `0.427`
    - command sample `(linear.x=0.380, angular.z=-0.025)`
  - `ped_nurse_01`:
    - 12 second displacement `0.074 m`
    - actual velocity about `0.006 m/s`
    - z about `-0.09 m`
    - max pitch about `0.475`
- Runtime route deviation snapshot:
  - `ped_doctor_02` current pose `(6.250,-4.018,-0.090)`, nearest route segment distance `0.218 m`
  - `ped_visitor_02` current pose `(3.786,3.265,-0.193)`, nearest route segment distance `1.068 m`
  - `ped_nurse_01` current pose `(-4.482,6.026,-0.084)`, nearest route segment distance `1.150 m`

Exact differences found:

1. The runtime SDF physics stack for `ped_doctor_02` and `ped_visitor_02` is the same except:
   - mass: `32.0` vs `28.0`
   - visual mesh URI
   - model name / command topic
2. The YAML route/speed/dwell differ, but neither route is proven to overlap a wall/object bbox.
3. The current runtime commands differ:
   - `ped_visitor_02` was still receiving full-speed command in the sample.
   - `ped_doctor_02` was sometimes receiving slow-turn command or high angular command.
4. The current runtime pose contradicts the strict golden-baseline assumption:
   - `ped_visitor_02` is not perfectly healthy in the current long-running scene; it is also sunk below z=0, has high pitch in the current sample, and is over `1 m` away from its route.
   - It is only "better" than `ped_doctor_02` in this sample because it still receives full-speed command and has larger displacement.

Root cause ranking:

1. Highest confidence, 85%:
   - The generated dynamic body is physically unstable for multiple pedestrian model families because the active non-normalized runtime SDF keeps:
     - `base_link` pose at `z=1.0`
     - collision with no explicit pose
     - visual pose at `z=-1.0`
     - inertial pose forced to `z=-0.82`
     - `gravity=false`
     - VelocityControl applied to the model/link
   - Evidence: both doctor and visitor are below z=0 and pitched in current runtime; doctor/nurse are worse, visitor is not actually clean in the long-running sample.
2. Medium confidence, 65%:
   - The controller is open-loop: `_command_for_pedestrian` integrates an internal `ped["pose"]` and does not synchronize with runtime Gazebo pose.
   - When physics slips, sinks, or rotates the model, controller command can diverge from actual pose. Evidence: `ped_visitor_02` current actual pose is `1.068 m` away from its route while still receiving route-based commands.
3. Low-to-medium confidence, 40%:
   - Doctor-specific mass/mesh may make the instability worse, but this is not proven as root cause because runtime SDF physics differs only by `32 vs 28 kg` and mesh; the collision cylinder and inertia matrix are otherwise identical.
4. Low confidence, 20%:
   - Route clearance is the primary cause for `ped_doctor_02`. Current route/object clearance does not show overlap.

Conclusion:

- The requested exact statement, "why `ped_visitor_02` works while `ped_doctor_02` does not", cannot be proven from the current evidence because the current runtime evidence shows `ped_visitor_02` is also physically degraded and off-route.
- The exact proven difference is:
  - `ped_doctor_02` and `ped_visitor_02` have nearly identical runtime physics SDFs.
  - Their only runtime SDF physics-relevant difference is mass `32.0` vs `28.0`; visual mesh differs but collision geometry does not.
  - The larger behavioral difference in the current sample is command state and accumulated runtime pose drift, not a clear static SDF or YAML collision overlap difference.
- Therefore: **Chưa đủ bằng chứng** to claim a single exact root cause specific to doctor-vs-visitor.

Missing evidence needed for a hard proof:

- Fresh-start paired log from the first 30 seconds after spawn, before accumulated drift:
  - `/world/map/pose/info` at 10 Hz for `ped_doctor_02`, `ped_visitor_02`
  - `/model/ped_doctor_02/cmd/vel`
  - `/model/ped_visitor_02/cmd/vel`
  - computed roll/pitch/yaw, z, XY displacement, actual velocity
- Internal controller state from `semantic_scene_spawner.py`:
  - internal `ped["pose"]`
  - `target_index`
  - target waypoint
  - yaw error
  - computed linear/angular command
  - difference between internal pose and runtime Gazebo pose
- Contact / collision geometry verification:
  - whether `body_collision` is present in ECM physics components, not only in SDF
  - whether collision geometry creation warning applies to these pedestrian runtime cylinders or unrelated world models
- Link-level linear/angular velocity components if exposed by Gazebo transport or ECM.

Exact commands to collect missing evidence without changing code:

```bash
cd unified_autonomy_stack
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -T ros2_launch_ugv_sim \
  bash -lc 'gz topic -e -t /world/map/pose/info > /tmp/ped_pose_info_30s.log' &

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -T ros2_launch_ugv_sim \
  bash -lc 'gz topic -e -t /model/ped_doctor_02/cmd/vel > /tmp/ped_doctor_02_cmd_30s.log' &

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -T ros2_launch_ugv_sim \
  bash -lc 'gz topic -e -t /model/ped_visitor_02/cmd/vel > /tmp/ped_visitor_02_cmd_30s.log' &

sleep 30
```

Recommended next fix:

- Do not tune only `ped_doctor_02` route based on current evidence.
- The next fix should be scoped to one failing pedestrian and should normalize the runtime body frame rather than changing route:
  - base_link pose `0 0 0 0 0 0`
  - collision pose `0 0 height/2 0 0 0`
  - inertial pose near collision center
  - visual pose aligned to the same base frame
  - keep dynamic model, `VelocityControl`, `body_collision`, canonical `base_link`, and `gravity=false`
- Because `ped_visitor_02` is not a clean baseline in the current long-running scene, use fresh-start paired instrumentation before making this global.

## CONTROLLER TRACE - 2026-07-02

Scope:

- Added instrumentation only.
- Did not change SDF.
- Did not change route/waypoint/speed/YAML.
- Did not change VelocityControl.
- Did not change planner/navigation/perception/UI/backend.
- Did not add recovery or anti-tilt logic.
- Did not build; `python3 -m py_compile` passed.

Control flow from code:

- `_spawn_pedestrians` builds `points` from YAML start and waypoints.
- `_spawn_pedestrians` initializes each controller state with:
  - `target_index = 1`
  - `direction = 1`
  - `pose = dict(start_pose)`
- `_control_loop` calls `_command_for_pedestrian(ped, dt, now)` for each pedestrian, then publishes ROS `Twist`, then publishes direct Gazebo `Twist`.
- `_command_for_pedestrian` uses `pose = ped["pose"]`.
- Target waypoint is `points[ped["target_index"]]`.
- `dx`, `dy`, `distance`, `desired_yaw`, and `yaw_error` are computed from internal `ped["pose"]`.
- Command is computed from internal yaw error:
  - `angular.z = clamp(2.2 * yaw_error, -1.2, 1.2)`
  - `linear.x = speed` if `abs(yaw_error) < 0.75`, otherwise slow forward `min(0.08, speed)`.
- After command generation, `_command_for_pedestrian` integrates internal pose:
  - internal yaw += angular * dt
  - internal x/y += linear * cos/sin(internal yaw) * dt
- There is no readback from `/world/map/pose/info` or Gazebo pose in the normal controller path.
- Therefore the controller is open-loop and controls from internal pose, not actual Gazebo pose.

Instrumentation:

- Added CSV trace to `semantic_scene_spawner.py`.
- Default targets:
  - `ped_doctor_02`
  - `ped_visitor_02`
- Default file:
  - `/tmp/c2_ped_controller_trace.csv`
- Default duration:
  - first `30s` after pedestrian control starts.
- Each row records:
  - time
  - target waypoint
  - internal pose
  - actual Gazebo pose from `/world/map/pose/info`
  - internal-vs-actual XY delta
  - internal-vs-actual yaw delta
  - internal yaw error
  - command linear/angular
  - measured actual linear/angular velocity
- First trace run had a parser bug and returned actual pose as `(0,0,0)`; that run was discarded.
- Parser was fixed and the simulator was restarted once to collect a clean 30 second trace.

Runtime validation:

- `SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true`
- Clean trace rows:
  - total rows: `364`
  - `ped_doctor_02`: `182` samples
  - `ped_visitor_02`: `182` samples
  - duration: `29.82s`

Measured delta:

- `ped_doctor_02`
  - first internal/actual:
    - internal `(5.582, -4.400, yaw=0.000)`
    - actual `(5.500, -4.400, yaw=0.000)`
    - first delta `0.082 m`
  - last internal/actual:
    - internal `(6.159, -4.260, yaw=-0.154)`
    - actual `(6.122, -4.059, yaw=0.143)`
    - last delta `0.205 m`
  - max delta XY: `1.288 m`
  - delta crossed `0.10 m` at `0.160s`
  - delta crossed pedestrian radius `0.34 m` at `0.772s`
  - delta crossed `0.50 m` at `1.271s`
  - max abs delta yaw: `3.130 rad`
  - max abs internal yaw error: `3.134 rad`
  - command linear range: `0.0..0.41`
  - command angular range: `-1.2..1.2`
  - average actual linear speed: `0.026 m/s`
  - max actual linear speed: `0.093 m/s`
- `ped_visitor_02`
  - first internal/actual:
    - internal `(4.876, 3.600, yaw=0.000)`
    - actual `(4.800, 3.600, yaw=0.000)`
    - first delta `0.076 m`
  - last internal/actual:
    - internal `(6.809, 3.599, yaw=-0.001)`
    - actual `(5.496, 3.287, yaw=-0.737)`
    - last delta `1.349 m`
  - max delta XY: `2.077 m`
  - delta crossed `0.10 m` at `0.160s`
  - delta crossed pedestrian radius `0.34 m` at `0.917s`
  - delta crossed `0.50 m` at `1.271s`
  - max abs delta yaw: `3.099 rad`
  - max abs internal yaw error: `3.139 rad`
  - command linear range: `0.0..0.38`
  - command angular range: `-1.2..1.2`
  - average actual linear speed: `0.028 m/s`
  - max actual linear speed: `0.075 m/s`

Conclusion:

- Controller is controlling from internal pose, not actual Gazebo pose.
- Internal pose and actual Gazebo pose diverge almost immediately.
- The divergence exceeds the pedestrian collision radius (`0.34 m`) in under `1s`:
  - `ped_doctor_02`: `0.772s`
  - `ped_visitor_02`: `0.917s`
- Yaw error is computed from internal yaw, not actual yaw.
- Twist is therefore correct relative to the controller's internal pose, but not reliably correct relative to the actual Gazebo pose once drift begins.
- Confidence: `98%` that the current controller is open-loop and pose drift is real.

Next recommended step:

- Do not add recovery yet.
- Do not change route based on this trace.
- Next algorithmic fix should either:
  - synchronize controller state from actual Gazebo pose before computing yaw error, or
  - otherwise close the loop using actual runtime pose.
- Any such fix must preserve dynamic model, `VelocityControl`, `body_collision`, canonical `base_link`, and collision-blocking behavior.

SESSION SAVED — CONTROLLER TRACE COMPLETE
