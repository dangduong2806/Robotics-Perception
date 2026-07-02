import math
import time
from dataclasses import fields
from typing import Optional

from src.core import ControlCommand, Observation, Pose2D
from src.navigation.velocity_smoother import VelocitySmoother, VelocitySmootherConfig


class Ros2HospitalBridge:
    """ROS2 IO boundary for the hospital Gazebo environment."""

    def __init__(
        self,
        topics,
        node_name="c2_hospital_env",
        command_duration_s=0.25,
        publish_rate_hz=10.0,
        velocity_smoother_config=None,
    ):
        try:
            import rclpy
            from geometry_msgs.msg import Twist
            from nav_msgs.msg import Odometry
            from sensor_msgs.msg import PointCloud2
        except ImportError as exc:
            raise ImportError(
                "live_execution=true requires ROS2 Python packages. "
                "Run this inside the ROS2/Gazebo environment and source the workspace, "
                "for example: source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash"
            ) from exc

        self.rclpy = rclpy
        self.Twist = Twist
        self.Odometry = Odometry
        self.PointCloud2 = PointCloud2
        self.topics = topics
        self.command_duration_s = max(0.0, float(command_duration_s))
        self.publish_rate_hz = max(1.0, float(publish_rate_hz))
        self.velocity_smoother = self._build_velocity_smoother(velocity_smoother_config)
        self.latest_odom: Optional[Pose2D] = None
        self.latest_point_cloud = None

        if not self.rclpy.ok():
            self.rclpy.init(args=None)

        self.node = self.rclpy.create_node(node_name)
        
        from rclpy.qos import qos_profile_sensor_data
        
        self.cmd_pub = self.node.create_publisher(self.Twist, self.topics["cmd_vel"], 10)
        self.odom_sub = self.node.create_subscription(
            self.Odometry,
            self.topics["odom"],
            self._on_odom,
            10,
        )
        self.point_cloud_sub = self.node.create_subscription(
            self.PointCloud2,
            self.topics["lidar_points"],
            self._on_point_cloud,
            qos_profile_sensor_data,
        )
        
        # Thêm Subscription cho RGB Camera
        from sensor_msgs.msg import Image
        from cv_bridge import CvBridge
        self.Image = Image
        self.cv_bridge = CvBridge()
        self.latest_rgb = None
        self.latest_depth = None
        
        self.rgb_sub = self.node.create_subscription(
            self.Image,
            self.topics["rgb"],
            self._on_rgb,
            qos_profile_sensor_data,
        )
        
        # Subscribe to Depth Camera
        self.depth_sub = self.node.create_subscription(
            self.Image,
            self.topics["depth"],
            self._on_depth,
            qos_profile_sensor_data,
        )
        
        # Subscribe to Global Overhead Camera
        self.global_cam_sub = self.node.create_subscription(
            self.Image,
            self.topics.get("global_camera", "/global_camera/image"),
            self._on_global_camera,
            qos_profile_sensor_data,
        )

        self.node.get_logger().info(
            f"ROS2 hospital bridge live: cmd_vel={self.topics['cmd_vel']}, "
            f"odom={self.topics['odom']}, lidar={self.topics['lidar_points']}, rgb={self.topics['rgb']}, "
            f"depth={self.topics['depth']}, "
            f"global_camera={self.topics.get('global_camera', '/global_camera/image')}, "
            f"publish_rate_hz={self.publish_rate_hz}, command_duration_s={self.command_duration_s}, "
            f"velocity_smoother={self.velocity_smoother.metadata() if self.velocity_smoother else {'enabled': False}}"
        )
        
        # Get robot namespace from topics
        self.robot_namespace = "smb_arl_1"
        for val in self.topics.values():
            if "smb_arl_" in val:
                parts = val.split("/")
                for p in parts:
                    if p.startswith("smb_arl_"):
                        self.robot_namespace = p
                        break
                break

        # Start background spinning thread to process all incoming messages
        import threading
        self.executor = self.rclpy.executors.SingleThreadedExecutor()
        self.executor.add_node(self.node)
        self.spin_thread = threading.Thread(target=self._spin, daemon=True)
        self.spin_thread.start()

    def _spin(self):
        from src.core.robot_state import set_thread_robot_namespace
        set_thread_robot_namespace(self.robot_namespace)
        self.executor.spin()

    def _on_rgb(self, msg):
        try:
            # VLM cần ảnh hệ màu RGB
            cv_image = self.cv_bridge.imgmsg_to_cv2(msg, "rgb8")
            self.latest_rgb = cv_image
            
            # Đồng bộ sang RobotState để tách biệt API với Sim Engine
            from src.core import shared_robot_state
            shared_robot_state.latest_rgb = cv_image
        except Exception as e:
            self.node.get_logger().error(f"Failed to convert RGB image: {e}")

    def _on_depth(self, msg):
        try:
            cv_image = self.cv_bridge.imgmsg_to_cv2(msg, "32FC1")
            self.latest_depth = cv_image
            from src.core import shared_robot_state
            shared_robot_state.latest_depth = cv_image
        except Exception as e:
            self.node.get_logger().error(f"Failed to convert depth image: {e}")

    def _on_global_camera(self, msg):
        try:
            cv_image = self.cv_bridge.imgmsg_to_cv2(msg, "rgb8")
            from src.core import shared_robot_state
            shared_robot_state.latest_top = cv_image
        except Exception as e:
            self.node.get_logger().error(f"Failed to convert Global Overhead image: {e}")

    def _build_velocity_smoother(self, config_dict):
        options = dict(config_dict or {})
        if options.get("enabled", True) is False:
            return None

        valid_keys = {field.name for field in fields(VelocitySmootherConfig)}
        filtered = {key: value for key, value in options.items() if key in valid_keys}
        config = VelocitySmootherConfig(**filtered)
        if not config.enabled:
            return None
        return VelocitySmoother(config)

    def observe(self):
        # We don't need manual spin_once since the background thread handles it
        time.sleep(0.05) # slight delay to ensure latest frames if needed
        return Observation(
            rgb=self.latest_rgb,
            depth=self.latest_depth,
            point_cloud=self.latest_point_cloud,
            odom=self.latest_odom or Pose2D(),
            tf={},
            raw={
                "ros2_live": True,
                "has_odom": self.latest_odom is not None,
                "has_point_cloud": self.latest_point_cloud is not None,
                "has_rgb": self.latest_rgb is not None,
                "has_depth": self.latest_depth is not None,
            },
            topics=self.topics,
        )

    def execute(self, command: ControlCommand):
        target_linear_x = float(command.linear_x)
        target_angular_z = float(command.angular_z)
        sleep_s = 1.0 / self.publish_rate_hz
        duration_s = self.command_duration_s
        if self.velocity_smoother and self._is_stop_command(target_linear_x, target_angular_z):
            duration_s = max(duration_s, min(0.75, self.velocity_smoother.time_to_target(0.0, 0.0) + sleep_s))

        deadline = time.monotonic() + duration_s
        published = 0
        final_linear_x = target_linear_x
        final_angular_z = target_angular_z
        last_step = None
        last_publish_time = time.monotonic() - sleep_s

        if duration_s <= 0:
            final_linear_x, final_angular_z, last_step = self._publish_smoothed_twist(
                target_linear_x,
                target_angular_z,
                sleep_s,
            )
            published = 1
            self.spin_once(timeout_sec=0.01)
        else:
            while time.monotonic() < deadline:
                now = time.monotonic()
                dt = now - last_publish_time
                last_publish_time = now
                final_linear_x, final_angular_z, last_step = self._publish_smoothed_twist(
                    target_linear_x,
                    target_angular_z,
                    dt,
                )
                published += 1
                self.spin_once(timeout_sec=0.0)
                time.sleep(sleep_s)

        return self.observe(), {
            "ros2_live": True,
            "cmd_vel_topic": self.topics["cmd_vel"],
            "linear_x": final_linear_x,
            "angular_z": final_angular_z,
            "target_linear_x": target_linear_x,
            "target_angular_z": target_angular_z,
            "published_messages": published,
            "command_duration_s": duration_s,
            "publish_rate_hz": self.publish_rate_hz,
            "velocity_smoother": self._smoother_info(last_step),
        }

    def _publish_smoothed_twist(self, target_linear_x, target_angular_z, dt):
        if self.velocity_smoother:
            smoothed = self.velocity_smoother.step(target_linear_x, target_angular_z, dt)
            linear_x = smoothed.linear_x
            angular_z = smoothed.angular_z
        else:
            smoothed = None
            linear_x = float(target_linear_x)
            angular_z = float(target_angular_z)

        twist = self.Twist()
        twist.linear.x = float(linear_x)
        twist.angular.z = float(angular_z)
        self.cmd_pub.publish(twist)
        return float(linear_x), float(angular_z), smoothed

    def _smoother_info(self, last_step):
        if not self.velocity_smoother:
            return {"enabled": False}
        info = self.velocity_smoother.metadata()
        if last_step is not None:
            info.update(
                {
                    "linear_delta": round(float(last_step.linear_delta), 4),
                    "angular_delta": round(float(last_step.angular_delta), 4),
                    "reached_target": bool(last_step.reached_target),
                }
            )
        return info

    def _is_stop_command(self, linear_x, angular_z):
        epsilon = self.velocity_smoother.config.epsilon if self.velocity_smoother else 1e-3
        return abs(float(linear_x)) <= epsilon and abs(float(angular_z)) <= epsilon

    def stop(self):
        if not hasattr(self, "cmd_pub"):
            return
        twist = self.Twist()
        self.cmd_pub.publish(twist)
        if self.velocity_smoother:
            self.velocity_smoother.reset()
        self.spin_once(timeout_sec=0.05)

    def close(self):
        if not hasattr(self, "node"):
            return
        self.stop()
        self.node.destroy_node()

    def spin_once(self, timeout_sec=0.0):
        # We use a background thread for spinning now, so manual spin_once is disabled
        # Just sleep to preserve timing behavior
        if timeout_sec > 0:
            time.sleep(timeout_sec)

    def _on_odom(self, msg):
        q = msg.pose.pose.orientation
        yaw = math.atan2(
            2.0 * (q.w * q.z + q.x * q.y),
            1.0 - 2.0 * (q.y * q.y + q.z * q.z),
        )
        self.latest_odom = Pose2D(
            x=float(msg.pose.pose.position.x),
            y=float(msg.pose.pose.position.y),
            yaw=float(yaw),
        )
        
        # Đồng bộ sang RobotState để FastAPI truy cập
        from src.core import shared_robot_state
        shared_robot_state.pose = {
            "x": float(msg.pose.pose.position.x),
            "y": float(msg.pose.pose.position.y),
            "yaw": float(yaw)
        }
        # Lấy tốc độ tuyến tính thực tế của Robot từ odom
        shared_robot_state.speed = float(msg.twist.twist.linear.x)

    def _on_point_cloud(self, msg):
        try:
            import numpy as np
            import struct
            
            offset_x = offset_y = offset_z = None
            for f in msg.fields:
                if f.name == 'x':
                    offset_x = f.offset
                elif f.name == 'y':
                    offset_y = f.offset
                elif f.name == 'z':
                    offset_z = f.offset
                    
            if offset_x is not None and offset_y is not None and offset_z is not None:
                data = msg.data
                point_step = msg.point_step
                
                if offset_x == 0 and offset_y == 4 and offset_z == 8:
                    arr = np.frombuffer(data, dtype=np.uint8).reshape(-1, point_step)
                    xyz = arr[:, :12].copy().view(dtype=np.float32).reshape(-1, 3)
                    valid = np.isfinite(xyz).all(axis=1)
                    self.latest_point_cloud = xyz[valid]
                else:
                    num_points = len(data) // point_step
                    points = []
                    for i in range(num_points):
                        offset = i * point_step
                        x = struct.unpack_from('<f', data, offset + offset_x)[0]
                        y = struct.unpack_from('<f', data, offset + offset_y)[0]
                        z = struct.unpack_from('<f', data, offset + offset_z)[0]
                        if np.isfinite(x) and np.isfinite(y) and np.isfinite(z):
                            points.append([x, y, z])
                    self.latest_point_cloud = np.array(points, dtype=np.float32)
            else:
                self.latest_point_cloud = msg
            
            # Đồng bộ sang RobotState để các API hoặc Agent truy cập trực tiếp
            from src.core import shared_robot_state
            shared_robot_state.latest_point_cloud = self.latest_point_cloud
        except Exception as e:
            # Silent fallback if numpy/struct fails or input format differs
            self.latest_point_cloud = msg
            from src.core import shared_robot_state
            shared_robot_state.latest_point_cloud = msg
