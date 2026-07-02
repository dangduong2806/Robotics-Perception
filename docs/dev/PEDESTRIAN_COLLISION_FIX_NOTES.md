# Pedestrian Collision Fix Notes

Generated on 2026-07-02. This file documents the current dynamic pedestrian collision fix and the current motion bug. It is intentionally an investigation note only.

No runtime code was changed while creating this note.

## A. What Changed

### Files Changed

- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
- `unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
- `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_doctor/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_nurse/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_patient/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_visitor/model.sdf`

### Main Functions / Classes

- `SemanticSceneSpawner._spawn_pedestrians`
- `SemanticSceneSpawner._prepare_dynamic_pedestrian_model`
- `SemanticSceneSpawner._validate_dynamic_pedestrian_sdf`
- `SemanticSceneSpawner._verify_spawned_pedestrian`
- `SemanticSceneSpawner._control_loop`
- `SemanticSceneSpawner._command_for_pedestrian`
- `SemanticSceneSpawner._publish_gz_command`

### Previous Runtime

Earlier pedestrian runtime used generated static models and moved them with `/world/<world>/set_pose`.

That meant:

- pedestrian pose was teleported by the semantic spawner
- the visual could appear to move
- collision/contact behavior was not reliable against the robot
- static or kinematic pose changes could bypass solver interaction

The old helper code still exists in `semantic_scene_spawner.py`:

- `_write_pedestrian_model`
- `_write_pedestrian_collision_proxy_model`
- `_write_pedestrian_actor_model`
- `_set_kinematic_pose`

The active `_spawn_pedestrians` path currently does not call `_set_kinematic_pose`.

### Current Runtime

Current pedestrian runtime:

- reads each YAML pedestrian from `hospital_semantic_scene.yaml`
- uses one of the existing semantic dynamic model families:
  - `semantic_pedestrian_doctor`
  - `semantic_pedestrian_nurse`
  - `semantic_pedestrian_patient`
  - `semantic_pedestrian_visitor`
- dynamically rewrites the source SDF into a temporary runtime SDF
- changes `<static>` to `false`
- replaces the `DiffDrive` plugin with `gz::sim::systems::VelocityControl`
- removes the old wheel links and wheel joints from the runtime pedestrian SDF
- keeps one canonical `base_link`
- keeps human visual and cylinder collision on that `base_link`
- sets `<gravity>false</gravity>` on `base_link`
- moves inertial pose to `0 0 -0.82 0 0 0`
- adds velocity decay
- publishes Gazebo `Twist` directly to `/model/<ped>/cmd/vel`
- also publishes ROS `Twist` to the same topic name as telemetry/compatibility

Example generated runtime SDF for `ped_doctor_01`:

```xml
<model name="ped_doctor_01" canonical_link="base_link">
  <static>false</static>
  <link name="base_link">
    <gravity>false</gravity>
    <pose>0 0 1.0 0 0 0</pose>
    <inertial>
      <pose>0 0 -0.82 0 0 0</pose>
      <mass>32.0</mass>
      <inertia>
        <ixx>12.0</ixx>
        <iyy>12.0</iyy>
        <izz>1.8</izz>
      </inertia>
    </inertial>
    <collision name="body_collision">
      <geometry>
        <cylinder>
          <radius>0.34</radius>
          <length>1.45</length>
        </cylinder>
      </geometry>
    </collision>
    <visual name="human_visual">
      <pose>0 0 -1.0 0 0 0</pose>
      <geometry>
        <mesh>
          <uri>model://Scrubs/meshes/scrubs.obj</uri>
        </mesh>
      </geometry>
    </visual>
    <velocity_decay>
      <linear>0.05</linear>
      <angular>1.0</angular>
    </velocity_decay>
  </link>
  <plugin filename="libgz-sim-velocity-control-system.so" name="gz::sim::systems::VelocityControl">
    <topic>/model/ped_doctor_01/cmd/vel</topic>
  </plugin>
