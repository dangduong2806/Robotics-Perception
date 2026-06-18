import yaml
from ai2thor.controller import Controller

class AI2ThorEnv:
    """
    Wrapper for AI2-THOR simulator (The Environment).
    Provides a clean interface for agent interactions.
    """
    def __init__(self, config_dict):
        """
        Hàm khởi tạo. Gọi Controller của thư viện ai2thor để mở cửa sổ giả lập.
        Nhận vào một dictionary cấu hình (hoặc chuỗi đường dẫn đến file yaml).
        """
        if isinstance(config_dict, str):
            with open(config_dict, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = config_dict
            
        self.scene = self.config.get("scene", "FloorPlan10")
        print(f"🚀 Khởi động AI2-THOR với cấu hình: {self.config}")
        
        self.controller = Controller(
            agentMode=self.config.get("agentMode", "default"),
            visibilityDistance=self.config.get("visibilityDistance", 1.5),
            scene=self.scene,
            gridSize=self.config.get("gridSize", 0.25),
            renderDepthImage=self.config.get("renderDepthImage", True),
            width=self.config.get("width", 300),
            height=self.config.get("height", 300)
        )
        self.last_event = None

    def reset(self):
        """
        Hàm làm mới. Đặt robot vào vị trí bắt đầu/ngẫu nhiên trong phòng để bắt đầu lượt chạy mới.
        Trả về trạng thái ban đầu (ảnh RGB).
        """
        self.controller.reset(scene=self.scene)
        self.last_event = self.controller.step(action="Pass")
        return self.get_state()

    def get_state(self):
        """
        Hàm lấy dữ liệu. Trích xuất mảng pixel RGB từ controller.last_event.frame
        và chuyển đổi sang định dạng mảng NumPy chuẩn.
        """
        if self.controller.last_event is not None:
            self.last_event = self.controller.last_event
            return self.last_event.frame
        return None

    def step(self, action_string):
        """
        Hàm thực thi. Nhận lệnh (ví dụ: "MoveAhead") và đẩy lệnh đó vào controller.step(action).
        Trả về trạng thái mới (bức ảnh mới) sau khi di chuyển.
        """
        self.last_event = self.controller.step(action=action_string)
        # return self.get_state()
        return self.last_event

    def get_image(self):
        """
        Hàm phụ trợ lấy ảnh RGB.
        """
        return self.get_state()

    def get_depth(self):
        """
        Hàm phụ trợ lấy ảnh Depth.
        """
        if self.controller.last_event is not None and hasattr(self.controller.last_event, "depth_frame"):
            return self.controller.last_event.depth_frame
        return None

    def close(self):
        """
        Dừng controller để giải phóng tài nguyên.
        """
        self.controller.stop()
