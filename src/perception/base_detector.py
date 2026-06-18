from abc import ABC, abstractmethod
import numpy as np
from typing import Tuple, List, Optional

class BaseDetector(ABC):
    """
    Abstract base class for all perception/detector modules.
    Enforces interface segregation for vision-based object detection.
    """
    
    @abstractmethod
    def detect(self, image_array: np.ndarray, target_name: str) -> Tuple[Optional[List[float]], float]:
        """
        Detect a specific target object within the input image frame.
        
        Args:
            image_array (np.ndarray): The input image frame as a NumPy array.
            target_name (str): The name of the target object to detect.
            
        Returns:
            Tuple[Optional[List[float]], float]: A tuple containing:
                - bounding_box: A list of floats [x_min, y_min, x_max, y_max] or None if not detected.
                - confidence_score: The confidence score of the detection as a float (0.0 if not detected).
        """
        pass
