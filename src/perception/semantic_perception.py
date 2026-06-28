import numpy as np

from src.core import Detection, PerceptionOutput, SemanticObject


class GeometricSemanticPerception:
    """
    Combines geometric observations with detector output.

    In AI2-THOR mode this estimates obstacle/target distances from depth. In
    hospital ROS mode the same output shape can be filled by LiDAR, MiMoSa, and
    detection_vlm topics without changing downstream planning.
    """

    def __init__(self, detector=None, downsample_stride=4, semantic_costs=None):
        self.detector = detector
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
        if self.detector is not None and observation.rgb is not None:
            box, confidence = self.detector.detect(observation.rgb, target_name)
            if box is not None:
                distance = self._median_depth(observation, box)
                detections.append(
                    Detection(
                        class_name=target_name or "target",
                        box=box,
                        confidence=confidence,
                        distance_m=distance,
                        position_3d=self._approximate_position(box, distance),
                    )
                )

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
        )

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
