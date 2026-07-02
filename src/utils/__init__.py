# Utilities package
from .config_loader import get_hf_token
from .hf_client import load_env, numpy_to_base64, send_request

__all__ = [
    "get_hf_token",
    "load_env",
    "numpy_to_base64",
    "send_request",
    "draw_detections",
    "combine_rgb_depth",
    "save_frame",
]


def __getattr__(name):
    if name in {"draw_detections", "combine_rgb_depth", "save_frame"}:
        from .visualizer import draw_detections, combine_rgb_depth, save_frame

        return {
            "draw_detections": draw_detections,
            "combine_rgb_depth": combine_rgb_depth,
            "save_frame": save_frame,
        }[name]
    raise AttributeError(f"module 'src.utils' has no attribute {name!r}")
