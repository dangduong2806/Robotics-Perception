from src.core import Plan, Pose2D


class SemanticGraphPlanner:
    """
    Lightweight planner facade matching workflow.md.

    The real hospital stack can replace this facade with GBPlanner3 output from
    /gbplanner_path while keeping the downstream navigation contract unchanged.
    """

    def __init__(self, safety_radius_m=0.8):
        self.safety_radius_m = float(safety_radius_m)

    def plan(self, observation, perception, mission):
        mode = mission.get("mode", "explore")
        if mode in ["stop", "idle"]:
            return Plan(
                waypoints=[],
                target_waypoint=None,
                semantic_costs=self._semantic_costs(perception),
                mode=mode,
                done=False,
                reason="waiting_for_instruction",
            )

        target = mission.get("target")
        if target:
            for detection in perception.detections:
                if target.lower() in detection.class_name.lower():
                    # 1. Nếu có depth, dừng lại nếu <= 1.2m
                    if detection.distance_m is not None and detection.distance_m <= 1.2:
                        return Plan(done=True, mode="target_reached", reason="target_close_enough")
                    
                    # 2. Nếu không có depth (VD: UGV này không có camera chiều sâu),
                    # dùng kích thước Bounding Box để ước lượng khoảng cách.
                    box = detection.box
                    if box is not None and len(box) == 4:
                        x_min, y_min, x_max, y_max = box
                        box_width = x_max - x_min
                        box_height = y_max - y_min
                        
                        # Giả sử ảnh rộng 1280, nếu box width > 600 (chiếm nửa màn hình), coi như đã đến gần
                        if box_width > 600 or box_height > 400:
                            return Plan(done=True, mode="target_reached", reason="target_large_enough_no_depth")
                            
                        # Điều hướng (Steering): Tính tâm vật thể để bẻ lái
                        center_x = (x_min + x_max) / 2.0
                        img_center_x = 1280 / 2.0 # Độ rộng ảnh hiện tại là 1280
                        
                        # Độ lệch tâm (âm là vật bên trái, dương là vật bên phải)
                        offset = img_center_x - center_x
                        
                        # Đổi ra Yaw: Vật bên trái (offset dương) -> Yaw dương (quay trái)
                        # Offset max là 640 -> Yaw max khoảng 0.5 radian
                        target_yaw = (offset / 640.0) * 0.5
                        
                        return Plan(
                            waypoints=[Pose2D(x=1.0, y=0.0, yaw=target_yaw)],
                            target_waypoint=Pose2D(x=1.0, y=0.0, yaw=target_yaw),
                            semantic_costs=self._semantic_costs(perception),
                            mode="approach_target",
                            reason="target_detected",
                        )

                    return Plan(
                        waypoints=[Pose2D(x=1.0, y=0.0, yaw=0.0)],
                        target_waypoint=Pose2D(x=1.0, y=0.0, yaw=0.0),
                        semantic_costs=self._semantic_costs(perception),
                        mode="approach_target",
                        reason="target_detected_but_no_box",
                    )

        if perception.obstacle_map.get("blocked_ahead"):
            return Plan(
                waypoints=[Pose2D(x=0.0, y=0.0, yaw=45.0)],
                target_waypoint=Pose2D(x=0.0, y=0.0, yaw=45.0),
                semantic_costs=self._semantic_costs(perception),
                mode="avoid_obstacle",
                reason="blocked_ahead",
            )

        return Plan(
            waypoints=[Pose2D(x=0.0, y=0.0, yaw=0.8)],
            target_waypoint=Pose2D(x=0.0, y=0.0, yaw=0.8),
            semantic_costs=self._semantic_costs(perception),
            mode=mission.get("mode", "explore"),
            reason="explore_frontier",
        )

    def _semantic_costs(self, perception):
        return {obj.label: obj.cost for obj in perception.semantic_objects}
