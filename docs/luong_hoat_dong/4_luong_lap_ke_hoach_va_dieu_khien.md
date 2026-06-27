# Luồng Lập Kế Hoạch & Điều Khiển (Planning & Navigation Flow)

Tài liệu này giải thích cách hệ thống ra quyết định di chuyển dựa trên kết quả nhận diện của VLM (Hoặc bất kỳ AI nhận diện nào khác) và cách biến quyết định đó thành tốc độ quay của bánh xe.

## 1. Sơ đồ luồng hoạt động (Sequence Diagram)

```mermaid
sequenceDiagram
    participant Main as Vòng lặp AI
    participant Perception as Dữ liệu Nhận diện
    participant Planner as SemanticGraphPlanner
    participant Controller as GroundPathController
    participant Bridge as ROS2 Bridge

    Main->>Planner: Đưa thông tin (Detections, Obstacles, Target)
    
    alt Tìm thấy Mục tiêu (Có Bounding Box)
        Planner->>Planner: Tính độ lệch tâm (Offset)
        Planner->>Planner: Sinh góc bẻ lái (Yaw)
        Planner-->>Main: Plan: approach_target (x=1.0, yaw=...)
    else Có vật cản phía trước (Obstacle)
        Planner-->>Main: Plan: avoid_obstacle (yaw=45 độ)
    else Không thấy gì cả (explore)
        Planner->>Planner: Đặt lệnh xoay vòng
        Planner-->>Main: Plan: explore (x=0, yaw=0.8)
    end
    
    Main->>Controller: Đưa Plan vào Controller
    
    alt Đang Explore
        Controller->>Controller: Lấy Yaw từ Planner -> angular_z
        Controller->>Controller: Đặt linear_x = 0
    else Đang Approach
        Controller->>Controller: Lấy Yaw từ Planner -> angular_z
        Controller->>Controller: Đặt linear_x = tốc độ thiết lập (1.5)
    end
    
    Controller-->>Main: Trả về ControlCommand (Twist)
    Main->>Bridge: Thực thi Twist
```

## 2. Chi tiết theo File và Code

### 2.1. File `src/planning/semantic_graph_planner.py`
Nhiệm vụ của `SemanticGraphPlanner` (Bộ lập kế hoạch) là suy nghĩ chiến thuật di chuyển (Quyết định hướng đi và Tọa độ mục tiêu). Hệ thống hiện tại đang triển khai một Facade đơn giản (kế hoạch tầm gần).
- **Nhận đầu vào:** Nó nhận danh sách các hộp (Bounding Box) từ `VlmDetector`.
- **Nếu thấy giường:** 
  - Nó kiểm tra xem giường ở bên trái hay bên phải màn hình. Tâm màn hình là `1280 / 2 = 640`.
  - Công thức bẻ lái: Lấy tâm màn hình trừ đi tâm giường để ra độ lệch (`offset`). Quy đổi độ lệch này ra góc Yaw (tối đa 0.5 radian).
  - Trả về `Plan(mode="approach_target")` kèm tọa độ Waypoint ảo chứa góc Yaw này.
  - Nếu kích thước giường quá to (width > 600px), nó hiểu là đã tiến sát tới giường, trả về `done=True`.
- **Nếu không thấy giường (Khám phá):**
  - Trả về `Plan(mode="explore")` với tọa độ `yaw=0.8` (Xoay tại chỗ) để dò tìm xung quanh.

### 2.2. File `src/navigation/ground_controller.py`
Nhiệm vụ của `GroundPathController` (Bộ điều khiển mặt đất) là chuyển đổi chiến thuật của Planner thành thông số vật lý (Vận tốc thẳng `linear_x` và Vận tốc góc `angular_z`) cho bánh xe.
- Nó được thiết lập tốc độ tối đa mặc định (`linear_speed = 1.5`, `angular_speed = 1.0`).
- Dựa vào `plan.mode`, nó bóc tách các giá trị `yaw` (góc) từ `plan.waypoints` ra để gán cho `angular_z`.
- Nó trả về một Object `ControlCommand` chứa đúng cấu trúc của lệnh ROS2 Twist. Object này sau đó sẽ được đẩy xuống `ros2_hospital_bridge.py` để gửi thẳng xuống Motor của Robot.

## 3. Khả năng mở rộng
- Nếu sau này xe chạy trên nền tảng 3D thực tế (như gập ghềnh, tránh vật cản chủ động bằng nắp Lidar), bạn chỉ cần thay `SemanticGraphPlanner` bằng một thuật toán SLAM phức tạp hơn (Như GBPlanner hay Nav2), toàn bộ phần trên của AI vẫn hoạt động mà không cần sửa code giao tiếp.
