import math
from typing import Dict, List, Tuple

import numpy as np


class WADSafetyAnalyzer:
    """Collision and safe-road analysis inspired by KF_WAD_json.ipynb."""

    def __init__(
        self,
        fov_deg=126.0,
        corridor_ratio=0.40,
        danger_threshold=0.50,
    ):
        self.fov_deg = float(fov_deg)
        self.corridor_ratio = float(corridor_ratio)
        self.danger_threshold = float(danger_threshold)
        self.zone_map = {"Far": 0.4, "Quite close": 0.7, "Close": 1.0}

    def analyze(self, tracked_detections: List[Dict], image_shape: Tuple[int, int]) -> Tuple[List[Dict], Dict]:
        image_height, image_width = image_shape[:2]
        focal = self._compute_focal_length(image_width)
        safe_bounds = self._corridor_bounds(image_width, image_width / 2.0)
        enriched: List[Dict] = []

        for item in tracked_detections:
            obj = dict(item)
            box = obj.get("box")
            if not box or len(box) != 4:
                continue

            azimuth_deg = self._compute_azimuth(box, image_width, focal)
            clock_position = self._azimuth_to_clock(azimuth_deg)
            distance_zone, distance_px = self._distance_zone(box, image_width, image_height)
            speed_percent, vx_norm, vy_norm = self._speed_info(obj, image_width, image_height)
            is_approaching, will_collide, predicted_x = self._collision_flags(
                obj,
                box,
                image_width,
                image_height,
                safe_bounds,
            )
            danger_score = self._danger_score(
                azimuth_deg=azimuth_deg,
                distance_zone=distance_zone,
                distance_px=distance_px,
                image_height=image_height,
                is_approaching=is_approaching,
                will_collide=will_collide,
            )

            risk_level = "danger" if will_collide or danger_score >= self.danger_threshold else "safe"
            x_center = (box[0] + box[2]) / 2.0
            in_safe_corridor = safe_bounds[0] <= x_center <= safe_bounds[1]

            obj.update(
                {
                    "azimuth_deg": round(float(azimuth_deg), 2),
                    "clock_position": clock_position,
                    "distance_zone": distance_zone,
                    "distance_px": round(float(distance_px), 2),
                    "speed_percent": round(float(speed_percent), 2),
                    "vx_norm": round(float(vx_norm), 4),
                    "vy_norm": round(float(vy_norm), 4),
                    "is_approaching": bool(is_approaching),
                    "will_collide": bool(will_collide),
                    "predicted_x_future": None if predicted_x is None else round(float(predicted_x), 2),
                    "danger_score": round(float(danger_score), 3),
                    "risk_level": risk_level,
                    "in_safe_corridor": bool(in_safe_corridor),
                }
            )
            enriched.append(obj)

        safety_map = self._safe_zone(enriched, image_width, image_height)
        return enriched, safety_map

    def _compute_focal_length(self, image_width: int) -> float:
        return (image_width / 2.0) / math.tan(math.radians(self.fov_deg / 2.0))

    def _compute_azimuth(self, box, image_width: int, focal: float) -> float:
        cx = (box[0] + box[2]) / 2.0
        dx = cx - image_width / 2.0
        return math.degrees(math.atan2(dx, focal))

    def _azimuth_to_clock(self, azimuth_deg: float) -> str:
        if azimuth_deg <= -30:
            return "10 o'clock"
        if azimuth_deg <= -10:
            return "11 o'clock"
        if azimuth_deg <= 10:
            return "12 o'clock"
        if azimuth_deg <= 30:
            return "1 o'clock"
        return "2 o'clock"

    def _distance_zone(self, box, image_width: int, image_height: int):
        y_bottom = float(box[3])
        distance_px = max(0.0, float(image_height) - y_bottom)
        if y_bottom < image_height * 0.50:
            return "Far", distance_px
        if y_bottom < image_height * 0.75:
            return "Quite close", distance_px
        return "Close", distance_px

    def _speed_info(self, obj: Dict, image_width: int, image_height: int):
        vx = float(obj.get("vx", 0.0))
        vy = float(obj.get("vy", 0.0))
        diagonal = max(1.0, float(np.hypot(image_width, image_height)))
        speed = np.hypot(vx, vy)
        return (speed / diagonal) * 100.0, vx / diagonal, vy / diagonal

    def _collision_flags(self, obj, box, image_width, image_height, safe_bounds):
        vx = float(obj.get("vx", 0.0))
        vy = float(obj.get("vy", 0.0))
        area_delta = float(obj.get("area_delta", 0.0))
        is_approaching = vy > 1.0 or area_delta > 0.05
        if not is_approaching:
            return False, False, None

        y_bottom = float(box[3])
        if y_bottom >= image_height:
            return True, False, None
        if vy <= 0.2:
            x_future = (box[0] + box[2]) / 2.0
        else:
            t = (image_height - y_bottom) / vy
            x_future = ((box[0] + box[2]) / 2.0) + vx * t

        will_collide = safe_bounds[0] <= x_future <= safe_bounds[1]
        return True, bool(will_collide), x_future

    def _danger_score(self, azimuth_deg, distance_zone, distance_px, image_height, is_approaching, will_collide):
        score_collision = 0.0
        if is_approaching:
            score_collision += 0.6
        if will_collide:
            score_collision += 0.4

        azi = abs(float(azimuth_deg))
        score_direction = max(0.0, math.cos(math.radians(azi)))
        score_zone = self.zone_map.get(distance_zone, 0.1)
        score_dist_px = max(0.0, 1.0 - (float(distance_px) / max(1.0, float(image_height))))
        score_proximity = (score_zone + score_dist_px) / 2.0
        return (score_collision * 0.25) + (score_direction * 0.40) + (score_proximity * 0.35)

    def _corridor_bounds(self, image_width: int, center_x: float):
        corridor_width = image_width * self.corridor_ratio
        x_min = max(0.0, center_x - corridor_width / 2.0)
        x_max = min(float(image_width), center_x + corridor_width / 2.0)
        return x_min, x_max

    def _safe_zone(self, detections: List[Dict], image_width: int, image_height: int) -> Dict:
        center_x = image_width / 2.0
        default_bounds = self._corridor_bounds(image_width, center_x)
        blockers = [
            det
            for det in detections
            if det.get("risk_level") == "danger"
            and det.get("in_safe_corridor")
            and det.get("distance_zone") in {"Close", "Quite close"}
        ]

        status = "clear"
        preferred_center = center_x
        if blockers:
            status = "blocked_ahead"
            strongest = max(blockers, key=lambda d: d.get("danger_score", 0.0))
            obj_center = (strongest["box"][0] + strongest["box"][2]) / 2.0
            preferred_center = image_width * (0.72 if obj_center < center_x else 0.28)

        x_min, x_max = self._corridor_bounds(image_width, preferred_center)
        top_y = image_height * 0.48
        top_half_width = (x_max - x_min) * 0.22
        bottom_left = [float(x_min), float(image_height)]
        bottom_right = [float(x_max), float(image_height)]
        top_right = [float(preferred_center + top_half_width), float(top_y)]
        top_left = [float(preferred_center - top_half_width), float(top_y)]
        centerline = [[float(preferred_center), float(image_height)], [float(preferred_center), float(top_y)]]

        return {
            "available": True,
            "status": status,
            "blocked_ahead": bool(blockers),
            "danger_count": sum(1 for det in detections if det.get("risk_level") == "danger"),
            "corridor_ratio": self.corridor_ratio,
            "default_bounds": [round(default_bounds[0], 2), round(default_bounds[1], 2)],
            "safe_zone": {
                "polygon": [bottom_left, bottom_right, top_right, top_left],
                "centerline": centerline,
            },
        }
