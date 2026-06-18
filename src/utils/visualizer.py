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
        color = (0, 255, 0)  # Green in BGR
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
