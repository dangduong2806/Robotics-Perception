import threading
from typing import Optional, Dict
import numpy as np

class RobotState:
    """
    Decoupled data container storing the robot's real-time state.
    Used to decouple the API (FastAPI) from the Simulation/ROS bridge.
    """
    def __init__(self):
        self._lock = threading.Lock()
        self._latest_rgb: Optional[np.ndarray] = None
        self._latest_annotated_rgb: Optional[np.ndarray] = None
        self._latest_depth: Optional[np.ndarray] = None
        self._latest_point_cloud: Optional[np.ndarray] = None
        self._latest_top: Optional[np.ndarray] = None
        self._latest_perception: Dict = {}
        self._latest_plan: Dict = {}
        self._latest_command: Dict = {}
        self._pose: Dict[str, float] = {"x": 0.0, "y": 0.0, "yaw": 0.0}
        self._goal: Optional[str] = None
        self._status: str = "EXPLORE" # e.g. "EXPLORE", "NAVIGATE", "STOP"
        self._battery: int = 89
        self._speed: float = 0.0
        self._max_linear_speed: float = 0.65
        self._max_angular_speed: float = 0.75
        self._spawned: bool = False

    @property
    def spawned(self) -> bool:
        with self._lock:
            return self._spawned

    @spawned.setter
    def spawned(self, value: bool):
        with self._lock:
            self._spawned = value

    @property
    def latest_rgb(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_rgb

    @latest_rgb.setter
    def latest_rgb(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_rgb = value

    @property
    def latest_annotated_rgb(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_annotated_rgb

    @latest_annotated_rgb.setter
    def latest_annotated_rgb(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_annotated_rgb = value

    @property
    def latest_depth(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_depth

    @latest_depth.setter
    def latest_depth(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_depth = value

    @property
    def latest_point_cloud(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_point_cloud

    @latest_point_cloud.setter
    def latest_point_cloud(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_point_cloud = value

    @property
    def latest_top(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_top

    @latest_top.setter
    def latest_top(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_top = value

    @property
    def latest_perception(self) -> Dict:
        with self._lock:
            return dict(self._latest_perception)

    @latest_perception.setter
    def latest_perception(self, value: Dict):
        with self._lock:
            self._latest_perception = value or {}

    @property
    def latest_plan(self) -> Dict:
        with self._lock:
            return dict(self._latest_plan)

    @latest_plan.setter
    def latest_plan(self, value: Dict):
        with self._lock:
            self._latest_plan = value or {}

    @property
    def latest_command(self) -> Dict:
        with self._lock:
            return dict(self._latest_command)

    @latest_command.setter
    def latest_command(self, value: Dict):
        with self._lock:
            self._latest_command = value or {}

    @property
    def pose(self) -> Dict[str, float]:
        with self._lock:
            return dict(self._pose)

    @pose.setter
    def pose(self, value: Dict[str, float]):
        with self._lock:
            self._pose = value

    @property
    def goal(self) -> Optional[str]:
        with self._lock:
            return self._goal

    @goal.setter
    def goal(self, value: Optional[str]):
        with self._lock:
            self._goal = value

    @property
    def status(self) -> str:
        with self._lock:
            return self._status

    @status.setter
    def status(self, value: str):
        with self._lock:
            self._status = value

    @property
    def battery(self) -> int:
        with self._lock:
            return self._battery

    @battery.setter
    def battery(self, value: int):
        with self._lock:
            self._battery = value

    @property
    def speed(self) -> float:
        with self._lock:
            return self._speed

    @speed.setter
    def speed(self, value: float):
        with self._lock:
            self._speed = value

    @property
    def max_linear_speed(self) -> float:
        with self._lock:
            return self._max_linear_speed

    @max_linear_speed.setter
    def max_linear_speed(self, value: float):
        with self._lock:
            self._max_linear_speed = value

    @property
    def max_angular_speed(self) -> float:
        with self._lock:
            return self._max_angular_speed

    @max_angular_speed.setter
    def max_angular_speed(self, value: float):
        with self._lock:
            self._max_angular_speed = value

thread_context = threading.local()
_robot_states_registry = {}

def get_active_robot_state() -> RobotState:
    ns = getattr(thread_context, "robot_namespace", None)
    if ns is None:
        ns = "smb_arl_1"
    if ns not in _robot_states_registry:
        _robot_states_registry[ns] = RobotState()
    return _robot_states_registry[ns]

def set_thread_robot_namespace(ns: str):
    thread_context.robot_namespace = ns

class RobotStateProxy:
    @property
    def latest_rgb(self):
        return get_active_robot_state().latest_rgb
    @latest_rgb.setter
    def latest_rgb(self, value):
        get_active_robot_state().latest_rgb = value

    @property
    def latest_annotated_rgb(self):
        return get_active_robot_state().latest_annotated_rgb
    @latest_annotated_rgb.setter
    def latest_annotated_rgb(self, value):
        get_active_robot_state().latest_annotated_rgb = value

    @property
    def latest_depth(self):
        return get_active_robot_state().latest_depth
    @latest_depth.setter
    def latest_depth(self, value):
        get_active_robot_state().latest_depth = value

    @property
    def latest_point_cloud(self):
        return get_active_robot_state().latest_point_cloud
    @latest_point_cloud.setter
    def latest_point_cloud(self, value):
        get_active_robot_state().latest_point_cloud = value

    @property
    def latest_top(self):
        return get_active_robot_state().latest_top
    @latest_top.setter
    def latest_top(self, value):
        get_active_robot_state().latest_top = value

    @property
    def latest_perception(self):
        return get_active_robot_state().latest_perception
    @latest_perception.setter
    def latest_perception(self, value):
        get_active_robot_state().latest_perception = value

    @property
    def latest_plan(self):
        return get_active_robot_state().latest_plan
    @latest_plan.setter
    def latest_plan(self, value):
        get_active_robot_state().latest_plan = value

    @property
    def latest_command(self):
        return get_active_robot_state().latest_command
    @latest_command.setter
    def latest_command(self, value):
        get_active_robot_state().latest_command = value

    @property
    def pose(self):
        return get_active_robot_state().pose
    @pose.setter
    def pose(self, value):
        get_active_robot_state().pose = value

    @property
    def goal(self):
        return get_active_robot_state().goal
    @goal.setter
    def goal(self, value):
        get_active_robot_state().goal = value

    @property
    def status(self):
        return get_active_robot_state().status
    @status.setter
    def status(self, value):
        get_active_robot_state().status = value

    @property
    def battery(self):
        return get_active_robot_state().battery
    @battery.setter
    def battery(self, value):
        get_active_robot_state().battery = value

    @property
    def speed(self):
        return get_active_robot_state().speed
    @speed.setter
    def speed(self, value):
        get_active_robot_state().speed = value

    @property
    def max_linear_speed(self):
        return get_active_robot_state().max_linear_speed
    @max_linear_speed.setter
    def max_linear_speed(self, value):
        get_active_robot_state().max_linear_speed = value

    @property
    def max_angular_speed(self):
        return get_active_robot_state().max_angular_speed
    @max_angular_speed.setter
    def max_angular_speed(self, value):
        get_active_robot_state().max_angular_speed = value

    @property
    def spawned(self):
        return get_active_robot_state().spawned
    @spawned.setter
    def spawned(self, value):
        get_active_robot_state().spawned = value

# Shared singleton proxy instance
shared_robot_state = RobotStateProxy()
