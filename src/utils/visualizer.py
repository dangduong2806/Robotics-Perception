import cv2
import numpy as np

def draw_detections(rgb_frame, detections):
    """
    Draw bounding boxes and labels onto the RGB frame.
    
    Args:
        rgb_frame (np.ndarray): Original RGB image (0-255).
        detections (list): Bounding box detections.
        
    Returns:
        np.ndarray: Image with drawn detections in BGR format.
    """
    # OpenCV uses BGR, so convert from RGB to BGR first
    bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
    
    for det in detections:
        x1, y1, x2, y2 = map(int, det["box"])
        conf = det["confidence"]
        class_name = det["class_name"]
        
        # Draw box
        color = (0, 0, 255) if det.get("risk_level") == "danger" else (0, 255, 0)
        cv2.rectangle(bgr_frame, (x1, y1), (x2, y2), color, 2)
        
        # Label
        label = f"{class_name} {conf:.2f}"
        font = cv2.FONT_HERSHEY_SIMPLEX
        scale = 0.4
        thickness = 1
        (label_w, label_h), baseline = cv2.getTextSize(label, font, scale, thickness)
        
        # Draw background rectangle for text
        cv2.rectangle(
            bgr_frame, 
            (x1, y1 - label_h - 4), 
            (x1 + label_w, y1), 
            color, 
            -1
        )
        # Put text
        cv2.putText(
            bgr_frame, 
            label, 
            (x1, y1 - 2), 
            font, 
            scale, 
            (0, 0, 0), 
            thickness, 
            cv2.LINE_AA
        )
        
    return bgr_frame

def draw_safety_overlay(rgb_frame, detections, safety_map=None):
    """
    Draw WAD safety perception on top of the front RGB camera frame.

    Red boxes are dangerous objects, green boxes are safe objects, and the
    translucent green polygon is the currently preferred safe road zone.
    """
    bgr_frame = cv2.cvtColor(rgb_frame, cv2.COLOR_RGB2BGR)
    safety_map = safety_map or {}
    safe_zone = safety_map.get("safe_zone") or {}
    polygon = safe_zone.get("polygon")
    centerline = safe_zone.get("centerline")

    if polygon:
        pts = np.array(polygon, dtype=np.int32)
        overlay = bgr_frame.copy()
        cv2.fillPoly(overlay, [pts], (0, 180, 0))
        bgr_frame = cv2.addWeighted(overlay, 0.20, bgr_frame, 0.80, 0)
        cv2.polylines(bgr_frame, [pts], isClosed=True, color=(0, 255, 0), thickness=2)

    if centerline and len(centerline) >= 2:
        pts = np.array(centerline, dtype=np.int32)
        cv2.polylines(bgr_frame, [pts], isClosed=False, color=(0, 255, 0), thickness=3, lineType=cv2.LINE_AA)
        for point in pts:
            cv2.circle(bgr_frame, tuple(int(v) for v in point), 4, (0, 255, 0), -1, cv2.LINE_AA)

    road_map = safety_map.get("road_map") or {}
    if road_map:
        status = road_map.get("status", "unknown")
        confidence = road_map.get("free_space_confidence")
        safe_line_x = road_map.get("safe_line_x")
        blocked = bool(road_map.get("blocked_ahead"))
        color = (0, 0, 255) if blocked else (0, 255, 0)
        conf_text = "-" if confidence is None else f"{float(confidence):.2f}"
        line_text = "-" if safe_line_x is None else f"{float(safe_line_x):.0f}px"
        _draw_label(bgr_frame, f"road:{status} conf:{conf_text} line:{line_text}", 12, 28, color)

    for det in detections:
        box = _field(det, "box")
        if box is None or len(box) != 4:
            continue
        x1, y1, x2, y2 = map(int, box)
        risk_level = _field(det, "risk_level", "safe")
        color = (0, 0, 255) if risk_level == "danger" else (0, 255, 0)
        cv2.rectangle(bgr_frame, (x1, y1), (x2, y2), color, 2)

        label = _safety_label(det)
        _draw_label(bgr_frame, label, x1, y1, color)

        metadata = _field(det, "metadata", {}) or {}
        predicted_x = metadata.get("predicted_x_future")
        if predicted_x is not None and risk_level == "danger":
            cx = int((x1 + x2) / 2)
            cy = int((y1 + y2) / 2)
            cv2.arrowedLine(
                bgr_frame,
                (cx, cy),
                (int(predicted_x), bgr_frame.shape[0] - 4),
                color,
                2,
                cv2.LINE_AA,
            )

    return bgr_frame


def _field(obj, name, default=None):
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _safety_label(det):
    class_name = _field(det, "class_name", "object")
    confidence = _field(det, "confidence", 0.0)
    score = _field(det, "danger_score", 0.0)
    track_id = _field(det, "track_id", None)
    zone = _field(det, "distance_zone", None)
    clock = _field(det, "clock_position", None)
    prefix = f"ID:{track_id} " if track_id is not None else ""
    label = f"{prefix}{class_name} {confidence:.2f} score:{score:.2f}"
    if zone or clock:
        label += f" {clock or ''} {zone or ''}".rstrip()
    return label


def _draw_label(frame, label, x1, y1, color):
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = 0.45
    thickness = 1
    (label_w, label_h), _ = cv2.getTextSize(label, font, scale, thickness)
    x1 = max(0, min(int(x1), frame.shape[1] - 1))
    y1 = max(0, min(int(y1), frame.shape[0] - 1))
    text_y = y1 - 6
    if text_y - label_h < 0:
        text_y = min(frame.shape[0] - 4, y1 + label_h + 8)
    bg_y1 = max(0, text_y - label_h - 4)
    bg_y2 = min(frame.shape[0], text_y + 4)
    bg_x2 = min(frame.shape[1], x1 + label_w + 8)
    cv2.rectangle(frame, (x1, bg_y1), (bg_x2, bg_y2), color, -1)
    cv2.putText(frame, label, (x1 + 4, text_y), font, scale, (0, 0, 0), thickness, cv2.LINE_AA)

def combine_rgb_depth(bgr_frame, depth_frame):
    """
    Normalize the depth frame, colorize it, and concatenate it horizontally with BGR frame.
    
    Args:
        bgr_frame (np.ndarray): Image in BGR format.
        depth_frame (np.ndarray): Depth image from simulator.
        
    Returns:
        np.ndarray: Combined image in BGR format.
    """
    if depth_frame is None:
        return bgr_frame
        
    # Replace NaN or Inf values with 0
    clean_depth = np.nan_to_num(depth_frame, nan=0.0, posinf=0.0, neginf=0.0)
    
    # Normalize depth map to 0-255
    depth_norm = cv2.normalize(clean_depth, None, 0, 255, cv2.NORM_MINMAX, dtype=cv2.CV_8U)
    
    # Apply colormap (INFERNO)
    depth_colormap = cv2.applyColorMap(depth_norm, cv2.COLORMAP_INFERNO)
    
    # Resize depth colormap to match BGR frame height if different
    if depth_colormap.shape[0] != bgr_frame.shape[0]:
        aspect = depth_colormap.shape[1] / depth_colormap.shape[0]
        new_width = int(bgr_frame.shape[0] * aspect)
        depth_colormap = cv2.resize(depth_colormap, (new_width, bgr_frame.shape[0]))
        
    # Concatenate side-by-side
    combined_img = cv2.hconcat([bgr_frame, depth_colormap])
    return combined_img

def save_frame(bgr_frame, path):
    """
    Save BGR image to file.
    """
    cv2.imwrite(path, bgr_frame)