</model>
```

## B. Why Robot No Longer Passes Through Pedestrian

### Static / Set Pose Was Removed From Active Motion

The active pedestrian path no longer moves pedestrians through `/world/map/set_pose`. The old `_set_kinematic_pose` method still exists, but the active `_control_loop` calls `_command_for_pedestrian`, publishes ROS `Twist`, and publishes Gazebo `Twist` through `_publish_gz_command`.

This matters because the physics engine now owns pedestrian model motion instead of receiving direct world pose teleports.

### Dynamic Model Creation

Each pedestrian is spawned from a rewritten dynamic SDF:

- `<static>false</static>`
- one canonical link: `base_link`
- one collision element on `base_link`: `body_collision`
- one visual element on `base_link`: `human_visual`
- inertial data kept on `base_link`
- `VelocityControl` plugin attached at model level

The source model already defines the important physical shape:

```xml
<model name="semantic_pedestrian_doctor" canonical_link="base_link">
  <static>false</static>
  <link name="base_link">
    <pose>0 0 1.0 0 0 0</pose>
    <inertial>...</inertial>
    <collision name="body_collision">
      <geometry>
        <cylinder>
          <radius>0.34</radius>
          <length>1.45</length>
        </cylinder>
      </geometry>
    </collision>
    <visual name="human_visual">...</visual>
  </link>
  ...
</model>
```

### Collision Link / Canonical Link

- canonical link: `base_link`
- collision: `base_link/body_collision`
- visual: `base_link/human_visual`
- inertial: `base_link/inertial`

The collision and visual are kept on the same link, so the blocking body and visual should not drift apart due to separate parent entities.

### Gravity False

`_prepare_dynamic_pedestrian_model` inserts or overwrites:

```xml
<gravity>false</gravity>
```

on the canonical `base_link`.

This is currently part of the collision-preserving stability fix. It reduces falling under gravity while preserving a dynamic model with a physical collision component.

### VelocityControl

The runtime SDF replaces the original `DiffDrive` plugin with:

```xml
<plugin filename="libgz-sim-velocity-control-system.so" name="gz::sim::systems::VelocityControl">
  <topic>/model/<ped>/cmd/vel</topic>
</plugin>
```

The spawner then publishes `gz.msgs.Twist` directly to that topic.

### Collision Evidence

From `docs/dev/PEDESTRIAN_SESSION.md`, collision test evidence:

- `smb_arl_collision_test` spawned at `(-6.52, -4.4, z=0.5)`
- this is on the first straight segment of `ped_doctor_01`
- 20 second test summary:
  - `min_dist=0.369`
  - `max_dist=0.410`
  - `final_dist=0.410`
  - `robot_xy_move=0.000`
  - `ped_xy_move=0.053`
- user later confirmed manually that robot no longer passes through pedestrians

Contact pair stream was not available through `/world/map/contacts`, so the strongest current evidence is behavioral plus dynamic pose evidence.

### Do Not Lose This

The following pieces are required to preserve the current "robot does not pass through pedestrian" behavior:

- use dynamic SDF pedestrian models
- keep `<static>false</static>`
- keep canonical `base_link`
- keep cylinder collision on `base_link`
- keep visual on same `base_link`
- keep inertial on `base_link`
- keep `VelocityControl` or another physics-integrated command path
- do not return to `/world/map/set_pose` teleport for active pedestrian motion
- do not remove `body_collision`
- do not split visual and collision into independent moving entities without a strict sync strategy

## C. Current Motion Mechanism

### Command Topic

Each pedestrian receives commands on:

```text
/model/<ped_name>/cmd/vel
```

Example:

```text
/model/ped_doctor_01/cmd/vel
```

### Command Publisher

`SemanticSceneSpawner._control_loop` calls:

- `_command_for_pedestrian`
- `ped["publisher"].publish(cmd)`
- `_publish_gz_command(ped, cmd)`

`_publish_gz_command` serializes a Gazebo `gz.msgs.Twist` and publishes it through Gazebo Python transport.

### Command Calculation

`_command_for_pedestrian` computes:

- target waypoint from `ped["points"][ped["target_index"]]`
- `dx`, `dy`, and `distance` from the spawner's internal `ped["pose"]`
- `desired_yaw = atan2(dy, dx)`
- `yaw_error = desired_yaw - pose["yaw"]`
- `angular.z = clamp(2.2 * yaw_error, -1.2, 1.2)`
- `linear.x = speed` if yaw error is small, otherwise a slow turn-forward speed

Then it integrates the internal pose estimate:

```python
pose["yaw"] = _angle_wrap(pose["yaw"] + angular * dt)
pose["x"] += linear * math.cos(pose["yaw"]) * dt
pose["y"] += linear * math.sin(pose["yaw"]) * dt
```

Important: this internal pose is not read back from Gazebo. It is an open-loop estimate.

### Waypoint Update

Waypoint update also uses the internal pose estimate:

```python
if distance < 0.18:
    next_index = ped["target_index"] + ped["direction"]
    ...
