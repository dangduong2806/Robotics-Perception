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
        sleep_s=0.5,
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
        print("🏁 Khởi động workflow tự hành theo workflow.md")
        print(f"🌐 Environment backend: {status.backend} ({status.name})")
        print(f"🤖 Robot namespace: {status.robot_namespace}")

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
                    print(f"📥 [Mission Queue] Nhận nhiệm vụ mới: {new_mission}")
                    self.mission = new_mission
                    # Đồng bộ mục tiêu và trạng thái sang RobotState để API đọc
                    shared_robot_state.goal = new_mission.get("target")
                    shared_robot_state.status = new_mission.get("mode", "EXPLORE").upper()

                print(f"\n--- Workflow step {step_count + 1} ---")

                if observation.rgb is None and status.backend != "ai2thor":
                    print("ℹ️ Chưa có RGB live từ ROS adapter; runner chỉ kiểm tra contract module.")

                perception_output = self.perception.process(
                    observation,
                    target_name=self.mission.get("target"),
                    question=self.mission.get("question"),
                )
                print(
                    "👁️ Perception: "
                    f"{len(perception_output.detections)} detections, "
                    f"obstacle_map={perception_output.obstacle_map}"
                )

                plan = self.planner.plan(observation, perception_output, self.mission)
                print(f"🧭 Planning: mode={plan.mode}, reason={plan.reason}")
                
                # Cập nhật trạng thái lập kế hoạch vào RobotState
                shared_robot_state.status = plan.mode.upper()

                command = self.controller.compute(plan, observation, perception_output)
                print(
                    "🎛️ Control: "
                    f"linear.x={command.linear_x:.2f}, "
                    f"angular.z={command.angular_z:.2f}, "
                    f"action={command.discrete_action}"
                )

                self._save_debug_media(observation, perception_output, step_count, video_writer_ref := [video_writer])
                video_writer = video_writer_ref[0]

                if plan.done or command.discrete_action == "Pass":
                    print("🛑 Mission done. Transitioning to STOP/IDLE state.")
                    self.mission = {"mode": "stop", "target": None}
                    shared_robot_state.goal = None
                    shared_robot_state.status = "STOP"
                    plan = self.planner.plan(observation, perception_output, self.mission)
                    command = self.controller.compute(plan, observation, perception_output)

                result = self.env.execute(command)
                last_success = result.success
                self._print_execution_info(result.info)
                if not last_success:
                    print("⚠️ Execution reported failure; next cycle will replan from newest observation.")
                observation = result.observation or self.env.observe()
                self._print_odom("📍 Odom after execute", observation)
                step_count += 1
                time.sleep(self.sleep_s)
        finally:
            if video_writer is not None:
                video_writer.release()
                print("🎥 Đã lưu video simulator thành công!")
            # Khi kết thúc, đưa robot về trạng thái STOP
            from src.core import shared_robot_state
            shared_robot_state.status = "STOP"

        print(f"🎉 Hoàn thành workflow sau {step_count} bước!")

    def _print_odom(self, label, observation):
        odom = getattr(observation, "odom", None)
        if odom is None:
            print(f"{label}: unavailable")
            return
        print(f"{label}: x={odom.x:.3f}, y={odom.y:.3f}, yaw={odom.yaw:.3f}")

    def _print_execution_info(self, info):
        if not info:
            return
        if info.get("ros2_live"):
            print(
                "🚀 ROS2 execute: "
                f"published={info.get('published_messages')} "
                f"topic={info.get('cmd_vel_topic')} "
                f"duration={info.get('command_duration_s')}s"
            )

    def _save_debug_media(self, observation, perception_output, step_count, video_writer_ref):
        if observation.rgb is None:
            return

        from src.utils.visualizer import combine_rgb_depth, draw_detections, save_frame

        detections = [
            {
                "box": detection.box,
                "confidence": detection.confidence,
                "class_name": detection.class_name,
            }
            for detection in perception_output.detections
        ]
        bgr_frame = draw_detections(observation.rgb, detections)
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
