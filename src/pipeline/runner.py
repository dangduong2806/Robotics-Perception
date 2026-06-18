import os
import time
from src.perception.base_detector import BaseDetector
from src.utils.visualizer import draw_detections, combine_rgb_depth, save_frame

class PipelineRunner:
    """
    Main orchestrator that connects Env -> Perception -> Agent in a loop.
    Extracts frames, performs detection, queries the agent for actions,
    and runs visualization + saving steps.
    """
    def __init__(self, env, detector: BaseDetector, agent, max_steps=30, output_dir="data/test_images"):
        self.env = env
        self.detector = detector
        self.agent = agent
        self.max_steps = max_steps
        self.output_dir = output_dir
        
        # Ensure output directory exists
        os.makedirs(self.output_dir, exist_ok=True)
        
    def run(self):
        import cv2
        print("🏁 Khởi động vòng lặp Pipeline chính (Env -> Detector -> Agent)...")
        event = self.env.reset()
        
        step_count = 0
        last_action_success = True
        video_writer = None
        
        try:
            while step_count < self.max_steps:
                print(f"\n--- Bước {step_count + 1} ---")
                
                # 1. Trích xuất quan sát từ simulator
                rgb_frame = self.env.get_image()
                depth_frame = self.env.get_depth()
                
                if rgb_frame is None:
                    print("⚠️ Không lấy được ảnh RGB từ simulator.")
                    break
                    
                # 2. Perception: Nhận diện vật thể
                target_name = getattr(self.agent, "target_object", None)
                bounding_box, confidence = self.detector.detect(rgb_frame, target_name)
                
                # Convert to detections list for backward compatibility with Agent and visualizer
                detections = []
                if bounding_box is not None:
                    detections.append({
                        "box": bounding_box,
                        "confidence": confidence,
                        "class_name": target_name or "target"
                    })
                
                # 3. Decision: Agent đưa ra hành động tiếp theo
                action = self.agent.act(rgb_frame, depth_frame, detections, last_action_success)
                print(f"🤖 Hành động được chọn: {action}")
                
                # 4. Visualization & Logging
                # Vẽ bounding box lên ảnh RGB
                bgr_frame = draw_detections(rgb_frame, detections)
                # Ghép ảnh RGB và Depth
                combined_frame = combine_rgb_depth(bgr_frame, depth_frame)
                
                # Lưu ảnh
                output_path = os.path.join(self.output_dir, f"step_{step_count + 1:03d}.png")
                save_frame(combined_frame, output_path)
                print(f"📸 Đã lưu ảnh debug: {output_path}")
                
                # Ghi frame vào video
                if video_writer is None:
                    video_path = os.path.join(self.output_dir, "episode.mp4")
                    height, width = combined_frame.shape[:2]
                    # Tốc độ 2 FPS khớp với sleep 0.5s
                    video_writer = cv2.VideoWriter(
                        video_path,
                        cv2.VideoWriter_fourcc(*'mp4v'),
                        2,
                        (width, height)
                    )
                    print(f"🎥 Khởi tạo ghi video tại: {video_path}")
                
                video_writer.write(combined_frame)
                
                # Nếu Agent chọn lệnh Pass (Đã đến mục tiêu hoặc hoàn thành)
                if action == "Pass":
                    print("🛑 Robot quyết định dừng lại.")
                    break
                    
                # 5. Thực thi hành động vào AI2-THOR
                # event = self.env.step(action=action)
                event = self.env.step(action)
                last_action_success = event.metadata["lastActionSuccess"]
                
                step_count += 1
                time.sleep(0.5)  # Giãn cách nhẹ để simulator phản hồi và dễ đọc log
        finally:
            if video_writer is not None:
                video_writer.release()
                print("🎥 Đã lưu video simulator thành công!")
            
        print(f"🎉 Hoàn thành quy trình tự hành sau {step_count} bước!")
