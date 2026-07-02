import os
import time


class AutonomyWorkflowRunner:
    """
    workflow.md orchestrator:
    Environment -> ROS contract -> Perception -> Planning -> Navigation/Control -> Execution.
    """

    def __init__(
        self,
        env,
        perception,
        planner,
        controller,
        mission=None,
        max_steps=30,
        output_dir="data/test_images",
        sleep_s=0.05,
    ):
        self.env = env
        self.perception = perception
        self.planner = planner
        self.controller = controller
        self.mission = mission or {}
        self.max_steps = int(max_steps)
        self.output_dir = output_dir
        self.sleep_s = float(sleep_s)
        os.makedirs(self.output_dir, exist_ok=True)

    def run(self):
        status = self.env.status()
        print("🏁 Khởi động workflow tự hành theo workflow.md", flush=True)
        print(f"🌐 Environment backend: {status.backend} ({status.name})", flush=True)
        print(f"🤖 Robot namespace: {status.robot_namespace}", flush=True)

        observation = self.env.reset()
        self._print_odom("📍 Initial odom", observation)
        last_success = True
        video_writer = None
        step_count = 0

        try:
            while step_count < self.max_steps:
                # Kiểm tra nhiệm vụ mới từ hàng đợi Mission Queue
                from src.core import shared_mission_manager, shared_robot_state
                new_mission = shared_mission_manager.get_next_mission()
                if new_mission is not None:
                    print(f"📥 [Runner] received new mission={new_mission}", flush=True)
                    self.mission = new_mission
                    # Đồng bộ mục tiêu và trạng thái sang RobotState để API đọc
                    shared_robot_state.goal = new_mission.get("target")
                    shared_robot_state.status = new_mission.get("mode", "EXPLORE").upper()

                print(
                    f"\n--- Workflow step {step_count + 1} mission={self.mission} ---",
                    flush=True,
                )
                self._print_observation_summary("🔎 Observation before perception", observation)

                if observation.rgb is None and status.backend != "ai2thor":
                    print("ℹ️ Chưa có RGB live từ ROS adapter; runner chỉ kiểm tra contract module.", flush=True)

                perception_output = self.perception.process(
                    observation,
                    target_name=self.mission.get("target"),
                    question=self.mission.get("question"),
                )
                print(
                    "👁️ Perception: "
                    f"{len(perception_output.detections)} detections, "
                    f"obstacle_map={perception_output.obstacle_map}"
                    ,
                    flush=True,
                )
                self._print_detection_summary(perception_output)
                self._publish_perception_state(observation, perception_output)

                plan = self.planner.plan(observation, perception_output, self.mission)
                print(
                    f"🧭 Planning: mode={plan.mode}, reason={plan.reason}, "
                    f"done={plan.done}, target_waypoint={plan.target_waypoint}, "
                    f"waypoints={plan.waypoints}",
                    flush=True,
                )
                self._publish_plan_state(plan)
                
                # Cập nhật trạng thái lập kế hoạch vào RobotState
                shared_robot_state.status = plan.mode.upper()

                command = self.controller.compute(plan, observation, perception_output)
                print(
                    "🎛️ Control: "
                    f"linear.x={command.linear_x:.2f}, "
                    f"angular.z={command.angular_z:.2f}, "
                    f"action={command.discrete_action}, "
                    f"topic={command.topic}, metadata={command.metadata}",
                    flush=True,
                )
                self._publish_command_state(command)

                self._save_debug_media(observation, perception_output, step_count, video_writer_ref := [video_writer])
                video_writer = video_writer_ref[0]

                if plan.done or command.discrete_action == "Pass":
                    print("🛑 Mission done. Transitioning to STOP/IDLE state.", flush=True)
                    self.mission = {"mode": "stop", "target": None}
                    shared_robot_state.goal = None
                    shared_robot_state.status = "STOP"
                    plan = self.planner.plan(observation, perception_output, self.mission)
                    self._publish_plan_state(plan)
                    command = self.controller.compute(plan, observation, perception_output)
                    self._publish_command_state(command)

                result = self.env.execute(command)
                last_success = result.success
                self._print_execution_info(result.info)
                if not last_success:
                    print("⚠️ Execution reported failure; next cycle will replan from newest observation.", flush=True)
                observation = result.observation or self.env.observe()
                self._print_odom("📍 Odom after execute", observation)
                step_count += 1
                time.sleep(self.sleep_s)
        finally:
            if video_writer is not None:
                video_writer.release()
                print("🎥 Đã lưu video simulator thành công!", flush=True)
            # Khi kết thúc, đưa robot về trạng thái STOP
            from src.core import shared_robot_state
            shared_robot_state.status = "STOP"

        print(f"🎉 Hoàn thành workflow sau {step_count} bước!", flush=True)

    def _print_observation_summary(self, label, observation):
        rgb_shape = getattr(observation.rgb, "shape", None)
        depth_shape = getattr(observation.depth, "shape", None)
        point_cloud = getattr(observation, "point_cloud", None)
        pc_count = len(point_cloud) if hasattr(point_cloud, "__len__") else None
        raw = getattr(observation, "raw", None)
        print(
            f"{label}: rgb_shape={rgb_shape}, depth_shape={depth_shape}, "
            f"point_cloud_count={pc_count}, raw={raw}",
            flush=True,
        )

    def _print_detection_summary(self, perception_output):
        if not perception_output.detections:
            print("👁️ Detection detail: none", flush=True)
            return
        for idx, detection in enumerate(perception_output.detections, start=1):
            print(
                f"👁️ Detection detail #{idx}: class={detection.class_name!r}, "
                f"confidence={detection.confidence:.3f}, distance_m={detection.distance_m}, "
                f"risk={detection.risk_level} score={detection.danger_score:.3f}, "
                f"zone={detection.distance_zone}, box={detection.box}, "
                f"position_3d={detection.position_3d}",
                flush=True,
            )

    def _publish_perception_state(self, observation, perception_output):
        from src.core import shared_robot_state

        shared_robot_state.latest_perception = self._perception_to_dict(perception_output)
        if observation.rgb is None:
            shared_robot_state.latest_annotated_rgb = None
            return

        from src.utils.visualizer import draw_safety_overlay
        import cv2

        bgr_frame = draw_safety_overlay(
            observation.rgb,
            perception_output.detections,
            perception_output.safety_map,
        )
        shared_robot_state.latest_annotated_rgb = cv2.cvtColor(bgr_frame, cv2.COLOR_BGR2RGB)

    def _publish_plan_state(self, plan):
        from src.core import shared_robot_state

        shared_robot_state.latest_plan = {
            "mode": plan.mode,
            "reason": plan.reason,
            "done": bool(plan.done),
            "target_waypoint": self._pose_to_dict(plan.target_waypoint),
            "waypoints": [self._pose_to_dict(waypoint) for waypoint in plan.waypoints],
            "metadata": dict(plan.metadata or {}),
        }

    def _publish_command_state(self, command):
        from src.core import shared_robot_state

        shared_robot_state.latest_command = {
            "linear_x": float(command.linear_x),
            "angular_z": float(command.angular_z),
            "discrete_action": command.discrete_action,
            "topic": command.topic,
            "metadata": dict(command.metadata or {}),
        }

    def _pose_to_dict(self, pose):
        if pose is None:
            return None
        return {
            "x": float(pose.x),
            "y": float(pose.y),
            "yaw": float(pose.yaw),
        }

    def _perception_to_dict(self, perception_output):
        return {
            "detections": [
                {
                    "class_name": d.class_name,
                    "box": d.box,
                    "confidence": d.confidence,
                    "distance_m": d.distance_m,
                    "track_id": d.track_id,
                    "speed_percent": d.speed_percent,
                    "azimuth_deg": d.azimuth_deg,
                    "clock_position": d.clock_position,
                    "distance_zone": d.distance_zone,
                    "distance_px": d.distance_px,
                    "is_approaching": d.is_approaching,
                    "will_collide": d.will_collide,
                    "danger_score": d.danger_score,
                    "risk_level": d.risk_level,
                    "metadata": d.metadata,
                }
                for d in perception_output.detections
            ],
            "obstacle_map": perception_output.obstacle_map,
            "safety_map": perception_output.safety_map,
        }

    def _print_odom(self, label, observation):
        odom = getattr(observation, "odom", None)
        if odom is None:
            print(f"{label}: unavailable", flush=True)
            return
        print(f"{label}: x={odom.x:.3f}, y={odom.y:.3f}, yaw={odom.yaw:.3f}", flush=True)

    def _print_execution_info(self, info):
        if not info:
            return
        if info.get("ros2_live"):
            print(
                "🚀 ROS2 execute: "
                f"published={info.get('published_messages')} "
                f"topic={info.get('cmd_vel_topic')} "
                f"duration={info.get('command_duration_s')}s "
                f"target=({info.get('target_linear_x')}, {info.get('target_angular_z')}) "
                f"smoothed=({info.get('linear_x')}, {info.get('angular_z')}) "
                f"smoother={info.get('velocity_smoother')}"
                ,
                flush=True,
            )

    def _save_debug_media(self, observation, perception_output, step_count, video_writer_ref):
        if observation.rgb is None:
            return

        from src.utils.visualizer import combine_rgb_depth, draw_safety_overlay, save_frame

        bgr_frame = draw_safety_overlay(
            observation.rgb,
            perception_output.detections,
            perception_output.safety_map,
        )
        combined_frame = combine_rgb_depth(bgr_frame, observation.depth)

        output_path = os.path.join(self.output_dir, f"step_{step_count + 1:03d}.png")
        save_frame(combined_frame, output_path)
        print(f"📸 Đã lưu ảnh debug: {output_path}")

        if video_writer_ref[0] is None:
            import cv2

            video_path = os.path.join(self.output_dir, "episode.mp4")
            height, width = combined_frame.shape[:2]
            video_writer_ref[0] = cv2.VideoWriter(
                video_path,
                cv2.VideoWriter_fourcc(*"mp4v"),
                2,
                (width, height),
            )
            print(f"🎥 Khởi tạo ghi video tại: {video_path}")

        video_writer_ref[0].write(combined_frame)
