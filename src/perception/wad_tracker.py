from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import cv2
except ImportError:  # pragma: no cover - runtime container installs opencv-python.
    cv2 = None


def clip_box(box, width: int, height: int) -> Optional[List[float]]:
    if box is None or len(box) != 4:
        return None
    x1, y1, x2, y2 = [float(v) for v in box]
    x1 = max(0.0, min(x1, float(width - 1)))
    y1 = max(0.0, min(y1, float(height - 1)))
    x2 = max(x1 + 1.0, min(x2, float(width)))
    y2 = max(y1 + 1.0, min(y2, float(height)))
    if x2 <= x1 or y2 <= y1:
        return None
    return [x1, y1, x2, y2]


def box_area(box) -> float:
    return max(0.0, float(box[2] - box[0])) * max(0.0, float(box[3] - box[1]))


def box_center(box) -> Tuple[float, float]:
    return (float(box[0] + box[2]) / 2.0, float(box[1] + box[3]) / 2.0)


def calculate_iou(box1, box2) -> float:
    xx1 = max(box1[0], box2[0])
    yy1 = max(box1[1], box2[1])
    xx2 = min(box1[2], box2[2])
    yy2 = min(box1[3], box2[3])
    w = max(0.0, xx2 - xx1)
    h = max(0.0, yy2 - yy1)
    inter = w * h
    union = box_area(box1) + box_area(box2) - inter
    return float(inter / union) if union > 0 else 0.0


def compute_color_hist(rgb_image, box):
    if rgb_image is None or cv2 is None:
        return None
    h_img, w_img = rgb_image.shape[:2]
    clipped = clip_box(box, w_img, h_img)
    if clipped is None:
        return None
    x1, y1, x2, y2 = [int(v) for v in clipped]
    crop = rgb_image[y1:y2, x1:x2]
    if crop.size == 0:
        return None
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    hist = cv2.calcHist([hsv], [0, 1], None, [18, 20], [0, 180, 0, 256])
    cv2.normalize(hist, hist, 0, 1, cv2.NORM_MINMAX)
    return hist


def box_to_measurement(box) -> np.ndarray:
    """Convert [x1, y1, x2, y2] to SORT/KF measurement [cx, cy, area, ratio]."""
    x1, y1, x2, y2 = [float(v) for v in box]
    w = max(1.0, x2 - x1)
    h = max(1.0, y2 - y1)
    cx = x1 + w / 2.0
    cy = y1 + h / 2.0
    area = w * h
    ratio = w / h
    return np.array([[cx], [cy], [area], [ratio]], dtype=float)


def state_to_box(state) -> List[float]:
    """Convert KF state [cx, cy, area, ratio, ...] back to [x1, y1, x2, y2]."""
    cx = float(state[0])
    cy = float(state[1])
    area = max(1.0, float(state[2]))
    ratio = max(0.01, float(state[3]))
    width = max(1.0, np.sqrt(area * ratio))
    height = max(1.0, area / width)
    return [
        cx - width / 2.0,
        cy - height / 2.0,
        cx + width / 2.0,
        cy + height / 2.0,
    ]


