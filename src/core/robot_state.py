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
        self._latest_top: Optional[np.ndarray] = None
        self._pose: Dict[str, float] = {"x": 0.0, "y": 0.0, "yaw": 0.0}
        self._goal: Optional[str] = None
        self._status: str = "EXPLORE" # e.g. "EXPLORE", "NAVIGATE", "STOP"
        self._battery: int = 89
        self._speed: float = 0.0
        self._max_linear_speed: float = 1.5
        self._max_angular_speed: float = 1.0

    @property
    def latest_rgb(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_rgb

    @latest_rgb.setter
    def latest_rgb(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_rgb = value

    @property
    def latest_top(self) -> Optional[np.ndarray]:
        with self._lock:
            return self._latest_top

    @latest_top.setter
    def latest_top(self, value: Optional[np.ndarray]):
        with self._lock:
            self._latest_top = value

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

# Shared singleton instance
shared_robot_state = RobotState()
