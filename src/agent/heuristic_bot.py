import numpy as np

class HeuristicBot:
    """
    A rule-based heuristic agent that decides the next action based on:
    1. YOLO detection (target seeking).
    2. Depth map and execution history (obstacle avoidance).
    """
    def __init__(self, target_object=None, image_width=300):
        self.target_object = target_object.lower() if target_object else None
        self.image_width = image_width
        self.obstacle_depth_threshold = 0.8  # meters
        self.target_close_depth_threshold = 1.2  # meters
        self.last_rotate_direction = "RotateRight"
        self.target_found = False

    def act(self, rgb_frame, depth_frame, detections, last_action_success=True):
        """
        Decide the next action.
        
        Args:
            rgb_frame (np.ndarray): RGB image from simulator.
            depth_frame (np.ndarray): Depth image from simulator.
            detections (list): Bounding box detections from YOLO.
            last_action_success (bool): Whether the previous action succeeded.
            
        Returns:
            str: Action to take ('MoveAhead', 'RotateLeft', 'RotateRight', 'Pass')
        """
        # If target already found, just Pass
        if self.target_found:
            print("🎯 Đã tìm thấy và tiếp cận mục tiêu thành công!")
            return "Pass"
            
        # 1. Target seeking logic
        if self.target_object and detections:
            # Find detection matching target object
            target_detections = [
                d for d in detections 
                if self.target_object in d["class_name"].lower()
            ]
            
            if target_detections:
                # Pick the highest confidence detection of the target
                target = max(target_detections, key=lambda x: x["confidence"])
                x1, y1, x2, y2 = target["box"]
                box_center_x = (x1 + x2) / 2
                
                print(f"🎯 Nhìn thấy mục tiêu '{target['class_name']}' với tự tin {target['confidence']:.2f}")
                
                # Check alignment
                left_bound = self.image_width * 0.4
                right_bound = self.image_width * 0.6
                
                if box_center_x < left_bound:
                    print("➡️ Mục tiêu ở bên trái, xoay trái.")
                    return "RotateLeft"
                elif box_center_x > right_bound:
                    print("➡️ Mục tiêu ở bên phải, xoay phải.")
                    return "RotateRight"
                else:
                    # Centered! Check distance using depth frame if available
                    if depth_frame is not None:
                        h, w = depth_frame.shape
                        ix1, iy1 = int(max(0, x1)), int(max(0, y1))
                        ix2, iy2 = int(min(w, x2)), int(min(h, y2))
                        
                        if ix2 > ix1 and iy2 > iy1:
                            box_depth = depth_frame[iy1:iy2, ix1:ix2]
                            valid_depth = box_depth[np.isfinite(box_depth) & (box_depth > 0)]
                            if len(valid_depth) > 0:
                                median_depth = np.median(valid_depth)
                                print(f"📏 Khoảng cách đến mục tiêu: {median_depth:.2f}m")
                                if median_depth <= self.target_close_depth_threshold:
                                    self.target_found = True
                                    print("🎉 Tiếp cận mục tiêu đủ gần!")
                                    return "Pass"
                            else:
                                print("📏 Không đo được độ sâu mục tiêu.")
                        else:
                            print("📏 Vị trí bounding box mục tiêu không hợp lệ.")
                    else:
                        # Fallback if depth map is missing
                        box_height_fraction = (y2 - y1) / rgb_frame.shape[0]
                        print(f"📏 Tỉ lệ chiều cao mục tiêu: {box_height_fraction:.2f}")
                        if box_height_fraction > 0.4:
                            self.target_found = True
                            print("🎉 Tiếp cận mục tiêu đủ gần (dựa trên kích thước)!")
                            return "Pass"
                            
                    print("➡️ Mục tiêu đã căn giữa, tiến lại gần.")
                    return "MoveAhead"

        # 2. Obstacle avoidance logic (Wandering mode)
        # If the last action failed (e.g. hit a wall), rotate to clear it
        if not last_action_success:
            # Alternate rotation direction to unstuck
            self.last_rotate_direction = "RotateLeft" if self.last_rotate_direction == "RotateRight" else "RotateRight"
            print(f"⚠️ Đụng tường! Xoay để tránh vật cản: {self.last_rotate_direction}")
            return self.last_rotate_direction

        # Check depth map in front
        if depth_frame is not None:
            h, w = depth_frame.shape
            # Define central region of depth map (middle 1/3 width, middle 1/2 height)
            cy1, cy2 = int(h * 0.25), int(h * 0.75)
            cx1, cx2 = int(w * 0.33), int(w * 0.66)
            
            center_depth = depth_frame[cy1:cy2, cx1:cx2]
            valid_depth = center_depth[np.isfinite(center_depth) & (center_depth > 0)]
            
            if len(valid_depth) > 0:
                min_depth = np.min(valid_depth)
                if min_depth < self.obstacle_depth_threshold:
                    # Obstacle too close in front, need to rotate
                    print(f"⚠️ Vật cản ở cự ly gần: {min_depth:.2f}m. Xoay để tránh: {self.last_rotate_direction}")
                    return self.last_rotate_direction

        # Default action: explore by moving forward
        return "MoveAhead"
