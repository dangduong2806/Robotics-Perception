#!/usr/bin/env python3

import math
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist
from rclpy.clock import Clock, ClockType
from rclpy.node import Node


def _pose_value(pose, key, default=0.0):
    return float((pose or {}).get(key, default))


def _angle_wrap(value):
    while value > math.pi:
        value -= 2.0 * math.pi
    while value < -math.pi:
        value += 2.0 * math.pi
    return value


def _clamp(value, low, high):
    return max(low, min(high, value))


def _point_from_pose(pose):
    return {
        "x": _pose_value(pose, "x"),
        "y": _pose_value(pose, "y"),
        "z": _pose_value(pose, "z", 0.0),
        "yaw": _pose_value(pose, "yaw"),
    }


PEDESTRIAN_PROFILES = {
    "doctor": {
        "model": "Scrubs",
        "visual": "model://Scrubs/meshes/scrubs.obj",
        "radius": 0.34,
        "height": 1.65,
    },
    "nurse": {
        "model": "Nurse",
        "visual": "model://Nurse/meshes/Nurse.obj",
        "radius": 0.34,
        "height": 1.65,
    },
    "patient": {
        "model": "PatientFSit",
        "visual": "model://PatientFSit/meshes/PatientFSit.obj",
        "radius": 0.38,
        "height": 1.20,
    },
    "visitor": {
        "model": "FemaleVisitor",
        "visual": "model://FemaleVisitor/meshes/FemaleVisitor.obj",
        "radius": 0.34,
        "height": 1.65,
    },
}


