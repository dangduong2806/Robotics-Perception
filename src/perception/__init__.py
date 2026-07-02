from .base_detector import BaseDetector
from .road_free_space_analyzer import RoadFreeSpaceAnalyzer
from .safety_analyzer import WADSafetyAnalyzer
from .semantic_perception import GeometricSemanticPerception
from .wad_tracker import WADObjectTracker

__all__ = [
    "BaseDetector",
    "YoloDetector",
    "VlmDetector",
    "GeometricSemanticPerception",
    "RoadFreeSpaceAnalyzer",
    "WADObjectTracker",
    "WADSafetyAnalyzer",
]


def __getattr__(name):
    if name == "YoloDetector":
        from .detector import YoloDetector

        return YoloDetector
    if name == "VlmDetector":
        from .vlm_detector import VlmDetector

        return VlmDetector
    raise AttributeError(f"module 'src.perception' has no attribute {name!r}")
