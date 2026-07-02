from src.core import Plan, Pose2D


class SemanticGraphPlanner:
    """
    Lightweight planner facade matching workflow.md.

    The real hospital stack can replace this facade with GBPlanner3 output from
    /gbplanner_path while keeping the downstream navigation contract unchanged.
    """

    def __init__(self, safety_radius_m=0.8):
        self.safety_radius_m = float(safety_radius_m)
        self.start_pose = None
        self.current_mission_id = None
        self.safe_line_filter_alpha = 0.22
        self.safe_line_deadband = 0.025
        self._filtered_safe_line_error = None
        self.curved_avoidance_heading = 0.65
        self.curved_avoidance_speed_scale = 0.35

    def plan(self, observation, perception, mission):
        mode = mission.get("mode", "explore")
        target = mission.get("target")
        print(
            f"🧭 [Planner] input mode={mode!r} target={target!r} "
            f"detections={len(perception.detections)} obstacle_map={perception.obstacle_map} "
            f"safety={getattr(perception, 'safety_map', {})}",
            flush=True,
        )

        if mode in ["stop", "idle"]:
            self._reset_safe_line_filter()
            print("🧭 [Planner] decision=stop reason=waiting_for_instruction", flush=True)
            return Plan(
                waypoints=[],
                target_waypoint=None,
                semantic_costs=self._semantic_costs(perception),
                mode=mode,
                done=False,
                reason="waiting_for_instruction",
            )

        dangerous_blocker = self._dangerous_blocker(perception, target)

        # 1. Hỗ trợ di chuyển tịnh tiến tương đối
        if mode == "move_forward":
            if dangerous_blocker is not None:
                safe_plan = self._safe_line_plan(
                    perception,
                    mode="follow_safe_line",
                    reason="safe_line_around_danger",
                    speed_scale=0.55,
                )
                if safe_plan is not None:
                    print("🧭 [Planner] decision=follow_safe_line reason=safe_line_around_danger", flush=True)
                    return safe_plan
                print("🧭 [Planner] decision=curve_avoid reason=dangerous_object_ahead", flush=True)
                return self._curved_avoidance_plan(
                    perception,
                    reason="dangerous_object_ahead",
                    dangerous_blocker=dangerous_blocker,
                )

            if perception.obstacle_map.get("blocked_ahead"):
                reason = "blocked_ahead"
                print(f"🧭 [Planner] decision=curve_avoid reason={reason}", flush=True)
                return self._curved_avoidance_plan(
                    perception,
                    reason=reason,
                    dangerous_blocker=dangerous_blocker,
                )

            safe_waypoint, safe_metadata = self._safe_line_waypoint(perception)
            target_dist = float(mission.get("target_distance", 2.0))
            current_odom = observation.odom

            if self.start_pose is None or self.current_mission_id != id(mission):
                self.start_pose = current_odom
                self.current_mission_id = id(mission)
                print(
                    f"🎬 [Planner] Bắt đầu di chuyển tiến: start_x={self.start_pose.x:.2f}, "
                    f"start_y={self.start_pose.y:.2f}, target={target_dist}m",
                    flush=True,
                )

            dx = current_odom.x - self.start_pose.x
            dy = current_odom.y - self.start_pose.y
            dist_traveled = (dx**2 + dy**2) ** 0.5

            if dist_traveled >= target_dist:
                print(
                    f"🛑 [Planner] Hoàn thành di chuyển tiến {dist_traveled:.2f}m >= {target_dist}m",
                    flush=True,
                )
                self.start_pose = None
                return Plan(done=True, mode="target_reached", reason="distance_completed")

            waypoint = safe_waypoint or Pose2D(x=1.0, y=0.0, yaw=0.0)
            reason = "moving_ahead_on_safe_line" if safe_waypoint is not None else "moving_ahead"
            return Plan(
                waypoints=[waypoint],
                target_waypoint=waypoint,
                semantic_costs=self._semantic_costs(perception),
                mode="move_forward",
                reason=reason,
                metadata=safe_metadata,
            )

        # 2. Hỗ trợ xoay robot tương đối
        if mode == "rotate":
            target_yaw_diff = float(mission.get("target_angle_deg", 90.0)) * 3.14159 / 180.0
            current_odom = observation.odom

            if self.start_pose is None or self.current_mission_id != id(mission):
                self.start_pose = current_odom
                self.current_mission_id = id(mission)
                print(
                    f"🎬 [Planner] Bắt đầu xoay: start_yaw={self.start_pose.yaw:.2f}, "
                    f"target_diff={target_yaw_diff:.2f} rad",
                    flush=True,
                )

            yaw_diff = current_odom.yaw - self.start_pose.yaw
            while yaw_diff > 3.14159:
                yaw_diff -= 2 * 3.14159
            while yaw_diff < -3.14159:
                yaw_diff += 2 * 3.14159

            if abs(yaw_diff) >= abs(target_yaw_diff):
                print(
                    f"🛑 [Planner] Hoàn thành xoay {yaw_diff:.2f} rad >= {target_yaw_diff:.2f} rad",
                    flush=True,
                )
                self.start_pose = None
                return Plan(done=True, mode="target_reached", reason="angle_completed")

            yaw_speed = 0.8 if target_yaw_diff > 0 else -0.8
            return Plan(
                waypoints=[Pose2D(x=0.0, y=0.0, yaw=yaw_speed)],
                target_waypoint=Pose2D(x=0.0, y=0.0, yaw=yaw_speed),
                semantic_costs=self._semantic_costs(perception),
                mode="rotate",
                reason="rotating",
            )

        if target:
            for detection in perception.detections:
                print(
                    f"🧭 [Planner] inspect_detection class={detection.class_name!r} "
                    f"confidence={detection.confidence:.3f} distance_m={detection.distance_m} "
                    f"risk={detection.risk_level} score={detection.danger_score:.3f} "
                    f"box={detection.box}",
                    flush=True,
                )
                if self._detection_matches(target, detection.class_name):
                    # 1. Nếu có depth, dừng lại nếu <= 1.2m
                    if detection.distance_m is not None and detection.distance_m <= 1.2:
                        print("🧭 [Planner] decision=done reason=target_close_enough", flush=True)
                        return Plan(done=True, mode="target_reached", reason="target_close_enough")

                    # 2. Nếu không có depth, dùng kích thước Bounding Box để ước lượng khoảng cách.
                    box = detection.box
                    if box is not None and len(box) == 4:
                        x_min, y_min, x_max, y_max = box
                        box_width = x_max - x_min
                        box_height = y_max - y_min

                        # Nếu box chiếm phần lớn màn hình, coi như đã đến gần.
                        if box_width > 600 or box_height > 400:
                            print(
                                "🧭 [Planner] decision=done reason=target_large_enough_no_depth",
                                flush=True,
                            )
                            return Plan(done=True, mode="target_reached", reason="target_large_enough_no_depth")

                        # Điều hướng: vật bên trái -> yaw dương; vật bên phải -> yaw âm.
                        center_x = (x_min + x_max) / 2.0
                        image_width = observation.rgb.shape[1] if observation.rgb is not None else 1280
                        img_center_x = image_width / 2.0
                        offset = img_center_x - center_x
                        target_yaw = (offset / max(1.0, img_center_x)) * 0.5
                        speed_scale = 0.45 if detection.risk_level == "danger" else 1.0
                        reason = "target_detected_cautious" if speed_scale < 1.0 else "target_detected"
                        metadata = {
                            "target_class": detection.class_name,
                            "target_box": detection.box,
                            "target_track_id": detection.track_id,
                            "speed_scale": speed_scale,
                        }
                        safe_waypoint, safe_metadata = self._safe_line_waypoint(
                            perception,
                            speed_scale=speed_scale,
                        )
                        if safe_waypoint is not None:
                            raw_target_yaw = target_yaw
                            road_yaw = safe_waypoint.yaw
                            target_yaw = max(-0.8, min(0.8, (0.65 * road_yaw) + (0.35 * raw_target_yaw)))
                            metadata.update(safe_metadata)
                            metadata.update(
                                {
                                    "target_yaw": round(float(raw_target_yaw), 3),
                                    "road_yaw": round(float(road_yaw), 3),
                                    "speed_scale": min(
                                        speed_scale,
                                        float(safe_metadata.get("speed_scale", speed_scale) or speed_scale),
                                    ),
                                }
                            )
                            reason = (
                                "target_detected_cautious_follow_safe_line"
                                if speed_scale < 1.0
                                else "target_detected_follow_safe_line"
                            )
                        print(
                            "🧭 [Planner] decision=approach_target "
                            f"reason={reason} center_x={center_x:.1f} "
                            f"offset={offset:.1f} target_yaw={target_yaw:.3f} "
                            f"speed_scale={metadata.get('speed_scale', speed_scale):.2f}",
                            flush=True,
                        )

                        return Plan(
                            waypoints=[Pose2D(x=1.0, y=0.0, yaw=target_yaw)],
                            target_waypoint=Pose2D(x=1.0, y=0.0, yaw=target_yaw),
                            semantic_costs=self._semantic_costs(perception),
                            mode="approach_target",
                            reason=reason,
                            metadata=metadata,
                        )

                    print("🧭 [Planner] decision=approach_target reason=target_detected_but_no_box", flush=True)
                    safe_waypoint, safe_metadata = self._safe_line_waypoint(perception, speed_scale=0.7)
                    waypoint = safe_waypoint or Pose2D(x=1.0, y=0.0, yaw=0.0)
                    metadata = {"target_class": detection.class_name, "speed_scale": 0.7}
                    reason = "target_detected_but_no_box"
                    if safe_waypoint is not None:
                        metadata.update(safe_metadata)
                        metadata["speed_scale"] = min(0.7, float(safe_metadata.get("speed_scale", 0.7) or 0.7))
                        reason = "target_detected_no_box_follow_safe_line"
                    return Plan(
                        waypoints=[waypoint],
                        target_waypoint=waypoint,
                        semantic_costs=self._semantic_costs(perception),
                        mode="approach_target",
                        reason=reason,
                        metadata=metadata,
                    )

                print(f"🧭 [Planner] detection did not match target={target!r}", flush=True)

        if dangerous_blocker is not None:
            safe_plan = self._safe_line_plan(
                perception,
                mode="follow_safe_line",
                reason="safe_line_around_danger",
                speed_scale=0.55,
                extra_metadata={
                    "blocker_class": dangerous_blocker.class_name,
                    "blocker_score": dangerous_blocker.danger_score,
                },
            )
            if safe_plan is not None:
                print(
                    "🧭 [Planner] decision=follow_safe_line "
                    f"reason=safe_line_around_danger class={dangerous_blocker.class_name!r}",
                    flush=True,
                )
                return safe_plan
            print(
                "🧭 [Planner] decision=curve_avoid "
                f"reason=dangerous_object_ahead class={dangerous_blocker.class_name!r} "
                f"score={dangerous_blocker.danger_score:.3f}",
                flush=True,
            )
            return self._curved_avoidance_plan(
                perception,
                reason="dangerous_object_ahead",
                dangerous_blocker=dangerous_blocker,
            )

        if perception.obstacle_map.get("blocked_ahead"):
            safe_plan = self._safe_line_plan(
                perception,
                mode="follow_safe_line",
                reason="safe_line_around_obstacle",
                speed_scale=0.50,
            )
            if safe_plan is not None:
                print("🧭 [Planner] decision=follow_safe_line reason=safe_line_around_obstacle", flush=True)
                return safe_plan
            print("🧭 [Planner] decision=curve_avoid reason=blocked_ahead", flush=True)
            return self._curved_avoidance_plan(perception, reason="blocked_ahead")

        safe_plan = self._safe_line_plan(
            perception,
            mode=mission.get("mode", "explore"),
            reason="follow_free_space",
        )
        if safe_plan is not None:
            print("🧭 [Planner] decision=follow_safe_line reason=follow_free_space", flush=True)
            return safe_plan

        print("🧭 [Planner] decision=search reason=explore_frontier", flush=True)
        return Plan(
            waypoints=[Pose2D(x=0.0, y=0.0, yaw=0.8)],
            target_waypoint=Pose2D(x=0.0, y=0.0, yaw=0.8),
            semantic_costs=self._semantic_costs(perception),
            mode=mission.get("mode", "explore"),
            reason="explore_frontier",
        )

    def _semantic_costs(self, perception):
        return {obj.label: obj.cost for obj in perception.semantic_objects}

    def _detection_matches(self, target, class_name):
        if not target or not class_name:
            return False
        target = str(target).lower()
        class_name = str(class_name).lower()
        return target in class_name or class_name in target

    def _dangerous_blocker(self, perception, target):
        blockers = []
        for detection in perception.detections:
            if detection.risk_level != "danger":
                continue
            if target and self._detection_matches(target, detection.class_name):
                continue
            if not detection.metadata.get("in_safe_corridor", False):
                continue
            if detection.distance_zone not in {"Close", "Quite close"}:
                continue
            blockers.append(detection)
        if not blockers:
            return None
        return max(blockers, key=lambda det: det.danger_score)

    def _safe_line_plan(self, perception, mode, reason, speed_scale=1.0, extra_metadata=None):
        waypoint, metadata = self._safe_line_waypoint(perception, speed_scale=speed_scale)
        if waypoint is None:
            return None
        if extra_metadata:
            metadata.update(extra_metadata)
        return Plan(
            waypoints=[waypoint],
            target_waypoint=waypoint,
            semantic_costs=self._semantic_costs(perception),
            mode=mode,
            reason=reason,
            metadata=metadata,
        )

    def _safe_line_waypoint(self, perception, speed_scale=1.0):
        road_map = getattr(perception, "safety_map", {}).get("road_map", {})
        if not road_map or not road_map.get("available") or road_map.get("blocked_ahead"):
            self._reset_safe_line_filter()
            return None, {}

        raw_steering_error = float(road_map.get("steering_error", 0.0) or 0.0)
        steering_error = self._smooth_safe_line_error(raw_steering_error)
        yaw = max(-0.8, min(0.8, -steering_error * 0.9))
        confidence = float(road_map.get("free_space_confidence", 1.0) or 0.0)
        confidence_scale = max(0.35, min(1.0, 0.45 + 0.55 * confidence))
        scale = min(float(speed_scale), confidence_scale)
        waypoint = Pose2D(x=1.0, y=0.0, yaw=yaw)
        metadata = {
            "safe_line_x": road_map.get("safe_line_x"),
            "steering_error": steering_error,
            "raw_steering_error": raw_steering_error,
            "filtered_steering_error": steering_error,
            "steering_filter_alpha": self.safe_line_filter_alpha,
            "free_space_confidence": confidence,
            "road_status": road_map.get("status"),
            "speed_scale": scale,
        }
        return waypoint, metadata

    def _smooth_safe_line_error(self, raw_error):
        raw_error = float(raw_error)
        if self._filtered_safe_line_error is None:
            filtered = raw_error
        else:
            alpha = max(0.0, min(1.0, float(self.safe_line_filter_alpha)))
            filtered = ((1.0 - alpha) * self._filtered_safe_line_error) + (alpha * raw_error)
        if abs(filtered) < self.safe_line_deadband:
            filtered = 0.0
        self._filtered_safe_line_error = filtered
        return filtered

    def _reset_safe_line_filter(self):
        self._filtered_safe_line_error = None

    def _curved_avoidance_plan(self, perception, reason, dangerous_blocker=None):
        yaw = self._curved_avoidance_yaw(perception, dangerous_blocker)
        waypoint = Pose2D(x=0.55, y=0.0, yaw=yaw)
        metadata = {
            "curved_avoidance": True,
            "speed_scale": self.curved_avoidance_speed_scale,
            "avoidance_heading": yaw,
            "blocker_class": getattr(dangerous_blocker, "class_name", None),
            "blocker_score": getattr(dangerous_blocker, "danger_score", 0.0),
        }
        return Plan(
            waypoints=[waypoint],
            target_waypoint=waypoint,
            semantic_costs=self._semantic_costs(perception),
            mode="avoid_obstacle",
            reason=reason,
            metadata=metadata,
        )

    def _curved_avoidance_yaw(self, perception, dangerous_blocker=None):
        road_map = getattr(perception, "safety_map", {}).get("road_map", {})
        if road_map:
            steering_error = road_map.get("steering_error")
            if steering_error is not None and abs(float(steering_error)) > 0.05:
                return max(-0.75, min(0.75, -float(steering_error) * 0.9))

        blocker = dangerous_blocker or self._strongest_blocker(perception)
        if blocker is not None and getattr(blocker, "box", None):
            x1, _, x2, _ = blocker.box
            center_x = (float(x1) + float(x2)) / 2.0
            image_center_x = 640.0
            return -self.curved_avoidance_heading if center_x < image_center_x else self.curved_avoidance_heading

        return self.curved_avoidance_heading

    def _strongest_blocker(self, perception):
        candidates = [
            detection
            for detection in perception.detections
            if detection.risk_level == "danger" or detection.metadata.get("in_safe_corridor", False)
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda detection: detection.danger_score)
