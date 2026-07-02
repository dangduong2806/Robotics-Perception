from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - runtime container installs opencv-python.
    cv2 = None


def _field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


class RoadFreeSpaceAnalyzer:
    """
    CV + PointCloud free-space analyzer for the front camera.

    It estimates the visible floor/free road mask from RGB, removes detected
    object boxes, projects close LiDAR/point-cloud obstacles into the image,
    and extracts a safe drivable centerline from the remaining mask.
    """

    def __init__(
        self,
        horizon_ratio=0.45,
        scanline_ratios=(0.92, 0.82, 0.72, 0.62, 0.52),
        min_segment_ratio=0.12,
        object_box_expansion=0.08,
        hfov_rad=1.047,
        vfov_rad=0.785,
    ):
        self.horizon_ratio = float(horizon_ratio)
        self.scanline_ratios = tuple(float(v) for v in scanline_ratios)
        self.min_segment_ratio = float(min_segment_ratio)
        self.object_box_expansion = float(object_box_expansion)
        self.hfov_rad = float(hfov_rad)
        self.vfov_rad = float(vfov_rad)

    def analyze(self, observation, detections, safety_map=None) -> Dict:
        rgb = getattr(observation, "rgb", None)
        if rgb is None or cv2 is None:
            return {
                "available": False,
                "source": "unavailable",
                "status": "unavailable",
                "blocked_ahead": False,
            }

        image_height, image_width = rgb.shape[:2]
        floor_mask, floor_stats = self._floor_mask_from_rgb(rgb)
        object_mask = self._object_mask(detections, image_width, image_height)
        pc_mask, pc_stats = self._pointcloud_obstacle_mask(
            getattr(observation, "point_cloud", None),
            image_width,
            image_height,
        )

        free_mask = floor_mask.copy()
        free_mask[object_mask > 0] = 0
        free_mask[pc_mask > 0] = 0
        free_mask = self._clean_mask(free_mask, image_width, image_height)

        corridor = self._extract_corridor(free_mask, image_width, image_height)
        object_blocked = bool((safety_map or {}).get("blocked_ahead", False))
        has_alternate = corridor.get("available", False) and not corridor.get("blocked_ahead", False)
        pointcloud_blocked = bool(pc_stats.get("blocked_ahead", False))

        if not corridor.get("available", False):
            status = "blocked_ahead" if object_blocked or pointcloud_blocked else "low_confidence"
        elif corridor.get("blocked_ahead", False):
            status = "blocked_ahead"
        elif object_blocked or pointcloud_blocked:
            status = self._reroute_status(corridor.get("steering_error", 0.0))
        elif abs(float(corridor.get("steering_error", 0.0))) > 0.10:
            status = self._reroute_status(corridor.get("steering_error", 0.0))
        else:
            status = "clear"

        blocked_ahead = not has_alternate and (object_blocked or pointcloud_blocked or corridor.get("blocked_ahead", False))
        free_ratio = self._free_ratio(free_mask, image_height)
        confidence = self._confidence(free_ratio, corridor, floor_stats)

        road_map = {
            "available": bool(corridor.get("available", False)),
            "source": "rgb_floor_seed_plus_pointcloud",
            "status": status,
            "blocked_ahead": bool(blocked_ahead),
            "free_space_confidence": round(float(confidence), 3),
            "free_space_ratio": round(float(free_ratio), 3),
            "safe_line_x": corridor.get("safe_line_x"),
            "steering_error": round(float(corridor.get("steering_error", 0.0)), 3),
            "bottom_width_px": round(float(corridor.get("bottom_width_px", 0.0)), 2),
            "object_blocked_ahead": object_blocked,
            "pointcloud_blocked_ahead": pointcloud_blocked,
            "pointcloud_obstacle_points": int(pc_stats.get("obstacle_points", 0)),
            "pointcloud_central_close_points": int(pc_stats.get("central_close_points", 0)),
            "floor_seed_quality": round(float(floor_stats.get("seed_quality", 0.0)), 3),
            "scanline_centers": corridor.get("scanline_centers", []),
            "safe_zone": corridor.get("safe_zone") or self._fallback_safe_zone(image_width, image_height),
        }
        print(
            "🛣️ [RoadFreeSpace] "
            f"available={road_map['available']} status={road_map['status']} "
            f"safe_line_x={road_map['safe_line_x']} steering_error={road_map['steering_error']} "
            f"free_ratio={road_map['free_space_ratio']} pc_blocked={pointcloud_blocked}",
            flush=True,
        )
        return road_map

    def _floor_mask_from_rgb(self, rgb):
        image_height, image_width = rgb.shape[:2]
        horizon_y = int(image_height * self.horizon_ratio)
        seed_y1 = int(image_height * 0.78)
        seed_y2 = int(image_height * 0.96)
        seed_x1 = int(image_width * 0.42)
        seed_x2 = int(image_width * 0.58)

        lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        seed_lab = lab[seed_y1:seed_y2, seed_x1:seed_x2]
        seed_hsv = hsv[seed_y1:seed_y2, seed_x1:seed_x2]

        if seed_lab.size == 0:
            return np.zeros((image_height, image_width), dtype=np.uint8), {"seed_quality": 0.0}

        median_lab = np.median(seed_lab.reshape(-1, 3), axis=0)
        median_hsv = np.median(seed_hsv.reshape(-1, 3), axis=0)
        lab_dist = np.linalg.norm(lab - median_lab, axis=2)
        hue_delta = np.abs(hsv[:, :, 0] - median_hsv[0])
        hue_delta = np.minimum(hue_delta, 180.0 - hue_delta)
        sat_delta = np.abs(hsv[:, :, 1] - median_hsv[1])
        val_delta = np.abs(hsv[:, :, 2] - median_hsv[2])

        roi = np.zeros((image_height, image_width), dtype=bool)
        roi[horizon_y:, :] = True
        color_like_floor = (lab_dist < 42.0) | ((hue_delta < 14.0) & (sat_delta < 70.0) & (val_delta < 90.0))

        edges = cv2.Canny(gray, 50, 130)
        edge_kernel = np.ones((3, 3), dtype=np.uint8)
        edge_block = cv2.dilate(edges, edge_kernel, iterations=1) > 0

        mask = (color_like_floor & roi & ~edge_block).astype(np.uint8) * 255
        mask = self._clean_mask(mask, image_width, image_height)
        connected = self._bottom_connected_component(mask, image_width, image_height)
        seed_quality = float(np.mean(color_like_floor[seed_y1:seed_y2, seed_x1:seed_x2]))
        return connected, {"seed_quality": seed_quality}

    def _bottom_connected_component(self, mask, image_width: int, image_height: int):
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if num_labels <= 1:
            return mask

        bottom_y = image_height - 2
        sample_x1 = int(image_width * 0.35)
        sample_x2 = int(image_width * 0.65)
        bottom_labels = labels[bottom_y, sample_x1:sample_x2]
        bottom_labels = bottom_labels[bottom_labels > 0]
        selected = None
        if bottom_labels.size:
            values, counts = np.unique(bottom_labels, return_counts=True)
            selected = int(values[np.argmax(counts)])
        else:
            best_score = -1.0
            for label_id in range(1, num_labels):
                x, y, w, h, area = stats[label_id]
                touches_bottom = max(0, (y + h) - int(image_height * 0.92))
                score = float(area) + 5000.0 * float(touches_bottom > 0)
                if score > best_score:
                    best_score = score
                    selected = label_id

        if selected is None:
            return mask
        return (labels == selected).astype(np.uint8) * 255

    def _object_mask(self, detections, image_width: int, image_height: int):
        mask = np.zeros((image_height, image_width), dtype=np.uint8)
        for det in detections or []:
            box = _field(det, "box")
            if box is None or len(box) != 4:
                continue
            x1, y1, x2, y2 = [float(v) for v in box]
            width = x2 - x1
            height = y2 - y1
            pad_x = width * self.object_box_expansion
            pad_y = height * self.object_box_expansion
            x1 = max(0, int(x1 - pad_x))
            y1 = max(0, int(y1 - pad_y))
            x2 = min(image_width, int(x2 + pad_x))
            y2 = min(image_height, int(y2 + pad_y))
            if y2 < image_height * self.horizon_ratio:
                continue
            cv2.rectangle(mask, (x1, y1), (x2, y2), 255, -1)
        if np.any(mask):
            kernel = np.ones((9, 9), dtype=np.uint8)
            mask = cv2.dilate(mask, kernel, iterations=1)
        return mask

    def _pointcloud_obstacle_mask(self, point_cloud, image_width: int, image_height: int):
        mask = np.zeros((image_height, image_width), dtype=np.uint8)
        stats = {"obstacle_points": 0, "central_close_points": 0, "blocked_ahead": False}
        if point_cloud is None or not isinstance(point_cloud, np.ndarray) or point_cloud.size == 0:
            return mask, stats

        pts = point_cloud.reshape(-1, point_cloud.shape[-1])
        if pts.shape[1] < 3:
            return mask, stats
        pts = pts[:, :3]
        finite = np.isfinite(pts).all(axis=1)
        pts = pts[finite]
        if len(pts) == 0:
            return mask, stats

        x = pts[:, 0]
        y = pts[:, 1]
        z = pts[:, 2]
        forward = (x > 0.15) & (x < 4.5)
        lateral = np.abs(y) < 3.0
        above_floor = z > -0.35
        close_obstacle = forward & lateral & above_floor
        pts_o = pts[close_obstacle]
        stats["obstacle_points"] = int(len(pts_o))

        central_close = close_obstacle & (x < 1.4) & (np.abs(y) < 0.55)
        stats["central_close_points"] = int(np.count_nonzero(central_close))
        stats["blocked_ahead"] = stats["central_close_points"] > 18
        if len(pts_o) == 0:
            return mask, stats

        theta = np.arctan2(pts_o[:, 1], pts_o[:, 0])
        phi = np.arctan2(pts_o[:, 2], pts_o[:, 0])
        u = (0.5 - theta / self.hfov_rad) * image_width
        v = (0.5 - phi / self.vfov_rad) * image_height
        in_image = (
            (u >= 0)
            & (u < image_width)
            & (v >= image_height * self.horizon_ratio)
            & (v < image_height)
        )
        u = u[in_image].astype(np.int32)
        v = v[in_image].astype(np.int32)
        for px, py in zip(u, v):
            cv2.circle(mask, (int(px), int(py)), 5, 255, -1)
        if np.any(mask):
            kernel = np.ones((17, 17), dtype=np.uint8)
            mask = cv2.dilate(mask, kernel, iterations=1)
        return mask, stats

    def _clean_mask(self, mask, image_width: int, image_height: int):
        if cv2 is None:
            return mask
        kernel_size = max(5, int(image_width * 0.012))
        if kernel_size % 2 == 0:
            kernel_size += 1
        kernel = np.ones((kernel_size, kernel_size), dtype=np.uint8)
        cleaned = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
        cleaned = cv2.morphologyEx(cleaned, cv2.MORPH_OPEN, np.ones((5, 5), dtype=np.uint8), iterations=1)
        return cleaned

    def _extract_corridor(self, free_mask, image_width: int, image_height: int):
        min_width = image_width * self.min_segment_ratio
        prev_center = image_width / 2.0
        selected_rows: List[Dict] = []

        for ratio in self.scanline_ratios:
            y = int(image_height * ratio)
            band_y1 = max(0, y - 4)
            band_y2 = min(image_height, y + 5)
            band = free_mask[band_y1:band_y2, :]
            if band.size == 0:
                continue
            row_free = np.mean(band > 0, axis=0) > 0.45
            segments = self._segments(row_free, min_width)
            if not segments:
                continue
            best = min(segments, key=lambda seg: abs(((seg[0] + seg[1]) / 2.0) - prev_center))
            left, right = best
            center = (left + right) / 2.0
            width = right - left
            selected_rows.append(
                {
                    "y": float(y),
                    "left": float(left),
                    "right": float(right),
                    "center": float(center),
                    "width": float(width),
                }
            )
            prev_center = center

        if len(selected_rows) < 2:
            return {
                "available": False,
                "blocked_ahead": True,
                "safe_line_x": None,
                "steering_error": 0.0,
                "bottom_width_px": 0.0,
                "scanline_centers": [],
                "safe_zone": self._fallback_safe_zone(image_width, image_height),
            }

        bottom = selected_rows[0]
        top = selected_rows[-1]
        centerline = [[row["center"], row["y"]] for row in selected_rows]
        lookahead_rows = selected_rows[1:] if len(selected_rows) > 1 else selected_rows
        safe_line_x = float(np.mean([row["center"] for row in lookahead_rows]))
        steering_error = (safe_line_x - (image_width / 2.0)) / max(1.0, image_width / 2.0)
        bottom_width = float(bottom["width"])
        blocked = bottom_width < image_width * 0.16
        polygon = [
            [bottom["left"], float(image_height)],
            [bottom["right"], float(image_height)],
            [top["right"], top["y"]],
            [top["left"], top["y"]],
        ]
        return {
            "available": True,
            "blocked_ahead": bool(blocked),
            "safe_line_x": round(safe_line_x, 2),
            "steering_error": float(steering_error),
            "bottom_width_px": bottom_width,
            "scanline_centers": [[round(p[0], 2), round(p[1], 2)] for p in centerline],
            "safe_zone": {
                "polygon": polygon,
                "centerline": centerline,
            },
        }

    def _segments(self, row_free, min_width: float):
        segments = []
        start = None
        for idx, free in enumerate(row_free):
            if free and start is None:
                start = idx
            if (not free or idx == len(row_free) - 1) and start is not None:
                end = idx if not free else idx + 1
                if (end - start) >= min_width:
                    segments.append((float(start), float(end)))
                start = None
        return segments

    def _free_ratio(self, free_mask, image_height: int) -> float:
        y0 = int(image_height * self.horizon_ratio)
        roi = free_mask[y0:, :]
        if roi.size == 0:
            return 0.0
        return float(np.mean(roi > 0))

    def _confidence(self, free_ratio: float, corridor: Dict, floor_stats: Dict) -> float:
        if not corridor.get("available", False):
            return 0.0
        width_score = min(1.0, float(corridor.get("bottom_width_px", 0.0)) / 360.0)
        ratio_score = min(1.0, free_ratio * 3.0)
        seed_score = min(1.0, float(floor_stats.get("seed_quality", 0.0)))
        return max(0.0, min(1.0, 0.45 * width_score + 0.35 * ratio_score + 0.20 * seed_score))

    def _reroute_status(self, steering_error) -> str:
        return "reroute_right" if float(steering_error) > 0 else "reroute_left"

    def _fallback_safe_zone(self, image_width: int, image_height: int):
        center_x = image_width / 2.0
        half_width = image_width * 0.20
        top_y = image_height * 0.52
        top_half_width = half_width * 0.35
        return {
            "polygon": [
                [center_x - half_width, float(image_height)],
                [center_x + half_width, float(image_height)],
                [center_x + top_half_width, top_y],
                [center_x - top_half_width, top_y],
            ],
            "centerline": [[center_x, float(image_height)], [center_x, top_y]],
        }
