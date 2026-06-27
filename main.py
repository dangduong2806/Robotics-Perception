import argparse
import sys
from src.env import create_environment, load_env_config
from src.navigation import GroundPathController
from src.perception import GeometricSemanticPerception
from src.pipeline import AutonomyWorkflowRunner
from src.planning import SemanticGraphPlanner

def main():
    parser = argparse.ArgumentParser(description="Chạy workflow tự hành modular theo workflow.md.")
    parser.add_argument(
        "--env-config", 
        type=str, 
        default="configs/default_env.yaml",
        help="Đường dẫn đến file cấu hình môi trường (AI2-THOR hoặc rosnav_hospital)."
    )
    parser.add_argument(
        "--yolo-config", 
        type=str, 
        default="configs/yolo_config.yaml",
        help="Đường dẫn đến file cấu hình mô hình YOLO."
    )
    parser.add_argument(
        "--vlm-config", 
        type=str, 
        default="configs/vlm_config.yaml",
        help="Đường dẫn đến file cấu hình mô hình VLM."
    )
    parser.add_argument(
        "--detector", 
        type=str, 
        default="yolo",
        choices=["yolo", "vlm", "none"],
        help="Chọn mô hình detector nhận diện ('yolo', 'vlm' hoặc 'none')."
    )
    parser.add_argument(
        "--target", 
        type=str, 
        default=None,
        help="Tên vật thể mục tiêu robot cần tiếp cận (ví dụ: cup, apple, bowl, vase)."
    )
    parser.add_argument(
        "--mission-mode",
        type=str,
        default="explore",
        choices=["explore", "inspect", "navigate"],
        help="Chế độ nhiệm vụ cho planner."
    )
    parser.add_argument(
        "--question",
        type=str,
        default=None,
        help="Câu hỏi VQA/semantic reasoning nếu dùng module VLM."
    )
    parser.add_argument(
        "--max-steps", 
        type=int, 
        default=30,
        help="Số bước tự hành tối đa."
    )
    parser.add_argument(
        "--output-dir", 
        type=str, 
        default="data/test_images",
        help="Thư mục lưu ảnh visualizer từng bước."
    )
    
    args = parser.parse_args()
    
    # Khởi tạo các thành phần
    env = None
    try:
        env_config = load_env_config(args.env_config)
        env = create_environment(env_config)
        
        if args.detector == "none":
            detector = None
        elif args.detector == "vlm":
            from src.perception import VlmDetector

            detector = VlmDetector(args.vlm_config)
        else:
            from src.perception import YoloDetector

            detector = YoloDetector(args.yolo_config)
        
        semantic_costs = env.semantic_costs() if hasattr(env, "semantic_costs") else None
        perception = GeometricSemanticPerception(detector=detector, semantic_costs=semantic_costs)
        planner = SemanticGraphPlanner()
        cmd_topic = env.status().topics.get("cmd_vel", "/smb_arl/cmd/vel")
        controller = GroundPathController(cmd_topic=cmd_topic)
        
        runner = AutonomyWorkflowRunner(
            env=env,
            perception=perception,
            planner=planner,
            controller=controller,
            mission={
                "target": args.target,
                "mode": args.mission_mode,
                "question": args.question,
            },
            max_steps=args.max_steps,
            output_dir=args.output_dir
        )
        
        # Start Web Dashboard background thread
        from src.backend.api import start_dashboard
        start_dashboard(runner, port=8080)
        
        runner.run()
        
    except Exception as e:
        print(f"❌ Đã xảy ra lỗi trong quá trình thực thi: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
    finally:
        # Đảm bảo tắt controller để giải phóng tài nguyên simulator
        if env is not None:
            print("🔌 Đang tắt kết nối simulator...")
            env.close()
            print("✅ Đã tắt simulator thành công.")

if __name__ == "__main__":
    main()
