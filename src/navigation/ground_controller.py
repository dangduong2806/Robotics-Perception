from src.core import ControlCommand


class GroundPathController:
    """Converts planner output into ground robot velocity commands."""

    def __init__(self, cmd_topic="/smb_arl/cmd/vel", linear_speed=1.5, angular_speed=1.0):
        self.cmd_topic = cmd_topic
        self.linear_speed = float(linear_speed)
        self.angular_speed = float(angular_speed)

    def compute(self, plan, observation, perception=None):
        from src.core import shared_robot_state
        linear_speed = shared_robot_state.max_linear_speed
        angular_speed = shared_robot_state.max_angular_speed

        if plan.mode in ["stop", "idle"]:
            return ControlCommand(linear_x=0.0, angular_z=0.0, discrete_action="Stop", topic=self.cmd_topic)

        if plan.done:
            return ControlCommand(discrete_action="Pass", topic=self.cmd_topic)

        if plan.mode == "avoid_obstacle":
            return ControlCommand(
                linear_x=0.0,
                angular_z=angular_speed,
                discrete_action="RotateLeft",
                topic=self.cmd_topic,
                metadata={"reason": plan.reason},
            )

        if plan.mode == "approach_target":
            detection = perception.detections[0] if perception and perception.detections else None
            turn_action = self._alignment_action(detection, observation)
            if turn_action:
                angular = angular_speed if turn_action == "RotateLeft" else -angular_speed
                return ControlCommand(
                    linear_x=0.0,
                    angular_z=angular,
                    discrete_action=turn_action,
                    topic=self.cmd_topic,
                    metadata={"reason": "align_target"},
                )

        # Use planner's target waypoint if available
        cmd_x = linear_speed if plan.waypoints and plan.waypoints[0].x > 0 else 0.0
        cmd_z = plan.waypoints[0].yaw if plan.waypoints else 0.0

        return ControlCommand(
            linear_x=cmd_x,
            angular_z=cmd_z,
            discrete_action="MoveAhead" if cmd_x > 0 else "RotateLeft",
            topic=self.cmd_topic,
            metadata={"reason": plan.reason},
        )

    def _alignment_action(self, detection, observation):
        if detection is None or detection.box is None or observation.rgb is None:
            return None
        width = observation.rgb.shape[1]
        x1, _, x2, _ = detection.box
        center_x = (x1 + x2) / 2.0
        if center_x < width * 0.4:
            return "RotateLeft"
        if center_x > width * 0.6:
            return "RotateRight"
        return None
