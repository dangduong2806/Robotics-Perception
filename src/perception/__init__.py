from .base_detector import BaseDetector
from .semantic_perception import GeometricSemanticPerception

__all__ = ["BaseDetector", "YoloDetector", "VlmDetector", "GeometricSemanticPerception"]


def __getattr__(name):
    if name == "YoloDetector":
        from .detector import YoloDetector

        return YoloDetector
    if name == "VlmDetector":
        from .vlm_detector import VlmDetector

        return VlmDetector
    raise AttributeError(f"module 'src.perception' has no attribute {name!r}")
