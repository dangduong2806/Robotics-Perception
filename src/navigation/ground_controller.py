import math

from src.core import ControlCommand
from types import SimpleNamespace


class GroundPathController:
    """Converts planner output into ground robot velocity commands."""

    def __init__(self, cmd_topic="/smb_arl/cmd/vel", linear_speed=1.5, angular_speed=1.0):
        self.cmd_topic = cmd_topic
        self.linear_speed = float(linear_speed)
        self.angular_speed = float(angular_speed)
        self.min_lookahead_m = 0.35
        self.max_curvature = 2.4
        self.angular_deadband = 0.025

    def compute(self, plan, observation, perception=None):
        from src.core import shared_robot_state
        linear_speed = shared_robot_state.max_linear_speed
        angular_speed = shared_robot_state.max_angular_speed
        speed_scale = float(plan.metadata.get("speed_scale", 1.0)) if getattr(plan, "metadata", None) else 1.0
        if perception and perception.safety_map.get("blocked_ahead") and plan.mode != "avoid_obstacle":
            speed_scale = min(speed_scale, 0.45)
        linear_speed *= max(0.0, min(speed_scale, 1.0))
        print(
            f"🎛️ [Controller] input mode={plan.mode!r} done={plan.done} "
            f"waypoints={plan.waypoints} linear_speed={linear_speed:.2f} "
            f"angular_speed={angular_speed:.2f} speed_scale={speed_scale:.2f}",
            flush=True,
        )

        if plan.mode in ["stop", "idle"]:
            print("🎛️ [Controller] decision=Stop reason=stop_or_idle", flush=True)
            return ControlCommand(linear_x=0.0, angular_z=0.0, discrete_action="Stop", topic=self.cmd_topic)

        if plan.done:
            print("🎛️ [Controller] decision=Pass reason=plan_done", flush=True)
            return ControlCommand(discrete_action="Pass", topic=self.cmd_topic)

        follows_safe_line = bool(getattr(plan, "metadata", {}) and plan.metadata.get("safe_line_x") is not None)

        if plan.mode == "approach_target" and not follows_safe_line:
            detection = self._selected_target_detection(plan, perception)
            turn_action = self._alignment_action(detection, observation)
            print(
                f"🎛️ [Controller] approach_target detection_box={getattr(detection, 'box', None)} "
                f"alignment_action={turn_action}",
                flush=True,
            )
        elif plan.mode == "approach_target":
            print(
                "🎛️ [Controller] approach_target follows safe_line "
                f"safe_line_x={plan.metadata.get('safe_line_x')} "
                f"steering_error={plan.metadata.get('steering_error')}",
                flush=True,
            )

        cmd_x, cmd_z, controller_metadata = self._pure_pursuit_command(
            plan,
            linear_speed=linear_speed,
            angular_speed=angular_speed,
        )
        action = self._action_name(plan, cmd_x, cmd_z)
        print(
            f"🎛️ [Controller] decision={action} linear_x={cmd_x:.2f} angular_z={cmd_z:.2f} "
            f"reason={plan.reason} controller={controller_metadata.get('controller')}",
            flush=True,
        )

        command_metadata = dict(getattr(plan, "metadata", {}) or {})
        command_metadata["reason"] = plan.reason
        command_metadata.update(controller_metadata)

        return ControlCommand(
            linear_x=cmd_x,
            angular_z=cmd_z,
            discrete_action=action,
            topic=self.cmd_topic,
            metadata=command_metadata,
        )

    def _alignment_action(self, detection, observation):
        if detection is None or detection.box is None or observation.rgb is None:
            return None
        width = observation.rgb.shape[1]
        x1, _, x2, _ = detection.box
        center_x = (x1 + x2) / 2.0
        print(
            f"🎯 [Controller] alignment width={width} center_x={center_x:.1f} "
            f"left_threshold={width * 0.4:.1f} right_threshold={width * 0.6:.1f}",
            flush=True,
        )
        if center_x < width * 0.4:
            return "RotateLeft"
        if center_x > width * 0.6:
            return "RotateRight"
        return None

    def _selected_target_detection(self, plan, perception):
        if not perception:
            return None
        target_track_id = plan.metadata.get("target_track_id") if getattr(plan, "metadata", None) else None
        target_class = plan.metadata.get("target_class") if getattr(plan, "metadata", None) else None
        target_box = plan.metadata.get("target_box") if getattr(plan, "metadata", None) else None

        for detection in perception.detections:
            if target_track_id is not None and detection.track_id == target_track_id:
                return detection
            if target_class and detection.class_name == target_class and detection.box == target_box:
                return detection
        if target_box is not None:
            return SimpleNamespace(box=target_box)
        return perception.detections[0] if perception.detections else None

    def _pure_pursuit_command(self, plan, linear_speed, angular_speed):
        if not plan.waypoints:
            return 0.0, 0.0, {"controller": "no_waypoint"}

        waypoint = plan.waypoints[0]
        target_heading = float(getattr(waypoint, "yaw", 0.0) or 0.0)
        lookahead = max(self.min_lookahead_m, abs(float(getattr(waypoint, "x", 0.0) or 0.0)))

        if getattr(waypoint, "x", 0.0) <= 0:
            angular = max(-angular_speed, min(angular_speed, target_heading))
            if abs(angular) < self.angular_deadband:
                angular = 0.0
            return 0.0, angular, {
                "controller": "rotate_heading",
                "target_heading": target_heading,
                "lookahead_m": lookahead,
            }

        heading = max(-1.1, min(1.1, target_heading))
        lateral_offset = math.tan(heading) * lookahead
        curvature = (2.0 * lateral_offset) / max(lookahead * lookahead, 1e-3)
        curvature = max(-self.max_curvature, min(self.max_curvature, curvature))
        angular = max(-angular_speed, min(angular_speed, float(linear_speed) * curvature))
        if abs(angular) < self.angular_deadband:
            angular = 0.0
        return float(linear_speed), angular, {
            "controller": "pure_pursuit",
            "target_heading": round(float(target_heading), 4),
            "lookahead_m": round(float(lookahead), 4),
            "curvature": round(float(curvature), 4),
            "lateral_offset_m": round(float(lateral_offset), 4),
        }

    def _action_name(self, plan, linear_x, angular_z):
        if plan.mode == "avoid_obstacle" and linear_x > 0:
            return "CurveAvoid"
        if linear_x > 0:
            return "MoveAhead"
        if angular_z > self.angular_deadband:
            return "RotateLeft"
        if angular_z < -self.angular_deadband:
            return "RotateRight"
        return "Stop"
