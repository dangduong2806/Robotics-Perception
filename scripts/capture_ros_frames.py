#!/usr/bin/env python3
"""Capture ROS2 image topic frames into the evaluation frame layout.

Run this inside the ROS2 simulator container after Gazebo is publishing camera
frames. It records one episode directory at a time:

    data/eval_frames/ep_001/frame_000000.png
    data/eval_frames/ep_001/frame_000001.png

The script reads duration/sample period from configs/eval_episodes.yaml unless
overridden from CLI.
"""

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Dict, Mapping

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_episode_config(path: Path, episode_id: str) -> Dict[str, Any]:
    config = load_yaml(path)
    defaults = config.get("defaults") or {}
    for episode in config.get("episodes") or []:
        if episode.get("episode_id") == episode_id:
            merged = dict(defaults)
            merged.update(dict(episode))
            return merged
    raise ValueError(f"Episode {episode_id!r} not found in {path}")


def image_msg_to_rgb_array(msg):
    """Convert sensor_msgs/Image to RGB uint8 array without requiring cv_bridge."""
    import numpy as np

    encoding = str(msg.encoding).lower()
    height = int(msg.height)
    width = int(msg.width)
    step = int(msg.step)
    data = np.frombuffer(msg.data, dtype=np.uint8)

    if encoding in {"rgb8", "bgr8"}:
        row_width = width * 3
        image = data.reshape((height, step))[:, :row_width].reshape((height, width, 3))
        if encoding == "bgr8":
            image = image[:, :, ::-1]
        return image.copy()

    if encoding in {"rgba8", "bgra8"}:
        row_width = width * 4
        image = data.reshape((height, step))[:, :row_width].reshape((height, width, 4))
        if encoding == "bgra8":
            image = image[:, :, [2, 1, 0, 3]]
        return image[:, :, :3].copy()

    raise ValueError(f"Unsupported image encoding: {msg.encoding}")


class FrameCaptureNode:
    def __init__(self, args: argparse.Namespace, episode: Mapping[str, Any]):
        import rclpy
        from rclpy.node import Node
        from sensor_msgs.msg import Image

        class _Node(Node):
            pass

        self.rclpy = rclpy
        self.Image = Image
        self.node = _Node("c2_eval_frame_capture")
        self.args = args
        self.episode = episode
        self.output_dir = Path(args.output_root) / args.episode_id
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.frame_index = 0
        self.last_saved_s = -1e9
        self.started_s = time.monotonic()
        self.duration_s = float(args.duration_s or episode.get("duration_s", 20.0))
        self.sample_period_s = float(args.sample_period_s or episode.get("sample_period_s", 0.5))
        self.subscription = self.node.create_subscription(
            Image,
            args.topic,
            self.on_image,
            int(args.queue_size),
        )

    def on_image(self, msg) -> None:
        now_s = time.monotonic()
        elapsed_s = now_s - self.started_s
        if elapsed_s > self.duration_s:
            self.rclpy.shutdown()
            return

        if elapsed_s - self.last_saved_s < self.sample_period_s:
            return

        image = image_msg_to_rgb_array(msg)
        output_path = self.output_dir / f"frame_{self.frame_index:06d}.png"
        try:
            from PIL import Image

            Image.fromarray(image).save(output_path)
        except ImportError:
            import cv2

            cv2.imwrite(str(output_path), image[:, :, ::-1])
        self.frame_index += 1
        self.last_saved_s = elapsed_s
        print(f"[{self.args.episode_id}] saved {output_path} at t={elapsed_s:.2f}s")

    def spin(self) -> int:
        self.rclpy.spin(self.node)
        self.node.destroy_node()
        return self.frame_index


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture ROS2 camera frames for one eval episode.")
    parser.add_argument("--episode-id", required=True)
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--topic", default="/smb_arl/cam/rgb")
    parser.add_argument("--output-root", default="data/eval_frames")
    parser.add_argument("--duration-s", type=float, default=None)
    parser.add_argument("--sample-period-s", type=float, default=None)
    parser.add_argument("--queue-size", type=int, default=10)
    args = parser.parse_args()

    try:
        import rclpy
    except ImportError as exc:
        raise SystemExit(
            "ROS2 Python packages are not available here. Run this inside the "
            "ros2_launch_ugv_sim container after sourcing ROS setup files."
        ) from exc

    episode = load_episode_config(PROJECT_ROOT / args.episodes, args.episode_id)
    rclpy.init()
    capture = FrameCaptureNode(args, episode)
    saved = capture.spin()
    print(f"Captured {saved} frames for {args.episode_id} into {capture.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