class SemanticSceneSpawner(Node):
    """Spawn optional semantic signs, static obstacles, and moving pedestrians."""

    def __init__(self):
        super().__init__("semantic_scene_spawner")
        self.declare_parameter("scene_config", "")
        self.declare_parameter("world_name", "map")

        self.world_name = self.get_parameter("world_name").value
        config_path = self.get_parameter("scene_config").value
        if not config_path:
            config_path = str(
                Path(get_package_share_directory("robot_bringup"))
                / "config"
                / "ros2"
                / "hospital_semantic_scene.yaml"
            )

        self.config_path = Path(config_path)
        with self.config_path.open("r", encoding="utf-8") as f:
            self.scene = yaml.safe_load(f) or {}

        self.world_name = str(self.scene.get("world_name", self.world_name))
        self.spawn_delay_s = float(self.scene.get("spawn_delay_s", 8.0))
        self.control_rate_hz = max(1.0, float(self.scene.get("control_rate_hz", 10.0)))
        self.animation_experiment = self.scene.get("animation_experiment", {}) or {}
        self.animation_experiment_enabled = bool(self.animation_experiment.get("enabled", False))
        self.animation_experiment_targets = set(self.animation_experiment.get("targets", []) or [])
        self.subt_share = Path(get_package_share_directory("subt_cave_sim"))
        self.temp_dir = Path(tempfile.mkdtemp(prefix="c2_semantic_scene_"))
        self.health_report_path = Path("/tmp/c2_semantic_scene_health.log")
        self.bridge_processes = []
        self.pedestrians = []
        self.last_tick = time.monotonic()
        trace_targets = os.environ.get("C2_PED_TRACE_TARGETS", "ped_doctor_02,ped_visitor_02")
        self.controller_trace_targets = {
            target.strip() for target in trace_targets.split(",") if target.strip()
        }
        self.controller_trace_duration_s = max(
            0.0, float(os.environ.get("C2_PED_TRACE_DURATION_S", "30.0"))
        )
        self.controller_trace_path = Path(
            os.environ.get("C2_PED_TRACE_PATH", "/tmp/c2_ped_controller_trace.csv")
        )
        self.controller_trace_start_time = None
        self.controller_trace_header_written = False
        self.controller_trace_last_actual = {}
        self.wall_clock = Clock(clock_type=ClockType.STEADY_TIME)
        self.gz_node = None
        self.gz_pose_type = None
        self.gz_boolean_type = None
        self.gz_twist_type = None
        self._init_gz_transport()

        self.get_logger().info(f"Semantic scene config: {self.config_path}")
        if self.animation_experiment_enabled:
            self.get_logger().warn(
                "Animated actor experiment enabled for "
                f"{sorted(self.animation_experiment_targets)}. "
                "This keeps collision in a kinematic proxy and uses a separate actor visual."
            )
        self.get_logger().info(f"Waiting {self.spawn_delay_s:.1f}s for Gazebo world '{self.world_name}'...")
        self._startup_timer = self.create_timer(
            self.spawn_delay_s, self._startup_once, clock=self.wall_clock
        )
        self._control_timer = None

    def _init_gz_transport(self):
        try:
            from gz.msgs10.boolean_pb2 import Boolean
            from gz.msgs10.pose_pb2 import Pose
            from gz.msgs10.twist_pb2 import Twist as GzTwist
            from gz.transport13 import Node as GzNode
        except Exception as exc:
            self.get_logger().warn(f"Gazebo Python transport unavailable, pedestrians will not be kinematic: {exc}")
            return
        self.gz_node = GzNode()
        self.gz_pose_type = Pose
        self.gz_boolean_type = Boolean
        self.gz_twist_type = GzTwist
        self.get_logger().info("Gazebo Python transport ready for kinematic pedestrians.")

    def _startup_once(self):
        self.destroy_timer(self._startup_timer)
        self._spawn_room_signs()
        self._spawn_static_obstacles()
        self._spawn_pedestrians()
        if self.controller_trace_targets and self.controller_trace_duration_s > 0.0:
            self.controller_trace_start_time = time.monotonic()
            try:
                self.controller_trace_path.unlink(missing_ok=True)
            except Exception as exc:
                self.get_logger().debug(f"Could not reset controller trace file: {exc}")
            self.get_logger().info(
                "Controller trace enabled for "
                f"{sorted(self.controller_trace_targets)} -> {self.controller_trace_path} "
                f"for {self.controller_trace_duration_s:.1f}s"
            )
        self._control_timer = self.create_timer(
            1.0 / self.control_rate_hz, self._control_loop, clock=self.wall_clock
        )
        self._health_timer = self.create_timer(5.0, self._health_check_once, clock=self.wall_clock)
        self.get_logger().info(
            f"Semantic scene active: {len(self.pedestrians)} moving pedestrians, "
            f"{len(self.scene.get('static_obstacles', []))} static obstacles, "
            f"{len(self.scene.get('room_signs', []))} room signs."
        )

    def _run(self, args, timeout=20.0):
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=timeout)
        except Exception as exc:
            self.get_logger().error(f"Command failed to start: {' '.join(args)}: {exc}")
            return False
        if result.returncode != 0:
            self.get_logger().warn(
                f"Command failed ({result.returncode}): {' '.join(args)}\n"
                f"stdout={result.stdout.strip()}\nstderr={result.stderr.strip()}"
            )
            return False
        return True

    def _spawn_model_file(self, name, model_file, pose):
        args = [
            "ros2",
            "run",
            "ros_gz_sim",
            "create",
            "-world",
            self.world_name,
            "-name",
            str(name),
            "-file",
            str(model_file),
            "-x",
            str(_pose_value(pose, "x")),
            "-y",
            str(_pose_value(pose, "y")),
            "-z",
            str(_pose_value(pose, "z")),
            "-R",
            str(_pose_value(pose, "roll")),
            "-P",
            str(_pose_value(pose, "pitch")),
            "-Y",
            str(_pose_value(pose, "yaw")),
        ]
        for attempt in range(1, 4):
            try:
                result = subprocess.run(args, capture_output=True, text=True, timeout=45.0)
            except subprocess.TimeoutExpired as exc:
                if self._entity_exists(name):
                    self.get_logger().warn(
                        f"Spawn command timed out for {name} on attempt {attempt}, "
                        "but entity exists in Gazebo; treating spawn as successful."
                    )
                    return True
                self.get_logger().warn(
                    f"Spawn command timed out for {name} on attempt {attempt}: {exc}"
                )
                continue
            except Exception as exc:
                self.get_logger().error(
                    f"Command failed to start on attempt {attempt}: {' '.join(args)}: {exc}"
                )
                continue

            if result.returncode == 0:
                self.get_logger().info(f"Spawned {name} from {model_file}")
                return True

            self.get_logger().warn(
                f"Command failed on attempt {attempt} ({result.returncode}): {' '.join(args)}\n"
                f"stdout={result.stdout.strip()}\nstderr={result.stderr.strip()}"
            )
            if self._entity_exists(name):
                self.get_logger().warn(
                    f"Spawn command failed for {name} on attempt {attempt}, "
                    "but entity exists in Gazebo; treating spawn as successful."
                )
                return True

        self.get_logger().error(f"Failed to spawn {name} from {model_file} after 3 attempts.")
        return False

    def _entity_exists(self, name):
        try:
            result = subprocess.run(
                ["gz", "topic", "-e", "-t", f"/world/{self.world_name}/pose/info", "-n", "1"],
                capture_output=True,
                text=True,
                timeout=8.0,
            )
        except Exception as exc:
            self.get_logger().warn(f"{name}: entity existence check failed: {exc}")
            return False
        return result.returncode == 0 and f'name: "{name}"' in result.stdout

    def _spawn_room_signs(self):
        for sign in self.scene.get("room_signs", []):
            name = sign["name"]
            model_file = self._write_sign_model(sign)
            self._spawn_model_file(name, model_file, sign.get("pose", {}))

    def _write_sign_model(self, sign):
        label = str(sign.get("label", sign.get("name", "Room")))
        color = sign.get("color", [0.1, 0.2, 0.8, 1.0])
        rgba = " ".join(str(float(v)) for v in color)
        safe_name = str(sign.get("name", "room_sign"))
        path = self.temp_dir / f"{safe_name}.sdf"
        path.write_text(
            f"""<?xml version="1.0"?>
<sdf version="1.8">
  <model name="{safe_name}">
    <static>true</static>
    <link name="sign">
      <visual name="board">
        <geometry><box><size>1.25 0.04 0.42</size></box></geometry>
        <material><ambient>{rgba}</ambient><diffuse>{rgba}</diffuse></material>
      </visual>
      <visual name="label">
        <pose>-0.48 -0.035 0.02 1.5708 0 0</pose>
        <geometry>
          <text>
            <string>{label}</string>
            <font>DejaVu Sans</font>
            <size>0.18</size>
            <align>left</align>
          </text>
        </geometry>
        <material><ambient>1 1 1 1</ambient><diffuse>1 1 1 1</diffuse></material>
      </visual>
      <collision name="thin_collision">
        <geometry><box><size>1.25 0.04 0.42</size></box></geometry>
      </collision>
    </link>
  </model>
</sdf>
""",
            encoding="utf-8",
        )
        return path

    def _spawn_static_obstacles(self):
        for obstacle in self.scene.get("static_obstacles", []):
            model_name = obstacle["model"]
            model_file = self.subt_share / "models" / model_name / "model.sdf"
            self._spawn_model_file(obstacle["name"], model_file, obstacle.get("pose", {}))

    def _spawn_pedestrians(self):
        for item in self.scene.get("pedestrians", []):
            topic = f"/model/{item['name']}/cmd/vel"
            trajectory = self._build_pedestrian_trajectory(item)
            use_actor_animation = self._use_actor_animation(item)
            if use_actor_animation:
                self.get_logger().warn(
                    f"Animated actor experiment requested for {item['name']}, "
                    "but dynamic pedestrian physics mode keeps actor animation disabled."
                )
            model_file = self._prepare_dynamic_pedestrian_model(item, topic)
            start = item.get("start", {})
            start_pose = _point_from_pose(start)
            if not self._spawn_model_file(item["name"], model_file, start_pose):
                continue
            if not self._verify_spawned_pedestrian(item["name"], model_file):
                self.get_logger().warn(
                    f"Pedestrian {item['name']} spawned but health check did not confirm all expected state."
                )
            gz_publisher = self._create_gz_cmd_publisher(topic)

            actor_name = None
            points = [_point_from_pose(start)]
            for waypoint in item.get("waypoints") or []:
                points.append(
                    {
                        "x": float(waypoint["x"]),
                        "y": float(waypoint["y"]),
                        "z": start_pose["z"],
                        "yaw": start_pose["yaw"],
                    }
                )

            publisher = self.create_publisher(Twist, topic, 10)
            self.pedestrians.append(
                {
                    "name": item["name"],
                    "role": item.get("role", "person"),
                    "task": item.get("task", "patrol"),
                    "publisher": publisher,
                    "gz_publisher": gz_publisher,
                    "speed": float(item.get("speed_mps", 0.4)),
                    "script_start_time": time.monotonic(),
                    "trajectory": trajectory,
                    "duration": trajectory[-1]["time"] if trajectory else 1.0,
                    "actor_name": actor_name,
                    "points": points,
                    "target_index": 1 if len(points) > 1 else 0,
                    "direction": 1,
                    "pose": dict(start_pose),
                    "actual_pose_miss_count": 0,
                    "last_actual_pose_warning_time": 0.0,
                    "dwell_until": 0.0,
                    "dwell_s": max(0.0, float(item.get("dwell_s", 0.0))),
                }
            )
            self.get_logger().info(
                f"Pedestrian {item['name']} ({item.get('role', 'person')}) dynamic VelocityControl "
                f"source_model={item.get('model', self._pedestrian_profile(item)['model'])} task="
                f"{item.get('task', 'patrol')} speed={float(item.get('speed_mps', 0.4)):.2f}m/s "
                f"trajectory_points={len(trajectory)}"
            )

    def _prepare_dynamic_pedestrian_model(self, item, topic):
        name = str(item["name"])
        model_name = str(item.get("model", ""))
        source = self.subt_share / "models" / model_name / "model.sdf"
        if not model_name or not source.exists():
            raise FileNotFoundError(
                f"Dynamic pedestrian model '{model_name}' for {name} not found at {source}"
            )

        tree = ET.parse(source)
        root = tree.getroot()
        model = root.find("model")
        if model is None:
            raise RuntimeError(f"No <model> element in {source}")
        model.set("name", name)

        static = model.find("static")
        if static is None:
            static = ET.SubElement(model, "static")
        static.text = "false"

        motion_plugin = None
        for plugin in model.findall("plugin"):
            if plugin.get("name") == "gz::sim::systems::DiffDrive":
                motion_plugin = plugin
                break
        if motion_plugin is None:
            raise RuntimeError(f"DiffDrive plugin not found in {source}")
        motion_plugin.clear()
        motion_plugin.set("filename", "libgz-sim-velocity-control-system.so")
        motion_plugin.set("name", "gz::sim::systems::VelocityControl")
        ET.SubElement(motion_plugin, "topic").text = topic

        canonical_link = model.get("canonical_link")
        link = next(
            (candidate for candidate in model.findall("link") if candidate.get("name") == canonical_link),
            None,
        )
        if link is None:
            raise RuntimeError(f"{name}: canonical_link '{canonical_link}' missing in {source}")

        normalize_runtime_body = name == "ped_doctor_01"
        if normalize_runtime_body:
            profile = self._pedestrian_profile(item)
            height = float(item.get("collision_height", profile["height"]))

            link_pose = link.find("pose")
            if link_pose is None:
                link_pose = ET.Element("pose")
                link.insert(0, link_pose)
            link_pose.text = "0 0 0 0 0 0"

        gravity = link.find("gravity")
        if gravity is None:
            gravity = ET.Element("gravity")
            link.insert(0, gravity)
        gravity.text = "false"

        for candidate in list(model.findall("link")):
            if candidate is not link:
                model.remove(candidate)
        for joint in list(model.findall("joint")):
            model.remove(joint)

        inertial = link.find("inertial")
        if inertial is None:
            raise RuntimeError(f"{name}: canonical link has no inertial in {source}")
        inertial_pose = inertial.find("pose")
        if inertial_pose is None:
            inertial_pose = ET.Element("pose")
            inertial.insert(0, inertial_pose)
        if normalize_runtime_body:
            inertial_pose.text = f"0 0 {height / 2.0:.3f} 0 0 0"
            for collision in link.findall("collision"):
                collision_pose = collision.find("pose")
                if collision_pose is None:
                    collision_pose = ET.Element("pose")
                    collision.insert(0, collision_pose)
                collision_pose.text = f"0 0 {height / 2.0:.3f} 0 0 0"
            for visual in link.findall("visual"):
                visual_pose = visual.find("pose")
                if visual_pose is None:
                    visual_pose = ET.Element("pose")
                    visual.insert(0, visual_pose)
                visual_pose.text = "0 0 0 0 0 0"
        else:
            inertial_pose.text = "0 0 -0.82 0 0 0"

        velocity_decay = link.find("velocity_decay")
        if velocity_decay is None:
            velocity_decay = ET.SubElement(link, "velocity_decay")
        linear_decay = velocity_decay.find("linear")
        if linear_decay is None:
            linear_decay = ET.SubElement(velocity_decay, "linear")
        linear_decay.text = "0.05"
        angular_decay = velocity_decay.find("angular")
        if angular_decay is None:
            angular_decay = ET.SubElement(velocity_decay, "angular")
        angular_decay.text = "1.0"

        self._validate_dynamic_pedestrian_sdf(name, model, source)

        output = self.temp_dir / f"{name}_dynamic.sdf"
        tree.write(output, encoding="utf-8", xml_declaration=True)
        self.get_logger().info(f"Prepared dynamic pedestrian SDF for {name}: {output}")
        return output

    def _create_gz_cmd_publisher(self, topic):
        if self.gz_node is None or self.gz_twist_type is None:
            raise RuntimeError(f"Gazebo transport unavailable for dynamic command topic {topic}")
        publisher = self.gz_node.advertise(topic, self.gz_twist_type)
        if not publisher.valid():
            raise RuntimeError(f"Failed to advertise Gazebo command topic {topic}")
        self.get_logger().info(f"Advertised direct Gazebo cmd_vel publisher for {topic}")
        return publisher

    def _validate_dynamic_pedestrian_sdf(self, name, model, source):
        canonical_link = model.get("canonical_link")
        links = {link.get("name"): link for link in model.findall("link")}
        if not canonical_link or canonical_link not in links:
            raise RuntimeError(f"{name}: canonical_link '{canonical_link}' missing in {source}")

        link = links[canonical_link]
        if link.find("visual") is None:
            raise RuntimeError(f"{name}: canonical link has no visual in {source}")
        if link.find("collision") is None:
            raise RuntimeError(f"{name}: canonical link has no collision in {source}")
        if link.find("inertial") is None:
            raise RuntimeError(f"{name}: canonical link has no inertial in {source}")

    def _start_cmd_vel_bridge(self, topic):
        args = [
            "ros2",
            "run",
            "ros_gz_bridge",
            "parameter_bridge",
            f"{topic}@geometry_msgs/msg/Twist@gz.msgs.Twist",
        ]
        try:
            process = subprocess.Popen(args)
        except Exception as exc:
            self.get_logger().error(f"Failed to start cmd_vel bridge for {topic}: {exc}")
            return
        self.bridge_processes.append(process)
        self.get_logger().info(f"Started ROS-Gazebo cmd_vel bridge for {topic}")

    def _verify_spawned_pedestrian(self, name, model_file):
        try:
            result = subprocess.run(
                ["gz", "topic", "-e", "-t", f"/world/{self.world_name}/pose/info", "-n", "1"],
                capture_output=True,
                text=True,
                timeout=8.0,
            )
        except Exception as exc:
            self.get_logger().warn(f"{name}: pose/info health check failed to run: {exc}")
            return False
        if result.returncode != 0:
            self.get_logger().warn(
                f"{name}: pose/info health check failed rc={result.returncode} stderr={result.stderr.strip()}"
            )
            return False
        output = result.stdout
        checks = {
            "model": f'name: "{name}"' in output,
            "canonical_link": 'name: "base_link"' in output,
            "visual": 'name: "human_visual"' in output,
        }
        if not all(checks.values()):
            self.get_logger().warn(f"{name}: health checks={checks} model_file={model_file}")
            return False
        self.get_logger().info(f"{name}: health checks passed {checks}")
        return True

    def _use_actor_animation(self, item):
        return (
            self.animation_experiment_enabled
            and str(item.get("name", "")) in self.animation_experiment_targets
        )

    def _pedestrian_profile(self, item):
        role = str(item.get("role", "visitor"))
        return PEDESTRIAN_PROFILES.get(role, PEDESTRIAN_PROFILES["visitor"])

    def _write_pedestrian_model(self, item):
        name = str(item["name"])
        profile = dict(self._pedestrian_profile(item))
        if "source_model" in item:
            profile["model"] = str(item["source_model"])
        visual = str(item.get("visual_uri", profile["visual"]))
        radius = float(item.get("collision_radius", profile["radius"]))
        height = float(item.get("collision_height", profile["height"]))
        path = self.temp_dir / f"{name}.sdf"
        path.write_text(
            f"""<?xml version="1.0"?>
<sdf version="1.8">
  <model name="{name}">
    <static>true</static>
    <link name="body">
      <visual name="visual">
        <geometry>
          <mesh>
            <uri>{visual}</uri>
          </mesh>
        </geometry>
      </visual>
      <collision name="collision">
        <pose>0 0 {height / 2.0:.3f} 0 0 0</pose>
        <geometry>
          <cylinder>
            <radius>{radius:.3f}</radius>
            <length>{height:.3f}</length>
          </cylinder>
        </geometry>
      </collision>
    </link>
  </model>
</sdf>
""",
            encoding="utf-8",
        )
        return path

    def _write_pedestrian_collision_proxy_model(self, item):
        name = str(item["name"])
        profile = dict(self._pedestrian_profile(item))
        radius = float(item.get("collision_radius", profile["radius"]))
        height = float(item.get("collision_height", profile["height"]))
        path = self.temp_dir / f"{name}.sdf"
        path.write_text(
            f"""<?xml version="1.0"?>
<sdf version="1.8">
  <model name="{name}">
    <static>true</static>
    <link name="body">
      <collision name="collision">
        <pose>0 0 {height / 2.0:.3f} 0 0 0</pose>
        <geometry>
          <cylinder>
            <radius>{radius:.3f}</radius>
            <length>{height:.3f}</length>
          </cylinder>
        </geometry>
      </collision>
    </link>
  </model>
</sdf>
""",
            encoding="utf-8",
        )
        return path

    def _write_pedestrian_actor_model(self, item, actor_name, trajectory):
        skin = str(
            item.get(
                "actor_skin",
                self.animation_experiment.get(
                    "actor_skin", "model://actor/meshes/SKIN_man_blue_shirt.dae"
                ),
            )
        )
        animation = str(
            item.get(
                "actor_animation",
                self.animation_experiment.get(
                    "actor_animation", "model://actor/meshes/ANIMATION_walking.dae"
                ),
            )
        )
        z_offset = float(item.get("actor_z_offset", self.animation_experiment.get("actor_z_offset", 0.1)))
        waypoints = []
        for point in trajectory:
            waypoints.append(
                f"""          <waypoint>
            <time>{point['time']:.3f}</time>
            <pose>{point['x']:.3f} {point['y']:.3f} {point.get('z', 0.0) + z_offset:.3f} 0 0 {point['yaw']:.3f}</pose>
          </waypoint>"""
            )
        path = self.temp_dir / f"{actor_name}.sdf"
        path.write_text(
            f"""<?xml version="1.0"?>
<sdf version="1.8">
  <actor name="{actor_name}">
    <skin>
      <filename>{skin}</filename>
      <scale>1.0</scale>
    </skin>
    <animation name="walking">
      <filename>{animation}</filename>
      <scale>1.0</scale>
      <interpolate_x>true</interpolate_x>
    </animation>
    <script>
      <loop>true</loop>
      <delay_start>0.0</delay_start>
      <auto_start>true</auto_start>
      <trajectory id="0" type="walking">
{chr(10).join(waypoints)}
      </trajectory>
    </script>
  </actor>
</sdf>
""",
            encoding="utf-8",
        )
        return path

    def _build_pedestrian_trajectory(self, item):
        start = _point_from_pose(item.get("start", {}))
        points = [start]
        for waypoint in item.get("waypoints") or []:
            points.append({
                "x": float(waypoint["x"]),
                "y": float(waypoint["y"]),
                "z": start["z"],
                "yaw": start["yaw"],
            })
        if len(points) == 1:
            return [{"time": 0.0, **start}]

        loop_points = points + list(reversed(points[:-1]))
        speed = max(0.05, float(item.get("speed_mps", 0.4)))
        dwell_s = max(0.0, float(item.get("dwell_s", 0.0)))
        trajectory = []
        current_time = 0.0
        first_yaw = math.atan2(loop_points[1]["y"] - loop_points[0]["y"], loop_points[1]["x"] - loop_points[0]["x"])
        trajectory.append({**loop_points[0], "yaw": first_yaw, "time": current_time})

        for index in range(1, len(loop_points)):
            prev = loop_points[index - 1]
            current = loop_points[index]
            dx = current["x"] - prev["x"]
            dy = current["y"] - prev["y"]
            dist = math.hypot(dx, dy)
            yaw = trajectory[-1]["yaw"] if dist < 1e-6 else math.atan2(dy, dx)
            current_time += dist / speed
            trajectory.append({**current, "yaw": yaw, "time": current_time})
            if dwell_s > 0.0 and index < len(loop_points) - 1:
                current_time += dwell_s
                trajectory.append({**current, "yaw": yaw, "time": current_time})

        if trajectory[-1]["time"] <= 0.0:
            trajectory[-1]["time"] = 1.0
        return trajectory

    def _control_loop(self):
        now = time.monotonic()
        dt = max(0.001, min(0.2, now - self.last_tick))
        self.last_tick = now
        actual_poses = self._read_actual_pedestrian_poses(
            [ped["name"] for ped in self.pedestrians]
        )
        for ped in self.pedestrians:
            actual_pose = actual_poses.get(ped["name"])
            cmd = self._command_for_pedestrian(ped, dt, now, actual_pose)
            self._trace_controller_step(ped, cmd, actual_poses.get(ped["name"]), now)
            ped["publisher"].publish(cmd)
            self._publish_gz_command(ped, cmd)

    def _read_actual_pedestrian_poses(self, names):
        names = set(names or [])
        if not names:
            return {}
        try:
            result = subprocess.run(
                ["gz", "topic", "-e", "-t", f"/world/{self.world_name}/pose/info", "-n", "1"],
                capture_output=True,
                text=True,
                timeout=0.5,
            )
        except Exception as exc:
            self.get_logger().debug(f"Pedestrian actual pose read failed: {exc}")
            return {}
        if result.returncode != 0:
            self.get_logger().debug(f"Pedestrian actual pose read rc={result.returncode}")
            return {}
        poses = {}
        for name in names:
            pose = self._extract_trace_pose(result.stdout, name)
            if pose is not None:
                poses[name] = pose
        return poses

    def _controller_trace_active(self, now):
        if not self.controller_trace_targets or self.controller_trace_duration_s <= 0.0:
            return False
        if self.controller_trace_start_time is None:
            return False
        return now - self.controller_trace_start_time <= self.controller_trace_duration_s

    def _extract_trace_pose(self, output, name):
        marker = f'name: "{name}"'
        index = output.find(marker)
        if index < 0:
            return None
        start = output.rfind("pose {", 0, index)
        if start < 0:
            return None
        end = output.find("\npose {", index + 1)
        block = output[start:end if end >= 0 else len(output)]

        def scalar(section, key, default=0.0):
            match = re.search(rf"{section} \{{.*?\n\s*{key}: ([^\n]+)", block, re.S)
            return float(match.group(1)) if match else default

        x = scalar("position", "x")
        y = scalar("position", "y")
        z = scalar("position", "z")
        qx = scalar("orientation", "x")
        qy = scalar("orientation", "y")
        qz = scalar("orientation", "z")
        qw = scalar("orientation", "w", 1.0)
        roll = math.atan2(2.0 * (qw * qx + qy * qz), 1.0 - 2.0 * (qx * qx + qy * qy))
        sinp = 2.0 * (qw * qy - qz * qx)
        pitch = math.copysign(math.pi / 2.0, sinp) if abs(sinp) >= 1.0 else math.asin(sinp)
        yaw = math.atan2(2.0 * (qw * qz + qx * qy), 1.0 - 2.0 * (qy * qy + qz * qz))
        return {"x": x, "y": y, "z": z, "roll": roll, "pitch": pitch, "yaw": yaw}

    def _trace_controller_step(self, ped, cmd, actual, now):
        if not self._controller_trace_active(now) or ped["name"] not in self.controller_trace_targets:
            return
        internal = ped["pose"]
        target = (ped.get("points") or [internal])[ped.get("target_index", 0)]
        dx = float(target["x"]) - float(internal["x"])
        dy = float(target["y"]) - float(internal["y"])
        desired_yaw = math.atan2(dy, dx)
        yaw_error = _angle_wrap(desired_yaw - float(internal["yaw"]))
        actual = actual or {}
        actual_x = actual.get("x", float("nan"))
        actual_y = actual.get("y", float("nan"))
        actual_z = actual.get("z", float("nan"))
        actual_yaw = actual.get("yaw", float("nan"))
        delta_xy = (
            math.hypot(float(internal["x"]) - actual_x, float(internal["y"]) - actual_y)
            if actual
            else float("nan")
        )
        delta_yaw = _angle_wrap(float(internal["yaw"]) - actual_yaw) if actual else float("nan")
        actual_linear = float("nan")
        actual_angular = float("nan")
        last = self.controller_trace_last_actual.get(ped["name"])
        if actual and last is not None:
            dt = max(1e-6, now - last["time"])
            actual_linear = math.hypot(actual_x - last["x"], actual_y - last["y"]) / dt
            actual_angular = _angle_wrap(actual_yaw - last["yaw"]) / dt
        if actual:
            self.controller_trace_last_actual[ped["name"]] = {
                "time": now,
                "x": actual_x,
                "y": actual_y,
                "yaw": actual_yaw,
            }
        self._write_controller_trace_row(
            [
                f"{now:.6f}",
                ped["name"],
                ped.get("target_index", 0),
                f"{float(target['x']):.6f}",
                f"{float(target['y']):.6f}",
                f"{float(internal['x']):.6f}",
                f"{float(internal['y']):.6f}",
                f"{float(internal.get('z', 0.0)):.6f}",
                f"{float(internal['yaw']):.6f}",
                f"{actual_x:.6f}",
                f"{actual_y:.6f}",
                f"{actual_z:.6f}",
                f"{actual.get('roll', float('nan')):.6f}",
                f"{actual.get('pitch', float('nan')):.6f}",
                f"{actual_yaw:.6f}",
                f"{delta_xy:.6f}",
                f"{delta_yaw:.6f}",
                f"{yaw_error:.6f}",
                f"{float(cmd.linear.x):.6f}",
                f"{float(cmd.angular.z):.6f}",
                f"{actual_linear:.6f}",
                f"{actual_angular:.6f}",
            ]
        )

    def _write_controller_trace_row(self, row):
        header = [
            "time_monotonic",
            "name",
            "target_index",
            "target_x",
            "target_y",
            "internal_x",
            "internal_y",
            "internal_z",
            "internal_yaw",
            "actual_x",
            "actual_y",
            "actual_z",
            "actual_roll",
            "actual_pitch",
            "actual_yaw",
            "delta_xy",
            "delta_yaw",
            "yaw_error_internal",
            "cmd_linear_x",
            "cmd_angular_z",
            "actual_linear_speed",
            "actual_angular_speed",
        ]
        try:
            with self.controller_trace_path.open("a", encoding="utf-8") as f:
                if not self.controller_trace_header_written:
                    f.write(",".join(header) + "\n")
                    self.controller_trace_header_written = True
                f.write(",".join(str(value) for value in row) + "\n")
        except Exception as exc:
            self.get_logger().debug(f"Controller trace write failed: {exc}")

    def _publish_gz_command(self, ped, cmd):
        publisher = ped.get("gz_publisher")
        if publisher is None:
            return
        message = self.gz_twist_type()
        message.linear.x = float(cmd.linear.x)
        message.linear.y = float(cmd.linear.y)
        message.linear.z = float(cmd.linear.z)
        message.angular.x = float(cmd.angular.x)
        message.angular.y = float(cmd.angular.y)
        message.angular.z = float(cmd.angular.z)
        if not publisher.publish_raw(message.SerializeToString(), "gz.msgs.Twist"):
            self.get_logger().error(f"Failed to publish Gazebo Twist for {ped['name']}")

    def _health_check_once(self):
        self.destroy_timer(self._health_timer)
        expected_pedestrians = [ped["name"] for ped in self.pedestrians]
        expected_actors = [ped["actor_name"] for ped in self.pedestrians if ped.get("actor_name")]
        expected_static = [item["name"] for item in self.scene.get("static_obstacles", [])]
        expected_signs = [item["name"] for item in self.scene.get("room_signs", [])]
        expected = expected_pedestrians + expected_actors + expected_static + expected_signs
        try:
            result = subprocess.run(
                ["gz", "topic", "-e", "-t", f"/world/{self.world_name}/pose/info", "-n", "1"],
                capture_output=True,
                text=True,
                timeout=8.0,
            )
        except Exception as exc:
            message = f"SEMANTIC_HEALTH FAIL pose_info_unavailable: {exc}"
            self._write_health_report(message)
            self.get_logger().warn(message)
            return

        if result.returncode != 0:
            message = f"SEMANTIC_HEALTH FAIL pose_info_returncode={result.returncode} stderr={result.stderr.strip()}"
            self._write_health_report(message)
            self.get_logger().warn(message)
            return

        output = result.stdout
        missing = [name for name in expected if f'name: "{name}"' not in output]
        blockers = [name for name in expected_pedestrians if f'name: "{name}_blocker"' in output]
        if missing or blockers:
            message = f"SEMANTIC_HEALTH FAIL missing={missing} unexpected_blockers={blockers}"
            self._write_health_report(message)
            self.get_logger().warn(message)
            return

        actor_health = f"animated_actors={len(expected_actors)} " if expected_actors else ""
        message = (
            f"SEMANTIC_HEALTH PASS pedestrians={len(expected_pedestrians)} "
            f"static_obstacles={len(expected_static)} room_signs={len(expected_signs)} "
            f"{actor_health}"
            "mode=visual+collision no_blockers=true"
        )
        self._write_health_report(message)
        self.get_logger().info(message)

    def _write_health_report(self, message):
        try:
            self.health_report_path.write_text(
                f"{time.strftime('%Y-%m-%d %H:%M:%S')} {message}\n",
                encoding="utf-8",
            )
        except Exception as exc:
            self.get_logger().debug(f"Could not write semantic health report: {exc}")

    def _command_for_pedestrian(self, ped, dt, now, actual_pose=None):
        cmd = Twist()
        points = ped.get("points") or []
        if len(points) < 2:
            return cmd

        if now < ped.get("dwell_until", 0.0):
            return cmd

        pose = ped["pose"]
        if actual_pose:
            pose["x"] = float(actual_pose["x"])
            pose["y"] = float(actual_pose["y"])
            pose["z"] = float(actual_pose.get("z", pose.get("z", 0.0)))
            pose["yaw"] = float(actual_pose["yaw"])
            ped["actual_pose_miss_count"] = 0
        else:
            ped["actual_pose_miss_count"] = ped.get("actual_pose_miss_count", 0) + 1
            if (
                ped["actual_pose_miss_count"] > 3
                and now - ped.get("last_actual_pose_warning_time", 0.0) > 5.0
            ):
                ped["last_actual_pose_warning_time"] = now
                self.get_logger().warn(
                    f"{ped['name']}: actual Gazebo pose unavailable for "
                    f"{ped['actual_pose_miss_count']} control cycles; using last known pose fallback."
                )
        target = points[ped["target_index"]]
        dx = target["x"] - pose["x"]
        dy = target["y"] - pose["y"]
        distance = math.hypot(dx, dy)

        if distance < 0.18:
            next_index = ped["target_index"] + ped["direction"]
            if next_index >= len(points) or next_index < 0:
                ped["direction"] *= -1
                next_index = ped["target_index"] + ped["direction"]
            ped["target_index"] = next_index
            ped["dwell_until"] = now + ped.get("dwell_s", 0.0)
            return cmd

        desired_yaw = math.atan2(dy, dx)
        yaw_error = _angle_wrap(desired_yaw - pose["yaw"])
        angular = _clamp(2.2 * yaw_error, -1.2, 1.2)
        linear = ped["speed"] if abs(yaw_error) < 0.75 else min(0.08, ped["speed"])

        cmd.linear.x = float(linear)
        cmd.angular.z = float(angular)
        return cmd

    def _sample_trajectory(self, ped, now):
        trajectory = ped["trajectory"]
        duration = max(0.001, ped["duration"])
        script_time = (now - ped["script_start_time"]) % duration
        for index in range(len(trajectory) - 1):
            a = trajectory[index]
            b = trajectory[index + 1]
            if a["time"] <= script_time <= b["time"]:
                span = max(1e-6, b["time"] - a["time"])
                ratio = _clamp((script_time - a["time"]) / span, 0.0, 1.0)
                x = a["x"] + (b["x"] - a["x"]) * ratio
                y = a["y"] + (b["y"] - a["y"]) * ratio
                z = a["z"] + (b["z"] - a["z"]) * ratio
                dx = b["x"] - a["x"]
                dy = b["y"] - a["y"]
                dist = math.hypot(dx, dy)
                yaw = a["yaw"] if dist < 1e-6 else math.atan2(dy, dx)
                linear = 0.0 if dist < 1e-6 else ped["speed"]
                return {"x": x, "y": y, "z": z, "yaw": yaw}, linear
        last = trajectory[-1]
        return {"x": last["x"], "y": last["y"], "z": last["z"], "yaw": last["yaw"]}, 0.0

    def _set_kinematic_pose(self, name, ped):
        if self.gz_node is None:
            return
        pose = self.gz_pose_type()
        pose.name = name
        pose.position.x = float(ped["x"])
        pose.position.y = float(ped["y"])
        pose.position.z = float(ped.get("z", 0.0))
        half_yaw = 0.5 * float(ped["yaw"])
        pose.orientation.z = math.sin(half_yaw)
        pose.orientation.w = math.cos(half_yaw)
        ok, response = self.gz_node.request(
            f"/world/{self.world_name}/set_pose",
            pose,
            self.gz_pose_type,
            self.gz_boolean_type,
            200,
        )
        if not ok or not getattr(response, "data", False):
            self.get_logger().debug(f"set_pose failed for {name}")

    def destroy_node(self):
        for ped in getattr(self, "pedestrians", []):
            try:
                if rclpy.ok():
                    ped["publisher"].publish(Twist())
            except Exception:
                pass
        for process in getattr(self, "bridge_processes", []):
            if process.poll() is None:
                process.terminate()
        super().destroy_node()


def main():
    rclpy.init()
    node = SemanticSceneSpawner()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
