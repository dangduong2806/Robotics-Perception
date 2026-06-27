# Luồng Vòng Lặp Chính (Main Event Loop Flow)

Tài liệu này mô tả cách hệ thống được khởi tạo và vòng lặp hoạt động chính của Robot từ file gốc `main.py` đến khi kết thúc.

## 1. Sơ đồ luồng hoạt động (Sequence Diagram)

```mermaid
sequenceDiagram
    participant OS as Hệ Điều Hành
    participant Main as main.py
    participant Env as RosnavHospitalEnv
    participant Percep as SemanticPerception
    participant Planner as SemanticGraphPlanner
    participant Controller as GroundPathController
    participant Workflow as AutonomyWorkflow

    OS->>Main: Chạy lệnh `python3 main.py ...`
    Main->>Main: Phân tích tham số (Argparse)
    Main->>Env: Khởi tạo Môi trường (ROS2 Bridge)
    Main->>Percep: Khởi tạo Nhận diện (VLM/None)
    Main->>Planner: Khởi tạo Lập kế hoạch
    Main->>Controller: Khởi tạo Điều khiển tốc độ
    Main->>Workflow: Bơm tất cả vào Workflow
    
    loop Mỗi bước (Step)
        Workflow->>Env: `observe()` (Lấy ảnh RGB, Odom)
        Workflow->>Percep: `process(observation)` (Nhận diện vật thể)
        Workflow->>Planner: `plan(observation, perception, mission)`
        Workflow->>Controller: `compute(plan)` (Tính toán Twist)
        Workflow->>Env: `execute(command)` (Đẩy lệnh xuống ROS2)
    end
    
    Workflow->>Main: Hoàn thành (hoặc bị ngắt)
    Main->>Env: `close()` (Dọn dẹp Node, tắt luồng)
```

## 2. Chi tiết theo File và Code

### 2.1. File `main.py`
Đây là điểm bắt đầu (Entry point) của chương trình.
- **Argparse:** Đọc các tham số truyền vào từ Terminal (như `--detector vlm`, `--target bed`, `--max-steps 20`).
- **Khởi tạo các Thành phần (Components):** Nó đóng vai trò như một "nhà máy lắp ráp" (Dependency Injection). Thay vì các lớp tự gọi nhau, `main.py` sẽ khởi tạo từng phần (Môi trường, Nhận diện, Kế hoạch, Điều khiển) độc lập rồi lắp chúng vào chung một `AutonomyWorkflow`.
- Bắt đầu chạy vòng lặp bằng `runner.run()`.

### 2.2. File `src/pipeline/autonomy_workflow.py`
Lớp `AutonomyWorkflow` đóng vai trò là "Nhạc trưởng" (Orchestrator).
- Vòng lặp `for step in range(self.max_steps)` mô phỏng từng nhịp đập (tick) của hệ thống tự hành.
- Tại mỗi nhịp, nó gọi theo đúng thứ tự logic AI cổ điển:
  1. **Sense (Cảm nhận):** Gọi `env.observe()` lấy dữ liệu cảm biến mới nhất.
  2. **Perceive (Nhận thức):** Gọi `perception.process()` để hiểu bức ảnh có chứa mục tiêu hay không.
  3. **Plan (Lập kế hoạch):** Gọi `planner.plan()` để ra quyết định (Quay trái, đi thẳng, dừng lại).
  4. **Act (Hành động):** Gọi `controller.compute()` để chuyển quyết định thành thông số Vận tốc (v), Góc quay (w). Gọi `env.execute()` để gửi lệnh đó xuống động cơ.
- Cuối cùng, nó lưu lại ảnh Debug và trạng thái hệ thống.

## 3. Tầm quan trọng
Cách chia tách này (Decoupling) giúp hệ thống cực kỳ dễ nâng cấp. Nếu bạn muốn đổi từ xe bánh lốp sang Drone, bạn chỉ cần thay `GroundPathController` thành `DroneController`. Nếu bạn muốn đổi mô hình AI nhận diện, chỉ cần viết một lớp mới thay thế `VlmDetector` mà không cần sửa dòng code nào trong `AutonomyWorkflow`.
