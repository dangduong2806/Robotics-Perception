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
        target = mission.get("target")
        if target:
            for detection in perception.detections:
                if target.lower() in detection.class_name.lower():
                    if detection.distance_m is not None and detection.distance_m <= 1.2:
                        return Plan(done=True, mode="target_reached", reason="target_close_enough")

                    return Plan(
                        waypoints=[Pose2D(x=1.0, y=0.0, yaw=0.0)],
                        target_waypoint=Pose2D(x=1.0, y=0.0, yaw=0.0),
                        semantic_costs=self._semantic_costs(perception),
                        mode="approach_target",
                        reason="target_detected",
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
            waypoints=[Pose2D(x=1.0, y=0.0, yaw=0.0)],
            target_waypoint=Pose2D(x=1.0, y=0.0, yaw=0.0),
            semantic_costs=self._semantic_costs(perception),
            mode=mission.get("mode", "explore"),
            reason="explore_frontier",
        )

    def _semantic_costs(self, perception):
        return {obj.label: obj.cost for obj in perception.semantic_objects}
