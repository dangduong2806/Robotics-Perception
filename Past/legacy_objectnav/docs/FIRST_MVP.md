# Hoàn Thành First MVP — Robot Tự Hành AI2-THOR & YOLOv8

Tài liệu này ghi nhận việc hoàn thành phiên bản MVP đầu tiên (First MVP) của dự án, bao gồm các chức năng cốt lõi: kết nối giả lập 3D, nhận dạng vật thể bằng mô hình thị giác máy tính YOLOv8, và ra quyết định hành động tự động để tiếp cận mục tiêu trong không gian 3D.

---

## 🛠️ Các phần đã hoàn thành (Implemented Components)

Hệ thống MVP đã được triển khai hoàn chỉnh với các thành phần sau:
1. **Môi trường (Step 1 — Environment)**: Class `AI2ThorEnv` trong [ai2thor_env.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/src/env/ai2thor_env.py) chịu trách nhiệm khởi chạy, reset, điều phối hành động và lấy ảnh RGB/Depth từ trình mô phỏng 3D AI2-THOR.
2. **Nhận thức (Step 2 — Perception)**: Class `YoloDetector` trong [detector.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/src/perception/detector.py) sử dụng thư viện `ultralytics` để chạy mô hình YOLOv8 nhận diện vật thể từ ảnh camera của robot.
3. **Bộ não quyết định (Step 3 — Agent)**: Class `HeuristicBot` trong [heuristic_bot.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/src/agent/heuristic_bot.py) đưa ra quyết định hành động. Tích hợp logic bám theo mục tiêu (target seeking), tránh vật cản gần (obstacle avoidance bằng cách tính toán cự ly trên depth map) và tự động đảo hướng khi đụng tường để gỡ kẹt.
4. **Vòng lặp điều khiển (Step 4 — Pipeline)**: Class `PipelineRunner` trong [runner.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/src/pipeline/runner.py) điều phối vòng lặp khép kín, vẽ bounding box nhận diện và lưu ảnh debug kết hợp ảnh RGB và Depth.
5. **Điểm khởi chạy chính**: File [main.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/main.py) kết nối toàn bộ hệ thống, hỗ trợ nhận tham số dòng lệnh và quản lý giải phóng tài nguyên simulator an toàn qua khối lệnh `try-finally`.

---

## 跑 Hướng dẫn Cài đặt & Chạy Thử nghiệm

### 1. Cài đặt các thư viện cần thiết (Pip Requirements)
Để có thể chạy môi trường mô phỏng 3D và mô hình nhận diện YOLOv8, vui lòng cài đặt các gói thư viện sau:
```bash
pip install ai2thor pyyaml numpy ultralytics opencv-python
```

### 2. Cấu hình môi trường & mô hình
Đảm bảo bạn đã có các file cấu hình tương ứng trong thư mục `configs/` trước khi chạy:
- Cấu hình giả lập: [configs/default_env.yaml](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/configs/default_env.yaml)
- Cấu hình YOLO: [configs/yolo_config.yaml](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/configs/yolo_config.yaml)

### 3. Lệnh chạy thử nghiệm
Bạn có thể chạy thử nghiệm trực tiếp chương trình để robot tự hành tìm kiếm vật thể đích (ví dụ: cái cốc — `Cup`) trong tối đa 30 bước bằng lệnh:
```bash
python main.py --target Cup --max-steps 30
```

> [!NOTE]
> * Trong lần đầu tiên chạy, trình giả lập AI2-THOR sẽ tự động tải xuống tài nguyên môi trường 3D (khoảng 700MB+) và YOLOv8 sẽ tự động tải trọng số mô hình `yolov8n.pt`. Quá trình tải xuống này có thể mất một vài phút tùy thuộc vào tốc độ mạng của bạn.
> * Các hình ảnh debug biểu diễn góc nhìn và độ sâu của robot trong từng bước di chuyển sẽ được lưu tự động tại thư mục `data/test_images/` dưới dạng file ghép ảnh RGB và Depth.
