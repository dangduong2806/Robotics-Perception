import numpy as np

from src.core import Detection, PerceptionOutput, SemanticObject
from src.perception.road_free_space_analyzer import RoadFreeSpaceAnalyzer
from src.perception.safety_analyzer import WADSafetyAnalyzer
from src.perception.wad_tracker import WADObjectTracker


class GeometricSemanticPerception:
    """
    Combines geometric observations with detector output.

    In AI2-THOR mode this estimates obstacle/target distances from depth. In
    hospital ROS mode the same output shape can be filled by LiDAR, MiMoSa, and
    detection_vlm topics without changing downstream planning.
    """

    def __init__(
        self,
        detector=None,
        downsample_stride=4,
        semantic_costs=None,
        safety_detector=None,
        enable_safety=True,
    ):
        self.detector = detector
        self.safety_detector = safety_detector
        if self.safety_detector is None and hasattr(detector, "detect_all"):
            self.safety_detector = detector
        self.enable_safety = bool(enable_safety)
        self.tracker = WADObjectTracker()
        self.safety_analyzer = WADSafetyAnalyzer()
        self.road_analyzer = RoadFreeSpaceAnalyzer()
        self.downsample_stride = max(1, int(downsample_stride))
        self.semantic_costs = {
            "person": 5.0,
            "bed": 2.5,
            "door": 0.8,
            "cart": 3.5,
            "chair": 2.0,
            "corridor": 0.5,
            "obstacle": 4.0,
        }
        if semantic_costs:
            self.semantic_costs.update(
                {str(label).lower(): float(cost) for label, cost in semantic_costs.items()}
            )

    def process(self, observation, target_name=None, question=None):
        detections = []
        raw_detections = []
        safety_map = {}
        rgb_shape = getattr(observation.rgb, "shape", None)
        pc_count = len(observation.point_cloud) if isinstance(observation.point_cloud, np.ndarray) else None
        detector_name = type(self.detector).__name__ if self.detector is not None else "None"
        safety_detector_name = type(self.safety_detector).__name__ if self.safety_detector is not None else "None"
        print(
            "👁️ [Perception] input "
            f"target={target_name!r} question={question!r} detector={detector_name} "
            f"safety_detector={safety_detector_name} "
            f"rgb_shape={rgb_shape} has_depth={observation.depth is not None} "
            f"point_cloud_count={pc_count}",
            flush=True,
        )
        if observation.rgb is not None:
            raw_detections = self._detect_all_objects(observation)
            if self.detector is not None:
                target_box, target_confidence = self._detect_target(observation, target_name, raw_detections)
                print(
                    f"👁️ [Perception] detector_result target={target_name!r} "
                    f"box={target_box} confidence={target_confidence:.3f}",
                    flush=True,
                )
                if target_box is not None:
                    target_class = target_name or "target"
                    if not self._contains_similar_box(raw_detections, target_box, target_class):
                        raw_detections.append(
                            {
                                "class_name": target_class,
                                "box": target_box,
                                "confidence": target_confidence,
                            }
                        )
        elif self.detector is None:
            print("👁️ [Perception] skipped detection because detector=None", flush=True)
        elif observation.rgb is None:
            print("👁️ [Perception] skipped detection because rgb=None", flush=True)

        if self.enable_safety and observation.rgb is not None and raw_detections:
            tracked = self.tracker.update(raw_detections, observation.rgb)
            enriched, safety_map = self.safety_analyzer.analyze(tracked, observation.rgb.shape[:2])
            print(
                "👁️ [Perception] safety "
                f"raw={len(raw_detections)} tracked={len(tracked)} "
                f"danger={safety_map.get('danger_count', 0)} "
                f"status={safety_map.get('status')}",
                flush=True,
            )
            detections = [
                self._to_detection(observation, item)
                for item in enriched
            ]
        elif raw_detections:
            detections = [self._to_detection(observation, item) for item in raw_detections]
        elif self.safety_detector is None and self.enable_safety:
            print("👁️ [Perception] safety skipped because safety_detector=None", flush=True)

        road_map = {}
        if self.enable_safety and observation.rgb is not None:
            road_map = self.road_analyzer.analyze(observation, detections, safety_map)
            safety_map = self._merge_road_safety_map(safety_map, road_map)

        semantic_objects = [
            SemanticObject(
                label=d.class_name,
                confidence=d.confidence,
                position_3d=d.position_3d,
                bbox_2d=d.box,
                cost=self.semantic_costs.get(d.class_name.lower(), 1.0),
            )
            for d in detections
        ]

        obstacle_map = self._build_obstacle_map(observation.depth)
        obstacle_map = self._merge_safety_obstacle_map(obstacle_map, safety_map)
        print(
            f"👁️ [Perception] output detections={len(detections)} "
            f"semantic_objects={len(semantic_objects)} obstacle_map={obstacle_map} "
            f"safety_map={safety_map} road_map={road_map}",
            flush=True,
        )
        return PerceptionOutput(
            detections=detections,
            semantic_objects=semantic_objects,
            obstacle_map=obstacle_map,
            downsampled_point_cloud=self._downsample_point_cloud(observation.point_cloud),
            semantic_map={
                "objects": semantic_objects,
                "costs": self.semantic_costs,
                "question": question,
            },
            safety_map=safety_map,
        )

    def _detect_all_objects(self, observation):
        if self.safety_detector is None or not hasattr(self.safety_detector, "detect_all"):
            return []
        try:
            detections = self.safety_detector.detect_all(observation.rgb)
            print(
                f"👁️ [Perception] detect_all count={len(detections)} "
                f"detector={type(self.safety_detector).__name__}",
                flush=True,
            )
            return detections
        except Exception as exc:
            print(f"⚠️ [Perception] detect_all failed: {exc}", flush=True)
            return []

    def _detect_target(self, observation, target_name, raw_detections):
        if not target_name:
            return None, 0.0
        if self.detector is self.safety_detector and raw_detections:
            best = self._best_target_from_raw(raw_detections, target_name)
            if best is None:
                return None, 0.0
            return best["box"], float(best.get("confidence", 0.0))
        box, confidence = self.detector.detect(observation.rgb, target_name)
        return box, confidence

    def _best_target_from_raw(self, raw_detections, target_name):
        best = None
        best_conf = 0.0
        for det in raw_detections:
            class_name = det.get("class_name", "")
            conf = float(det.get("confidence", 0.0))
            if self._target_matches(target_name, class_name) and conf > best_conf:
                best = det
                best_conf = conf
        return best

    def _target_matches(self, target_name, class_name):
        if not target_name or not class_name:
            return False
        target = str(target_name).lower()
        label = str(class_name).lower()
        return target in label or label in target

    def _contains_similar_box(self, raw_detections, box, target_class):
        x1, y1, x2, y2 = box
        target_area = max(1.0, (x2 - x1) * (y2 - y1))
        target_cx = (x1 + x2) / 2.0
        target_cy = (y1 + y2) / 2.0
        for det in raw_detections:
            other = det.get("box")
            if other is None or len(other) != 4:
                continue
            ox1, oy1, ox2, oy2 = other
            other_area = max(1.0, (ox2 - ox1) * (oy2 - oy1))
            other_cx = (ox1 + ox2) / 2.0
            other_cy = (oy1 + oy2) / 2.0
            center_close = abs(target_cx - other_cx) < 25 and abs(target_cy - other_cy) < 25
            area_close = abs(target_area - other_area) / max(target_area, other_area) < 0.25
            if center_close and area_close:
                if not det.get("class_name") or self._target_matches(target_class, det.get("class_name")):
                    det["class_name"] = det.get("class_name") or target_class
                return True
        return False

    def _to_detection(self, observation, item):
        box = item.get("box")
        distance = self._median_depth(observation, box)
        metadata = {
            "area_delta": item.get("area_delta", 0.0),
            "hits": item.get("hits", 0),
            "in_safe_corridor": item.get("in_safe_corridor", False),
            "predicted_x_future": item.get("predicted_x_future"),
            "tracker": item.get("tracker"),
        }
        return Detection(
            class_name=item.get("class_name", "object"),
            box=box,
            confidence=float(item.get("confidence", 0.0)),
            distance_m=distance,
            position_3d=self._approximate_position(box, distance),
            track_id=item.get("track_id"),
            speed_percent=float(item.get("speed_percent", 0.0)),
            vx=float(item.get("vx_norm", item.get("vx", 0.0))),
            vy=float(item.get("vy_norm", item.get("vy", 0.0))),
            azimuth_deg=item.get("azimuth_deg"),
            clock_position=item.get("clock_position"),
            distance_zone=item.get("distance_zone"),
            distance_px=item.get("distance_px"),
            is_approaching=bool(item.get("is_approaching", False)),
            will_collide=bool(item.get("will_collide", False)),
            danger_score=float(item.get("danger_score", 0.0)),
            risk_level=item.get("risk_level", "safe"),
            metadata=metadata,
        )

    def _merge_safety_obstacle_map(self, obstacle_map, safety_map):
        if not safety_map:
            return obstacle_map
        merged = dict(obstacle_map or {})
        merged["available"] = True
        merged["blocked_ahead"] = bool(merged.get("blocked_ahead")) or bool(safety_map.get("blocked_ahead"))
        merged["safety_status"] = safety_map.get("status")
        merged["danger_count"] = safety_map.get("danger_count", 0)
        road_map = safety_map.get("road_map", {})
        if road_map:
            merged["road_available"] = road_map.get("available", False)
            merged["safe_line_x"] = road_map.get("safe_line_x")
            merged["steering_error"] = road_map.get("steering_error", 0.0)
            merged["pointcloud_blocked_ahead"] = road_map.get("pointcloud_blocked_ahead", False)
        return merged

    def _merge_road_safety_map(self, safety_map, road_map):
        merged = dict(safety_map or {})
        merged.setdefault("available", False)
        merged.setdefault("danger_count", 0)
        object_blocked = bool(merged.get("blocked_ahead", False))
        if not road_map:
            return merged

        merged["available"] = True
        merged["road_map"] = road_map
        merged["object_blocked_ahead"] = object_blocked
        merged["pointcloud_blocked_ahead"] = road_map.get("pointcloud_blocked_ahead", False)
        merged["free_space_confidence"] = road_map.get("free_space_confidence", 0.0)
        merged["safe_line_x"] = road_map.get("safe_line_x")
        merged["steering_error"] = road_map.get("steering_error", 0.0)
        merged["blocked_ahead"] = bool(road_map.get("blocked_ahead", False))
        merged["status"] = road_map.get("status", merged.get("status", "clear"))
        if road_map.get("safe_zone"):
            merged["safe_zone"] = road_map["safe_zone"]
        return merged

    def _median_depth(self, observation, box):
        # 1. Try depth frame first if available
        if observation.depth is not None:
            h, w = observation.depth.shape[:2]
            x1, y1, x2, y2 = [int(v) for v in box]
            x1, x2 = max(0, x1), min(w, x2)
            y1, y2 = max(0, y1), min(h, y2)
            if x2 > x1 and y2 > y1:
                region = observation.depth[y1:y2, x1:x2]
                valid = region[np.isfinite(region) & (region > 0)]
                if len(valid) > 0:
                    return float(np.median(valid))

        # 2. Fall back to Point Cloud Sensor Fusion (LiDAR)
        if observation.point_cloud is not None and isinstance(observation.point_cloud, np.ndarray):
            pts = observation.point_cloud
            W, H = 1280, 720
            hfov = 1.047
            vfov = 0.785
            
            x1, y1, x2, y2 = box
            theta_min = (0.5 - x2 / W) * hfov
            theta_max = (0.5 - x1 / W) * hfov
            phi_min = (0.5 - y2 / H) * vfov
            phi_max = (0.5 - y1 / H) * vfov
            
            forward_mask = pts[:, 0] > 0.1
            pts_f = pts[forward_mask]
            if len(pts_f) > 0:
                thetas = np.arctan2(pts_f[:, 1], pts_f[:, 0])
                phis = np.arctan2(pts_f[:, 2], pts_f[:, 0])
                
                in_box_mask = (thetas >= theta_min) & (thetas <= theta_max) & (phis >= phi_min) & (phis <= phi_max)
                pts_in_box = pts_f[in_box_mask]
                
                if len(pts_in_box) > 0:
                    dists = np.linalg.norm(pts_in_box, axis=1)
                    return float(np.median(dists))

        # 3. Size-based heuristic fallback
        W = 1280
        x1, y1, x2, y2 = box
        box_w = x2 - x1
        if box_w > 0:
            est_dist = 2.0 * (W / (box_w * 2.0))
            return float(est_dist)
            
        return None

    def _approximate_position(self, box, distance):
        if distance is None:
            return None
        x1, y1, x2, y2 = box
        center_x = (x1 + x2) / 2.0
        center_y = (y1 + y2) / 2.0
        return (float(distance), float(center_x), float(center_y))

    def _build_obstacle_map(self, depth_frame):
        if depth_frame is None:
            return {"available": False}
        valid = depth_frame[np.isfinite(depth_frame) & (depth_frame > 0)]
        if len(valid) == 0:
            return {"available": False}

        h, w = depth_frame.shape[:2]
        center = depth_frame[int(h * 0.25) : int(h * 0.75), int(w * 0.33) : int(w * 0.66)]
        center_valid = center[np.isfinite(center) & (center > 0)]
        center_min = float(np.min(center_valid)) if len(center_valid) else None
        return {
            "available": True,
            "min_depth_m": float(np.min(valid)),
            "median_depth_m": float(np.median(valid)),
            "center_min_depth_m": center_min,
            "blocked_ahead": center_min is not None and center_min < 0.8,
        }

    def _downsample_point_cloud(self, point_cloud):
        if point_cloud is None:
            return None
        try:
            return point_cloud[:: self.downsample_stride]
        except TypeError:
            return point_cloud
