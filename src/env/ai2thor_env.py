import yaml
from src.core import ControlCommand, EnvironmentStatus, Observation, Pose2D, StepResult
from .base_env import BaseSimEnvironment


class AI2ThorEnv(BaseSimEnvironment):
    """
    Wrapper for AI2-THOR simulator (The Environment).
    Provides a clean interface for agent interactions.
    """
    def __init__(self, config_dict):
        """
        Hàm khởi tạo. Gọi Controller của thư viện ai2thor để mở cửa sổ giả lập.
        Nhận vào một dictionary cấu hình (hoặc chuỗi đường dẫn đến file yaml).
        """
        if isinstance(config_dict, str):
            with open(config_dict, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config_dict
            
        self.scene = self.config.get("scene", "FloorPlan10")
        print(f"🚀 Khởi động AI2-THOR với cấu hình: {self.config}")

        try:
            from ai2thor.controller import Controller
        except ImportError as exc:
            raise ImportError(
                "AI2-THOR backend requires the 'ai2thor' package. "
                "Install requirements.txt or switch env config backend to rosnav_hospital."
            ) from exc
        
        self.controller = Controller(
            agentMode=self.config.get("agentMode", "default"),
            visibilityDistance=self.config.get("visibilityDistance", 1.5),
            scene=self.scene,
            gridSize=self.config.get("gridSize", 0.25),
            renderDepthImage=self.config.get("renderDepthImage", True),
            width=self.config.get("width", 300),
            height=self.config.get("height", 300)
        )
        self.last_event = None

    def reset(self):
        """
        Hàm làm mới. Đặt robot vào vị trí bắt đầu/ngẫu nhiên trong phòng để bắt đầu lượt chạy mới.
        Trả về trạng thái ban đầu (ảnh RGB).
        """
        self.controller.reset(scene=self.scene)
        self.last_event = self.controller.step(action="Pass")
        return self.observe()

    def observe(self):
        return Observation(
            rgb=self.get_image(),
            depth=self.get_depth(),
            point_cloud=None,
            odom=self._get_pose(),
            tf={},
            raw=self.last_event,
            topics={
                "rgb": "ai2thor/frame",
                "depth": "ai2thor/depth_frame",
                "odom": "ai2thor/agent_state",
            },
        )

    def get_state(self):
        """
        Hàm lấy dữ liệu. Trích xuất mảng pixel RGB từ controller.last_event.frame
        và chuyển đổi sang định dạng mảng NumPy chuẩn.
        """
        if self.controller.last_event is not None:
            self.last_event = self.controller.last_event
            return self.last_event.frame
        return None

    def step(self, action_string):
        """
        Hàm thực thi. Nhận lệnh (ví dụ: "MoveAhead") và đẩy lệnh đó vào controller.step(action).
        Trả về trạng thái mới (bức ảnh mới) sau khi di chuyển.
        """
        self.last_event = self.controller.step(action=action_string)
        # return self.get_state()
        return self.last_event

    def execute(self, command: ControlCommand):
        action = command.discrete_action or self._twist_to_action(command)
        event = self.step(action)
        success = bool(event.metadata.get("lastActionSuccess", True))
        return StepResult(
            observation=self.observe(),
            success=success,
            done=action == "Pass",
            info={"action": action, "metadata": event.metadata},
        )

    def get_image(self):
        """
        Hàm phụ trợ lấy ảnh RGB.
        """
        return self.get_state()

    def get_depth(self):
        """
        Hàm phụ trợ lấy ảnh Depth.
        """
        if self.controller.last_event is not None and hasattr(self.controller.last_event, "depth_frame"):
            return self.controller.last_event.depth_frame
        return None

    def status(self):
        return EnvironmentStatus(
            name=self.scene,
            backend="ai2thor",
            robot_namespace="ai2thor_agent",
            supports_live_execution=True,
            topics={
                "rgb": "ai2thor/frame",
                "depth": "ai2thor/depth_frame",
                "odom": "ai2thor/agent_state",
                "cmd_vel": "ai2thor/discrete_action",
            },
        )

    def _get_pose(self):
        event = self.controller.last_event
        if event is None:
            return Pose2D()
        agent = event.metadata.get("agent", {})
        position = agent.get("position", {})
        rotation = agent.get("rotation", {})
        return Pose2D(
            x=float(position.get("x", 0.0)),
            y=float(position.get("z", 0.0)),
            yaw=float(rotation.get("y", 0.0)),
        )

    def _twist_to_action(self, command):
        if abs(command.angular_z) > abs(command.linear_x):
            return "RotateLeft" if command.angular_z > 0 else "RotateRight"
        if command.linear_x > 0:
            return "MoveAhead"
        return "Pass"

    def close(self):
        """
        Dừng controller để giải phóng tài nguyên.
        """
        self.controller.stop()
