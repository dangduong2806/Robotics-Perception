#!/usr/bin/env python3
"""Capture Gazebo native camera frames into the eval frame layout.

This bypasses ROS image_bridge and reads `gz topic -e` directly, which is useful
when the Gazebo sensor publishes but the ROS bridge does not forward images.
Run inside the simulator container.
"""

import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path


def topic_once(topic: str, timeout_s: float) -> dict:
    result = subprocess.run(
        [
            "timeout",
            str(timeout_s),
            "gz",
            "topic",
            "-e",
            "--json-output",
            "-t",
            topic,
            "-n",
            "1",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def save_image(msg: dict, path: Path) -> None:
    import numpy as np
    from PIL import Image

    width = int(msg["width"])
    height = int(msg["height"])
    step = int(msg.get("step") or width * 3)
    pixel_format = msg.get("pixel_format_type")
    raw = base64.b64decode(msg["data"])

    if pixel_format not in {3, "3", "RGB_INT8", "RGB_UINT8", None}:
        raise ValueError(f"Unsupported Gazebo pixel format: {pixel_format}")

    row_width = width * 3
    image = np.frombuffer(raw, dtype=np.uint8).reshape((height, step))[:, :row_width]
    image = image.reshape((height, width, 3))
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(image, mode="RGB").save(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture native Gazebo camera frames.")
    parser.add_argument(
        "--topic",
        default="/world/map/model/smb_arl_1/link/base_link/sensor/rgb_cam/image",
    )
    parser.add_argument("--episode-id", default="ep_001")
    parser.add_argument("--output-root", default="data/eval_frames")
    parser.add_argument("--frames", type=int, default=10)
    parser.add_argument("--interval-s", type=float, default=0.5)
    parser.add_argument("--timeout-s", type=float, default=15.0)
    args = parser.parse_args()

    out_dir = Path(args.output_root) / args.episode_id
    out_dir.mkdir(parents=True, exist_ok=True)
    for index in range(args.frames):
        msg = topic_once(args.topic, args.timeout_s)
        out_path = out_dir / f"frame_{index:06d}.png"
        save_image(msg, out_path)
        print(f"saved {out_path} ({msg['width']}x{msg['height']})")
        time.sleep(args.interval_s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
