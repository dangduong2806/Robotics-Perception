import yaml
from ai2thor.controller import Controller

class AI2ThorEnv:
    """
    Wrapper for AI2-THOR simulator. Handles initialization, step execution,
    and retrieving RGB/depth frames.
    """
    def __init__(self, config_path):
        with open(config_path, "r", encoding="utf-8") as f:
            self.config = yaml.safe_load(f)
        
        print(f"🚀 Khởi động AI2-THOR với cấu hình: {self.config}")
        self.controller = Controller(
            agentMode=self.config.get("agentMode", "default"),
            visibilityDistance=self.config.get("visibilityDistance", 1.5),
            scene=self.config.get("scene", "FloorPlan10"),
            gridSize=self.config.get("gridSize", 0.25),
            renderDepthImage=self.config.get("renderDepthImage", True),
            width=self.config.get("width", 300),
            height=self.config.get("height", 300)
        )
        self.last_event = None

    def reset(self):
        """
        Reset environment by executing a Pass action to obtain initial event.
        """
        self.last_event = self.controller.step(action="Pass")
        return self.last_event

    def step(self, action, **kwargs):
        """
        Execute an action in the environment.
        """
        self.last_event = self.controller.step(action=action, **kwargs)
        return self.last_event

    def get_image(self):
        """
        Get current RGB frame as numpy array.
        """
        if self.last_event is not None:
            return self.last_event.frame
        return None

    def get_depth(self):
        """
        Get current Depth frame as numpy array.
        """
        if self.last_event is not None and hasattr(self.last_event, "depth_frame"):
            return self.last_event.depth_frame
        return None

    def close(self):
        """
        Stop the AI2-THOR controller.
        """
        self.controller.stop()
