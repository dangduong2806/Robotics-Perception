import os
import yaml
from ultralytics import YOLO
import numpy as np
from typing import Dict, Tuple, List, Optional
from .base_detector import BaseDetector

class YoloDetector(BaseDetector):
    """
    Wrapper class for the Ultralytics YOLO vision model.
    Handles loading model weights and running object detection on frames.
    """
    def __init__(self, config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        
        self.model_path = self.config.get("model_path", "data/weights/yolov8n.pt")
        self.confidence_threshold = self.config.get("confidence_threshold", 0.25)
        import torch
        self.device = self.config.get("device", "cuda")
        if str(self.device).startswith("cuda") and not torch.cuda.is_available():
            print("⚠️ CUDA không khả dụng trên hệ thống này. Tự động chuyển sang CPU.")
            self.device = "cpu"
        self.imgsz = int(self.config.get("imgsz", 640))
        self.half = bool(self.config.get("half", str(self.device).startswith("cuda")))
        if not str(self.device).startswith("cuda"):
            self.half = False
        self.max_det = int(self.config.get("max_det", 100))
        self.filter_classes = self.config.get("classes", None)
        
        # Ensure weights folder exists
        weights_dir = os.path.dirname(self.model_path)
        if weights_dir:
            os.makedirs(weights_dir, exist_ok=True)
            
        print(
            f"👁️ Tải mô hình YOLO từ: {self.model_path} trên thiết bị: {self.device} "
            f"imgsz={self.imgsz} half={self.half} max_det={self.max_det}"
        )
        self.model = YOLO(self.model_path)
        
    def detect(self, image_array: np.ndarray, target_name: str) -> Tuple[Optional[List[float]], float]:
        """
        Run YOLO detection on a single frame searching for the target object.
        
        Args:
            image_array (np.ndarray): Input RGB frame.
            target_name (str): Name of the target object to detect.
            
        Returns:
            Tuple[Optional[List[float]], float]: Best bounding box and confidence score.
        """
        detections = self.detect_all(image_array)
        best_box = None
        best_conf = 0.0

        for det in detections:
            cls_name = det["class_name"]
            conf = float(det["confidence"])
            if target_name and target_name.lower() in cls_name.lower() and conf > best_conf:
                best_conf = conf
                best_box = det["box"]
                        
        return best_box, best_conf

    def detect_all(self, image_array: np.ndarray) -> List[Dict]:
        """Run YOLO and return all filtered detections on the frame."""
        if image_array is None:
            return []

        results = self.model.predict(
            source=image_array,
            conf=self.confidence_threshold,
            device=self.device,
            imgsz=self.imgsz,
            half=self.half,
            max_det=self.max_det,
            verbose=False,
        )

        detections = []
        for r in results:
            boxes = r.boxes
            for box in boxes:
                x1, y1, x2, y2 = box.xyxy[0].tolist()
                conf = float(box.conf[0])
                cls_id = int(box.cls[0])
                cls_name = self.model.names[cls_id]

                if self.filter_classes is not None:
                    if cls_id not in self.filter_classes and cls_name not in self.filter_classes:
                        continue

                detections.append(
                    {
                        "class_name": str(cls_name),
                        "box": [float(x1), float(y1), float(x2), float(y2)],
                        "confidence": conf,
                        "class_id": cls_id,
                    }
                )
        return detections