class KalmanBoxFilter:
    """
    Small constant-velocity Kalman filter matching the notebook/SORT-style state.

    State:       [cx, cy, area, ratio, vx, vy, v_area]
    Measurement: [cx, cy, area, ratio]
    """

    def __init__(self, initial_box):
        self.x = np.zeros((7, 1), dtype=float)
        self.x[:4] = box_to_measurement(initial_box)

        dt = 1.0
        self.F = np.array(
            [
                [1, 0, 0, 0, dt, 0, 0],
                [0, 1, 0, 0, 0, dt, 0],
                [0, 0, 1, 0, 0, 0, dt],
                [0, 0, 0, 1, 0, 0, 0],
                [0, 0, 0, 0, 1, 0, 0],
                [0, 0, 0, 0, 0, 1, 0],
                [0, 0, 0, 0, 0, 0, 1],
            ],
            dtype=float,
        )
        self.H = np.array(
            [
                [1, 0, 0, 0, 0, 0, 0],
                [0, 1, 0, 0, 0, 0, 0],
                [0, 0, 1, 0, 0, 0, 0],
                [0, 0, 0, 1, 0, 0, 0],
            ],
            dtype=float,
        )

        self.P = np.eye(7, dtype=float)
        self.P[4:, 4:] *= 1000.0
        self.P *= 10.0

        self.R = np.eye(4, dtype=float)
        self.R[2:, 2:] *= 10.0

        self.Q = np.eye(7, dtype=float)
        self.Q[:4, :4] *= 0.01
        self.Q[4:, 4:] *= 0.01

    def predict(self) -> List[float]:
        # Prevent invalid negative area updates from exploding the box geometry.
        if (self.x[6, 0] + self.x[2, 0]) <= 0:
            self.x[6, 0] = 0.0
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        return state_to_box(self.x[:4, 0])

    def update(self, box):
        z = box_to_measurement(box)
        innovation = z - (self.H @ self.x)
        innovation_cov = self.H @ self.P @ self.H.T + self.R
        gain = self.P @ self.H.T @ np.linalg.pinv(innovation_cov)
        self.x = self.x + gain @ innovation
        identity = np.eye(self.P.shape[0])
        # Joseph form is a little more stable for long-running live streams.
        self.P = (identity - gain @ self.H) @ self.P @ (identity - gain @ self.H).T + gain @ self.R @ gain.T

    def mahalanobis(self, box) -> float:
        z = box_to_measurement(box)
        innovation = z - (self.H @ self.x)
        innovation_cov = self.H @ self.P @ self.H.T + self.R
        dist_sq = innovation.T @ np.linalg.pinv(innovation_cov) @ innovation
        return float(np.sqrt(max(0.0, dist_sq.item())))


class Track:
    def __init__(self, track_id: int, label: str, box: List[float], confidence: float, hist=None):
        self.track_id = int(track_id)
        self.label = str(label)
        self.confidence = float(confidence)
        self.hist = hist
        self.kf = KalmanBoxFilter(box)
        self.box = list(box)
        self.vx = 0.0
        self.vy = 0.0
        self.area_delta = 0.0
        self.hits = 1
        self.time_since_update = 0

    def predict(self, image_width: int, image_height: int) -> List[float]:
        predicted = self.kf.predict()
        self.box = clip_box(predicted, image_width, image_height) or self.box
        self.time_since_update += 1
        return self.box

    def predict_box(self) -> List[float]:
        return list(self.box)

    def update(self, det: Dict, rgb_image):
        old_area = max(1.0, float(self.kf.x[2, 0]))
        measurement_box = det["box"]
        self.kf.update(measurement_box)

        img_h, img_w = rgb_image.shape[:2]
        filtered_box = clip_box(state_to_box(self.kf.x[:4, 0]), img_w, img_h)
        self.box = filtered_box or measurement_box
        self.confidence = float(det.get("confidence", self.confidence))
        self.vx = float(self.kf.x[4, 0])
        self.vy = float(self.kf.x[5, 0])
        self.area_delta = float(self.kf.x[6, 0] / old_area)
        self.hits += 1
        self.time_since_update = 0

        new_hist = compute_color_hist(rgb_image, measurement_box)
        if self.hist is None:
            self.hist = new_hist
        elif new_hist is not None:
            self.hist = 0.7 * self.hist + 0.3 * new_hist
            if cv2 is not None:
                cv2.normalize(self.hist, self.hist, 0, 1, cv2.NORM_MINMAX)

    def mahalanobis(self, box) -> float:
        return self.kf.mahalanobis(box)

    def to_detection(self) -> Dict:
        return {
            "class_name": self.label,
            "box": list(self.box),
            "confidence": float(self.confidence),
            "track_id": int(self.track_id),
            "vx": float(self.vx),
            "vy": float(self.vy),
            "area_delta": float(self.area_delta),
            "hits": int(self.hits),
            "tracker": "kalman",
        }


