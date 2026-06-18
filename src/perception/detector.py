import os
import yaml
from ultralytics import YOLO

class YoloDetector:
    """
    Wrapper class for the Ultralytics YOLO vision model.
    Handles loading model weights and runing object detection on frames.
    """
    def __init__(self, config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        
        self.model_path = self.config.get("model_path", "data/weights/yolov8n.pt")
        self.confidence_threshold = self.config.get("confidence_threshold", 0.25)
        import torch
        self.device = self.config.get("device", "cuda")
        if self.device == "cuda" and not torch.cuda.is_available():
            print("⚠️ CUDA không khả dụng trên hệ thống này. Tự động chuyển sang CPU.")
            self.device = "cpu"
        self.filter_classes = self.config.get("classes", None)
        
        # Ensure weights folder exists
        weights_dir = os.path.dirname(self.model_path)
        if weights_dir:
            os.makedirs(weights_dir, exist_ok=True)
            
        print(f"👁️ Tải mô hình YOLO từ: {self.model_path} trên thiết bị: {self.device}")
        self.model = YOLO(self.model_path)
        
    def detect(self, frame):
        """
        Run YOLO detection on a single frame.
        
        Args:
            frame (np.ndarray): Input RGB frame (usually from AI2-THOR).
            
        Returns:
            list: List of dictionaries containing detection results:
                  [{'box': [x1, y1, x2, y2], 'confidence': float, 'class_id': int, 'class_name': str}]
        """
        # Run inference
        results = self.model.predict(
            source=frame,
            conf=self.confidence_threshold,
            device=self.device,
            verbose=False
        )
        
        detections = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                # Get coordinates
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                cls_name = self.model.names[cls_id]
                
                # Check class filtering
                if self.filter_classes is not None:
                    if cls_id not in self.filter_classes and cls_name not in self.filter_classes:
                        continue
                        
                detections.append({
                    "box": [x1, y1, x2, y2],
                    "confidence": conf,
                    "class_id": cls_id,
                    "class_name": cls_name
                })
                
        return detections
