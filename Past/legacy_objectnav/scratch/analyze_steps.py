import os
import cv2
import numpy as np
from ultralytics import YOLO

# Load model
model = YOLO("data/weights/yolov8n.pt")

image_dir = "data/test_images"
images = sorted([f for f in os.listdir(image_dir) if f.startswith("step_") and f.endswith(".png")])

print(f"Analyzing {len(images)} images in {image_dir}...")

for img_name in images:
    img_path = os.path.join(image_dir, img_name)
    img = cv2.imread(img_path)
    if img is None:
        continue
    
    # Left half is RGB frame
    h, w, c = img.shape
    rgb_frame = img[:, :w//2]
    depth_frame = img[:, w//2:]
    
    # Run YOLO prediction
    results = model.predict(rgb_frame, verbose=False)
    
    detections = []
    for r in results:
        for box in r.boxes:
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            cls_name = model.names[cls_id]
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            detections.append(f"{cls_name}({conf:.2f}, size={int(x2-x1)}x{int(y2-y1)})")
            
    # Calculate average depth in the center to check for close obstacles
    # Convert depth_frame (which has colormap applied) to approximate distance or just check the colors
    # The center of depth map:
    cy1, cy2 = int(h * 0.25), int(h * 0.75)
    cx1, cx2 = int(w//2 * 0.33), int(w//2 * 0.66)
    center_depth_crop = depth_frame[cy1:cy2, cx1:cx2]
    # In INFERNO colormap, dark/black means 0, bright/yellow/white means high, or vice versa depending on mapping
    # Let's just print detections for now.
    print(f"{img_name}: Detections: {', '.join(detections)}")