class WADObjectTracker:
    """Streaming WAD tracker using a SORT-style Kalman filter and association."""

    def __init__(
        self,
        min_area_ratio=0.002,
        max_age=12,
        iou_threshold=0.18,
        recovery_color_threshold=0.45,
        recovery_distance_threshold=3.0,
        recovery_mahalanobis_threshold=9.0,
    ):
        self.min_area_ratio = float(min_area_ratio)
        self.max_age = int(max_age)
        self.iou_threshold = float(iou_threshold)
        self.recovery_color_threshold = float(recovery_color_threshold)
        self.recovery_distance_threshold = float(recovery_distance_threshold)
        self.recovery_mahalanobis_threshold = float(recovery_mahalanobis_threshold)
        self.tracks: List[Track] = []
        self.next_track_id = 1

    def update(self, detections: List[Dict], rgb_image) -> List[Dict]:
        if rgb_image is None:
            return []
        img_h, img_w = rgb_image.shape[:2]
        min_area = img_w * img_h * self.min_area_ratio
        valid: List[Dict] = []
        small: List[Dict] = []

        for det in detections:
            box = clip_box(det.get("box"), img_w, img_h)
            if box is None:
                continue
            clean = {
                "class_name": str(det.get("class_name") or det.get("label") or "object"),
                "box": box,
                "confidence": float(det.get("confidence", det.get("score", 0.0))),
            }
            if box_area(box) >= min_area:
                valid.append(clean)
            else:
                small.append(clean)

        for trk in self.tracks:
            trk.predict(img_w, img_h)

        matches = self._associate(valid, rgb_image)
        matched_dets = set()
        current_results: List[Dict] = []

        for trk_idx, det_idx in matches:
            trk = self.tracks[trk_idx]
            det = valid[det_idx]
            trk.update(det, rgb_image)
            matched_dets.add(det_idx)
            current_results.append(trk.to_detection())

        for det_idx, det in enumerate(valid):
            if det_idx in matched_dets:
                continue
            hist = compute_color_hist(rgb_image, det["box"])
            trk = Track(
                track_id=self.next_track_id,
                label=det["class_name"],
                box=det["box"],
                confidence=det["confidence"],
                hist=hist,
            )
            self.next_track_id += 1
            self.tracks.append(trk)
            current_results.append(trk.to_detection())

        for det in small:
            item = dict(det)
            item.update(
                {
                    "track_id": None,
                    "vx": 0.0,
                    "vy": 0.0,
                    "area_delta": 0.0,
                    "hits": 0,
                    "tracker": "untracked_small",
                }
            )
            current_results.append(item)

        self.tracks = [trk for trk in self.tracks if trk.time_since_update <= self.max_age]
        current_results.sort(key=lambda d: box_area(d["box"]), reverse=True)
        return current_results

    def _associate(self, detections: List[Dict], rgb_image) -> List[Tuple[int, int]]:
        candidates: List[Tuple[float, int, int]] = []
        for trk_idx, trk in enumerate(self.tracks):
            predicted = trk.predict_box()
            for det_idx, det in enumerate(detections):
                if trk.label.lower() != det["class_name"].lower():
                    continue

                iou = calculate_iou(predicted, det["box"])
                color_cost = 0.5
                det_hist = compute_color_hist(rgb_image, det["box"])
                if cv2 is not None and trk.hist is not None and det_hist is not None:
                    color_cost = float(cv2.compareHist(trk.hist, det_hist, cv2.HISTCMP_BHATTACHARYYA))

                trk_cx, trk_cy = box_center(predicted)
                det_cx, det_cy = box_center(det["box"])
                det_h = max(1.0, det["box"][3] - det["box"][1])
                norm_dist = np.hypot(trk_cx - det_cx, trk_cy - det_cy) / det_h
                maha = trk.mahalanobis(det["box"])

                if iou >= self.iou_threshold:
                    cost = (1.0 - iou) + 0.10 * color_cost + 0.03 * min(maha, 10.0)
                    candidates.append((cost, trk_idx, det_idx))
                elif (
                    color_cost <= self.recovery_color_threshold
                    and norm_dist <= self.recovery_distance_threshold
                    and maha <= self.recovery_mahalanobis_threshold
                ):
                    cost = (
                        0.85
                        + 0.40 * color_cost
                        + 0.15 * (norm_dist / self.recovery_distance_threshold)
                        + 0.10 * (maha / self.recovery_mahalanobis_threshold)
                    )
                    candidates.append((cost, trk_idx, det_idx))

        candidates.sort(key=lambda item: item[0])
        used_tracks = set()
        used_dets = set()
        matches: List[Tuple[int, int]] = []
        for cost, trk_idx, det_idx in candidates:
            if trk_idx in used_tracks or det_idx in used_dets:
                continue
            if cost > 1.35:
                continue
            used_tracks.add(trk_idx)
            used_dets.add(det_idx)
            matches.append((trk_idx, det_idx))
        return matches
