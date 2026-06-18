import argparse
import sys
from src.env import AI2ThorEnv
from src.perception import YoloDetector, VlmDetector
from src.agent import HeuristicBot
from src.pipeline import PipelineRunner

def main():
    parser = argparse.ArgumentParser(description="Chạy quy trình tự hành AI2-THOR với YOLO hoặc VLM và Heuristic Bot.")
    parser.add_argument(
        "--env-config", 
        type=str, 
        default="configs/default_env.yaml",
        help="Đường dẫn đến file cấu hình môi trường AI2-THOR."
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
        choices=["yolo", "vlm"],
        help="Chọn mô hình detector nhận diện ('yolo' hoặc 'vlm')."
    )
    parser.add_argument(
        "--target", 
        type=str, 
        default=None,
        help="Tên vật thể mục tiêu robot cần tiếp cận (ví dụ: cup, apple, bowl, vase)."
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
        env = AI2ThorEnv(args.env_config)
        
        if args.detector == "vlm":
            detector = VlmDetector(args.vlm_config)
        else:
            detector = YoloDetector(args.yolo_config)
        
        # Lấy chiều rộng ảnh từ cấu hình môi trường để cấu hình cho Bot căn giữa
        image_width = env.config.get("width", 300)
        agent = HeuristicBot(target_object=args.target, image_width=image_width)
        
        # Khởi tạo và chạy pipeline
        runner = PipelineRunner(
            env=env,
            detector=detector,
            agent=agent,
            max_steps=args.max_steps,
            output_dir=args.output_dir
        )
        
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
