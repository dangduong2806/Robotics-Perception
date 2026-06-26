from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np


@dataclass
class Pose2D:
    x: float = 0.0
    y: float = 0.0
    yaw: float = 0.0


@dataclass
class Observation:
    rgb: Optional[np.ndarray] = None
    depth: Optional[np.ndarray] = None
    point_cloud: Any = None
    odom: Optional[Pose2D] = None
    tf: Dict[str, Any] = field(default_factory=dict)
    raw: Any = None
    topics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Detection:
    class_name: str
    box: List[float]
    confidence: float
    distance_m: Optional[float] = None
    position_3d: Optional[Tuple[float, float, float]] = None


@dataclass
class SemanticObject:
    label: str
    confidence: float
    position_3d: Optional[Tuple[float, float, float]] = None
    bbox_2d: Optional[List[float]] = None
    cost: float = 1.0


@dataclass
class PerceptionOutput:
    detections: List[Detection] = field(default_factory=list)
    semantic_objects: List[SemanticObject] = field(default_factory=list)
    obstacle_map: Dict[str, Any] = field(default_factory=dict)
    downsampled_point_cloud: Any = None
    semantic_map: Dict[str, Any] = field(default_factory=dict)
    vqa_answer: Optional[str] = None


@dataclass
class Plan:
    waypoints: List[Pose2D] = field(default_factory=list)
    target_waypoint: Optional[Pose2D] = None
    semantic_costs: Dict[str, float] = field(default_factory=dict)
    mode: str = "explore"
    done: bool = False
    reason: str = ""


@dataclass
class ControlCommand:
    linear_x: float = 0.0
    angular_z: float = 0.0
    discrete_action: Optional[str] = None
    topic: str = "/smb_arl/cmd/vel"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class StepResult:
    observation: Optional[Observation] = None
    success: bool = True
    done: bool = False
    info: Dict[str, Any] = field(default_factory=dict)


@dataclass
class EnvironmentStatus:
    name: str
    backend: str
    robot_namespace: str
    topics: Dict[str, str]
    supports_live_execution: bool = True