```

So if the dynamic body is physically stuck, tilted, or blocked, the controller can still believe it is moving.

### Command Frame

The command is sent as `Twist.linear.x` and `Twist.angular.z`. In the current setup, this should be treated as a local/body-frame forward velocity plus yaw rate command for the model-level `VelocityControl` plugin.

No explicit `link_name` or target-link parameter is configured. The plugin is attached at model level, so the effective target is Gazebo's model entity/canonical body behavior for that plugin.

### Actual Pose State

Runtime sample showed abnormal pitch and slight sinking:

- `z` drifted to about `-0.10 m`
- `pitch` reached about `-0.435 rad`
- `roll` reached about `-0.070 rad`
- yaw stayed small in this sample, but user observed visible 360/lurching behavior during manual test
- actual XY displacement over the 20 second log was only `0.0388 m` despite repeated `linear.x=0.32`

## D. Motion Bug Evidence

Runtime command:

```text
/model/ped_doctor_01/cmd/vel
linear.x: 0.32
angular.z: small corrections, sometimes saturated at +/-1.2
```

Runtime model pose source:

```text
/world/map/pose/info
```

The current waypoint below is inferred from the YAML route for `ped_doctor_01`; the spawner's private `target_index` is not externally exposed.

```text
t,x,y,z,roll,pitch,yaw,cmd_linear_x,cmd_angular_z,current_wp,dist_to_wp,heading_error,actual_displacement
00.0,-6.4992,-4.4292,-0.0961,-0.028,-0.338,0.065,0.320,0.000,W1(-4.4,-4.4),2.099,-0.051,0.0000
00.5,-6.4964,-4.4276,-0.0978,-0.027,-0.346,0.060,0.320,0.000,W1(-4.4,-4.4),2.097,-0.047,0.0032
01.0,-6.4945,-4.4266,-0.0991,-0.026,-0.352,0.057,0.000,0.000,W1(-4.4,-4.4),2.095,-0.045,0.0022
01.5,-6.4946,-4.4266,-0.0991,-0.026,-0.352,0.057,0.000,0.000,W1(-4.4,-4.4),2.095,-0.045,0.0001
02.0,-6.4944,-4.4295,-0.0992,-0.039,-0.351,0.099,0.320,1.200,W1(-4.4,-4.4),2.095,-0.084,0.0029
02.5,-6.4923,-4.4363,-0.1004,-0.053,-0.356,0.144,0.320,0.219,W1(-4.4,-4.4),2.093,-0.127,0.0071
03.0,-6.4901,-4.4351,-0.1018,-0.052,-0.362,0.141,0.320,0.026,W1(-4.4,-4.4),2.090,-0.125,0.0025
03.5,-6.4876,-4.4321,-0.1033,-0.049,-0.369,0.133,0.320,0.004,W1(-4.4,-4.4),2.088,-0.117,0.0038
04.0,-6.4848,-4.4289,-0.1049,-0.046,-0.377,0.123,0.320,0.000,W1(-4.4,-4.4),2.085,-0.109,0.0043
04.5,-6.4823,-4.4261,-0.1064,-0.043,-0.385,0.115,0.320,0.000,W1(-4.4,-4.4),2.082,-0.103,0.0038
05.0,-6.4795,-4.4232,-0.1080,-0.041,-0.393,0.107,0.320,0.000,W1(-4.4,-4.4),2.080,-0.096,0.0040
05.5,-6.4771,-4.4210,-0.1093,-0.038,-0.399,0.100,0.320,0.000,W1(-4.4,-4.4),2.077,-0.090,0.0033
06.0,-6.4744,-4.4185,-0.1108,-0.036,-0.407,0.093,0.320,0.000,W1(-4.4,-4.4),2.074,-0.084,0.0037
06.5,-6.4717,-4.4163,-0.1123,-0.033,-0.414,0.087,0.000,0.000,W1(-4.4,-4.4),2.072,-0.079,0.0035
07.0,-6.4715,-4.4161,-0.1124,-0.033,-0.415,0.086,0.000,0.000,W1(-4.4,-4.4),2.072,-0.078,0.0003
07.5,-6.4716,-4.4161,-0.1124,-0.033,-0.415,0.086,0.080,1.200,W1(-4.4,-4.4),2.072,-0.078,0.0001
08.0,-6.4709,-4.4223,-0.1130,-0.067,-0.414,0.176,0.320,0.622,W1(-4.4,-4.4),2.071,-0.165,0.0063
08.5,-6.4708,-4.4244,-0.1129,-0.070,-0.414,0.183,0.320,0.075,W1(-4.4,-4.4),2.071,-0.171,0.0021
09.0,-6.4709,-4.4243,-0.1128,-0.070,-0.414,0.183,0.320,0.011,W1(-4.4,-4.4),2.071,-0.171,0.0001
09.5,-6.4708,-4.4240,-0.1127,-0.069,-0.414,0.182,0.320,0.001,W1(-4.4,-4.4),2.071,-0.170,0.0003
10.0,-6.4708,-4.4237,-0.1125,-0.069,-0.415,0.181,0.320,0.000,W1(-4.4,-4.4),2.071,-0.170,0.0003
10.5,-6.4708,-4.4234,-0.1123,-0.069,-0.415,0.180,0.320,0.000,W1(-4.4,-4.4),2.071,-0.169,0.0003
11.0,-6.4707,-4.4231,-0.1122,-0.068,-0.415,0.179,0.320,0.000,W1(-4.4,-4.4),2.071,-0.168,0.0004
11.5,-6.4707,-4.4228,-0.1120,-0.068,-0.416,0.178,0.000,0.000,W1(-4.4,-4.4),2.071,-0.167,0.0003
12.0,-6.4708,-4.4228,-0.1120,-0.068,-0.416,0.178,0.000,0.000,W1(-4.4,-4.4),2.071,-0.167,0.0001
12.5,-6.4706,-4.4225,-0.1116,-0.067,-0.417,0.171,0.080,-1.200,W1(-4.4,-4.4),2.071,-0.161,0.0003
13.0,-6.4693,-4.4217,-0.1102,-0.066,-0.421,0.144,0.080,-1.200,W1(-4.4,-4.4),2.069,-0.133,0.0015
13.5,-6.4681,-4.4211,-0.1086,-0.065,-0.424,0.120,0.320,-1.200,W1(-4.4,-4.4),2.068,-0.109,0.0013
14.0,-6.4681,-4.4130,-0.1077,-0.054,-0.428,0.089,0.320,-0.268,W1(-4.4,-4.4),2.068,-0.082,0.0081
14.5,-6.4682,-4.4124,-0.1076,-0.054,-0.428,0.087,0.320,-0.040,W1(-4.4,-4.4),2.068,-0.081,0.0006
15.0,-6.4682,-4.4124,-0.1075,-0.054,-0.429,0.087,0.320,-0.005,W1(-4.4,-4.4),2.068,-0.081,0.0001
15.5,-6.4683,-4.4124,-0.1075,-0.054,-0.429,0.087,0.320,-0.001,W1(-4.4,-4.4),2.068,-0.081,0.0001
16.0,-6.4684,-4.4124,-0.1074,-0.054,-0.429,0.087,0.320,-0.000,W1(-4.4,-4.4),2.068,-0.081,0.0001
16.5,-6.4685,-4.4125,-0.1074,-0.054,-0.429,0.087,0.320,-0.000,W1(-4.4,-4.4),2.069,-0.081,0.0001
17.0,-6.4685,-4.4125,-0.1074,-0.054,-0.429,0.087,0.000,0.000,W1(-4.4,-4.4),2.069,-0.081,0.0001
17.5,-6.4686,-4.4125,-0.1073,-0.054,-0.429,0.087,0.000,0.000,W1(-4.4,-4.4),2.069,-0.081,0.0001
18.0,-6.4687,-4.4125,-0.1073,-0.054,-0.429,0.087,0.080,-1.200,W1(-4.4,-4.4),2.069,-0.081,0.0001
18.5,-6.4677,-4.4093,-0.1057,-0.048,-0.434,0.056,0.320,-0.634,W1(-4.4,-4.4),2.068,-0.052,0.0034
19.0,-6.4678,-4.4063,-0.1053,-0.044,-0.435,0.046,0.320,-0.075,W1(-4.4,-4.4),2.068,-0.043,0.0030
19.5,-6.4679,-4.4063,-0.1053,-0.044,-0.435,0.047,0.320,-0.009,W1(-4.4,-4.4),2.068,-0.044,0.0001
```

Summary:

```text
samples=40
total_xy_displacement=0.0388 m
max_abs_roll=0.070 rad
max_abs_pitch=0.435 rad
yaw_span=0.137 rad
```

### Evidence Conclusions

- Command is published: yes.
- Command reaches the Gazebo topic: yes, `gz topic -e -t /model/ped_doctor_01/cmd/vel` returns `Twist`.
- Model receives enough command for `VelocityControl` to perturb pose: yes, pose changes and yaw/pitch respond slightly.
- Model does not translate according to commanded speed: yes, expected speed is `0.32 m/s`, but measured total displacement over 20 seconds is only `0.0388 m`.
- Model is physically abnormal: yes, `z` is negative and `pitch` reaches about `-0.435 rad`.
- Motion failure is not primarily "no command"; it is command-to-body physics/control failure.

Most likely current root causes, based on observed evidence:

1. The dynamic body is a tall single cylinder link with a link-local pose offset of `0 0 1.0`. After spawning at `z=0.0`, the model pose and link pose/collision alignment may be confusing the ground/contact solver.
2. The model uses `gravity=false` but still has dynamic collision and contact. The body is not falling normally, but it is still tilting/sinking under contact/solver correction.
3. `VelocityControl` is being applied to a dynamic model that can roll/pitch. Once tilted, local `linear.x` no longer maps cleanly to map-frame XY motion.
4. The controller is open-loop and integrates its own internal pose instead of the Gazebo pose, so it keeps publishing as if the pedestrian is moving even when the physical model barely moves.
5. The old runtime source model was originally a DiffDrive pseudo-robot with wheels. Removing wheels leaves a single upright collision body, but no constraint keeps roll/pitch locked.

The evidence does not support "waypoint YAML is wrong" as the primary cause. The first waypoint is reachable and command output is nonzero.

The evidence does not prove that VelocityControl targets the wrong topic. The topic is active and pose changes occur.

## E. Do-Not-Break List

When fixing motion, preserve:

- robot must not pass through pedestrians
- pedestrians must remain dynamic physics entities
- pedestrian `body_collision` must remain real collision, not visual-only
- no active `/world/map/set_pose` teleport loop
- no return to DiffDrive wheel chassis unless a new, very clear reason appears
- semantic YAML role, label, speed, waypoint, task must stay unchanged
- `ped_*` names must stay unchanged for perception and logs
- visual and collision must remain attached to the same parent body or have a rigorously verified sync mechanism
- 20 pedestrian health pass must remain
- 20 `/model/ped_*/cmd/vel` topics must remain or be replaced by an equivalent single-controller mechanism with matching health checks
- static obstacles, room signs, and rear/hallway objects must not be removed
- `ugv_sim.launch.xml` hospital world path fix must remain

## F. Minimal Fix Candidates

### Candidate 1: Keep Dynamic Collision Body, Add Roll/Pitch Stabilization / Constraint

Files to touch:

- `semantic_scene_spawner.py`
- possibly generated `semantic_pedestrian_*` SDF templates if the fix belongs in source model

Idea:

- keep one dynamic `base_link` with cylinder collision
- add model/link constraints or plugin settings to prevent roll/pitch
- preserve yaw and planar motion
- keep `VelocityControl`

Pros:

- smallest conceptual change from current working collision setup
- preserves current collision blocking
- avoids returning to set_pose or DiffDrive wheel chassis

Risks:

- Gazebo Sim / DART support for locking roll/pitch on a free model may require a custom plugin or unsupported SDF constraint
- too much constraint may make the object unnaturally immovable or unstable in contact

Collision blocking risk:

- low if the same dynamic collision body remains

Tests required:

- 20 pedestrian health pass
- 20 cmd topics active
- ped_doctor_01 moves at expected speed on first segment
- robot collision test still blocks
- log roll/pitch stays near 0

### Candidate 2: Flatten Source Geometry Alignment and Use a Simple Upright Dynamic Cylinder

Files to touch:

- `semantic_scene_spawner.py`
- possibly `semantic_pedestrian_*` model SDFs

Idea:

- remove or normalize the `base_link` local `<pose>0 0 1.0 0 0 0</pose>` in the runtime SDF
- place collision at a clean center height with explicit collision pose
- place visual offset to match the collision
- keep one canonical link, dynamic cylinder, gravity false, VelocityControl
- ensure spawn pose `z` places the cylinder correctly above the floor

Pros:

- directly addresses observed negative `z` and pitch/sinking evidence
- keeps current dynamic collision mechanism
- does not require new architecture

Risks:

- visual/collision alignment could regress if offsets are wrong
- collision height/ground intersection must be revalidated per role

Collision blocking risk:

- low to medium; the collision is still real, but geometry placement changes require collision retest

Tests required:

- pose log confirms `z` stable, roll/pitch near 0
- visual/collision check in GUI or scene state
- robot cannot pass through pedestrian
- all 20 spawn successfully

### Candidate 3: Dynamic Collision Body + Planar Velocity Controller With Contact-Aware Stop

Files to touch:

- `semantic_scene_spawner.py`

Idea:

- keep dynamic collision entity as the physical blocker
- use Gazebo pose feedback instead of open-loop internal pose
- command only when actual pose and yaw are valid
- if physical model is blocked by robot or obstacle, stop/recompute instead of continuing open-loop
- optionally zero angular/linear command when roll/pitch exceeds threshold and respawn or recover

Pros:

- fixes one confirmed controller defect: internal pose diverges from actual physics pose
- adds runtime guardrails without changing YAML
- helps avoid spin/oscillation when the body is blocked

Risks:

- does not by itself fix the underlying roll/pitch instability
- requires parsing or subscribing to Gazebo pose reliably

Collision blocking risk:

- low if dynamic body remains unchanged

Tests required:

- compare commanded distance to actual distance
- block pedestrian with robot and verify it stops instead of accumulating open-loop path
- 20 pedestrian long-run stability

## G. Recommended Next Fix

Recommended next fix: Candidate 2 first, then Candidate 3 if needed.

Reason:

- The strongest runtime evidence is physical pose abnormality: negative `z`, pitch up to `0.435 rad`, and almost no translation under nonzero `linear.x`.
- The current dynamic collision fix should be preserved, but the single-link body placement is suspicious because the source model uses `base_link` pose `0 0 1.0` and visual pose `0 0 -1.0`, then the runtime spawns the model at `z=0.0`.
- Normalizing runtime SDF geometry while preserving the same dynamic cylinder collision is the smallest fix likely to convert `VelocityControl` commands into stable planar motion.
- Once physical motion is stable, add actual-pose feedback to avoid future divergence between controller state and physics state.

### Proposed Fix Plan Only

Do not implement yet.

1. In `_prepare_dynamic_pedestrian_model`, generate a normalized runtime `base_link`:
   - keep `<static>false</static>`
   - keep `canonical_link="base_link"`
   - keep `body_collision`
   - set `base_link` pose to `0 0 0 0 0 0`
   - set `body_collision` pose to `0 0 <height/2> 0 0 0`
   - set `human_visual` pose so feet align with floor and visual center aligns with collision
   - keep or tune inertial pose relative to the normalized collision body
2. Keep `VelocityControl` and `/model/<ped>/cmd/vel`.
3. Start with one role/model only if possible, preferably `ped_doctor_01`, then apply to all roles after proof.
4. Log the same 20 second table:
   - `z`
   - roll/pitch/yaw
   - cmd linear/angular
   - actual displacement
5. Only after ped_doctor_01 moves normally, run the robot blocking test again.
6. Preserve this note as the rollback guard for the collision mechanism.

### Files To Touch For Next Fix

- `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`

Possibly, only if source models should be normalized instead of runtime-generated SDF:

- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_doctor/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_nurse/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_patient/model.sdf`
- `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_visitor/model.sdf`

### Files Not To Touch For This Motion Fix

- `hospital_semantic_scene.yaml` unless test-scoping one pedestrian is explicitly needed
- `ugv_sim.launch.xml`
- robot model files
- backend/frontend/UI files
- static obstacle definitions
- room sign definitions
