import yaml

from src.core import ControlCommand, EnvironmentStatus, Observation, Pose2D, StepResult
from .base_env import BaseSimEnvironment
from .hospital_scene import load_hospital_scene_spec
from .ros2_hospital_bridge import Ros2HospitalBridge


class RosnavHospitalEnv(BaseSimEnvironment):
    """
    ROS/Gazebo hospital adapter for rosnav-arena 3.0 / UGV simulation.

    The class records the exact topic contract required by workflow.md. It can be
    wired to rclpy/roslibpy later without changing perception, planning, or
    navigation modules.
    """

    DEFAULT_TOPICS = {
        "lidar_points": "/smb_arl/lidar/points",
        "rgb": "/smb_arl/cam/rgb",
        "depth": "/smb_arl/cam/depth",
        "depth_point_cloud": "/smb_arl/cam/pc",
        "odom": "/smb_arl/odom",
        "tf": "/tf",
        "clock": "/clock",
        "cmd_vel": "/smb_arl/cmd/vel",
        "downsampled_points": "/smb_arl/lidar/points_downsampled",
        "planner_path": "/gbplanner_path",
        "global_camera": "/global_camera/image",
    }

    def __init__(self, config_dict):
        if isinstance(config_dict, str):
            with open(config_dict, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = config_dict or {}

        self.robot_namespace = self.config.get("robot_namespace", "smb_arl")
        self.backend = self.config.get("backend", "rosnav_hospital")
        self.topics = dict(self.DEFAULT_TOPICS)
        self.topics.update(self.config.get("topics", {}))
        self.live_execution = bool(self.config.get("live_execution", False))
        self.command_duration_s = float(self.config.get("command_duration_s", 0.25))
        self.publish_rate_hz = float(self.config.get("publish_rate_hz", 10.0))
        self.velocity_smoother_config = dict(self.config.get("velocity_smoother", {}) or {})
        self.scene_spec = load_hospital_scene_spec(self.config)
        self.last_observation = Observation(odom=Pose2D(), topics=self.topics)
        self.ros2_bridge = None

        print("🏥 Khởi tạo adapter hospital/rosnav-arena với topic contract:")
        for key, value in self.topics.items():
            print(f"   - {key}: {value}")
        if self.live_execution:
            self.ros2_bridge = Ros2HospitalBridge(
                topics=self.topics,
                command_duration_s=self.command_duration_s,
                publish_rate_hz=self.publish_rate_hz,
                velocity_smoother_config=self.velocity_smoother_config,
            )
            print("✅ ROS2 live execution enabled: commands publish to cmd_vel.")
        else:
            print("ℹ️ Adapter đang ở chế độ contract/stub. Bật live_execution khi nối rclpy/ROS bridge.")
        if self.scene_spec.objects:
            print(f"🧭 Loaded {len(self.scene_spec.objects)} editable hospital object specs.")

    def reset(self):
        return self.observe()

    def observe(self):
        if self.ros2_bridge is not None:
            self.last_observation = self.ros2_bridge.observe()
        return self.last_observation

    def execute(self, command: ControlCommand):
        if self.ros2_bridge is not None:
            observation, info = self.ros2_bridge.execute(command)
            self.last_observation = observation
            return StepResult(
                observation=self.last_observation,
                success=True,
                done=command.discrete_action == "Pass",
                info=info,
            )

        self.last_observation.raw = {
            "cmd_vel_topic": self.topics["cmd_vel"],
            "linear_x": command.linear_x,
            "angular_z": command.angular_z,
            "discrete_action": command.discrete_action,
        }
        return StepResult(
            observation=self.last_observation,
            success=True,
            done=command.discrete_action == "Pass",
            info={
                "stubbed": True,
                "cmd_vel_topic": self.topics["cmd_vel"],
                "linear_x": command.linear_x,
                "angular_z": command.angular_z,
            },
        )

    def status(self):
        return EnvironmentStatus(
            name=self.config.get("world", "hospital"),
            backend=self.backend,
            robot_namespace=self.robot_namespace,
            topics=self.topics,
            supports_live_execution=self.live_execution,
        )

    def semantic_costs(self):
        return self.scene_spec.semantic_costs()

    def object_catalog(self):
        return self.scene_spec.object_catalog()

    def close(self):
        if self.ros2_bridge is not None:
            self.ros2_bridge.close()
