# Luồng Giao Tiếp Môi Trường & ROS2 (Environment & ROS2 Bridge Flow)

Tài liệu này giải thích cách đoạn code Python trí tuệ nhân tạo có thể "nói chuyện" và ra lệnh cho thế giới vật lý mô phỏng (Gazebo) thông qua chuẩn giao tiếp ROS2.

## 1. Sơ đồ luồng hoạt động (Sequence Diagram)

```mermaid
sequenceDiagram
    participant AI as Vòng Lặp AI (Python)
    participant Env as RosnavHospitalEnv
    participant Bridge as Ros2HospitalBridge
    participant Thread as Background Thread
    participant ROS2 as ROS2 Middleware
    participant Gazebo as Mô phỏng Gazebo

    %% Giai đoạn Khởi tạo
    AI->>Env: Khởi tạo
    Env->>Bridge: `__init__()`
    Bridge->>Bridge: Tạo ROS2 Node (`c2_hospital_env`)
    Bridge->>ROS2: Mở Subscriber (Lắng nghe `/smb_arl/cam/rgb`, Odom)
    Bridge->>ROS2: Mở Publisher (Nói vào `/smb_arl/cmd/vel`)
    Bridge->>Thread: Khởi động luồng chạy ngầm (`executor.spin()`)
    
    %% Giai đoạn Chạy (Background)
    loop Liên tục (Trong luồng ngầm)
        Gazebo-->>ROS2: Render ảnh mới & Tính toán bánh xe
        ROS2-->>Bridge: Bắn Callback (`rgb_callback`, `odom_callback`)
        Bridge->>Bridge: Lưu ảnh mới nhất vào bộ đệm (cv_bridge)
    end
    
    %% Giai đoạn Lấy dữ liệu (Observe)
    AI->>Env: `observe()`
    Env->>Bridge: `get_latest_observation()`
    Bridge-->>Env: Trả về Ảnh và Tọa độ mới nhất
    Env-->>AI: Trả về Object `Observation`
    
    %% Giai đoạn Thực thi (Execute)
    AI->>Env: `execute(command)`
    Env->>Bridge: `execute(command)`
    Bridge->>ROS2: Publish lệnh `Twist` (Vận tốc) vào Topic `cmd_vel`
    ROS2->>Gazebo: Đẩy lệnh vào Plugin Động Cơ
    Gazebo->>Gazebo: Cập nhật vị trí bánh xe (Robot lăn bánh)
```

## 2. Chi tiết theo File và Code

### 2.1. File `src/env/rosnav_hospital_env.py`
Đây là lớp vỏ (Wrapper) tuân thủ tiêu chuẩn của OpenAI Gym/PettingZoo. AI không cần biết ROS2 là gì, nó chỉ gọi `observe()` để lấy dữ liệu cảm biến và `execute()` để đẩy lệnh vận tốc. File này chứa danh sách các vật thể (Obstacles, Beds) và định nghĩa các giao thức (Contract). Nó sẽ ủy quyền lại toàn bộ công việc thực tế cho `Ros2HospitalBridge`.

### 2.2. File `src/env/ros2_hospital_bridge.py`
Đây là Trạm Cầu Nối (Bridge) giữa thế giới Code Thuần và thế giới ROS2.
- **Khởi tạo (Init):** Khai báo node ROS2 `c2_hospital_env`, tạo các Subscriptions để hứng ảnh `RGB` (từ `/smb_arl/cam/rgb`) và `Odometry` (vị trí tọa độ của xe).
- **cv_bridge:** Ảnh từ Gazebo đi qua ROS2 dưới định dạng mảng Byte (`sensor_msgs/msg/Image`). Bridge này xài `cv_bridge` dịch nó ra dạng Ma trận Numpy đa chiều để Python (và OpenCV/VLM) đọc được.
- **Luồng chạy ngầm (Threading & Executor):** 
  - ROS2 yêu cầu một vòng lặp gọi là `spin()` để liên tục hứng và xử lý dữ liệu truyền tới.
  - Tuy nhiên vòng lặp AI chính cũng là một vòng lặp đồng bộ chặn tiến trình (Blocking Loop).
  - Để giải quyết, `Ros2HospitalBridge` bọc hàm `executor.spin()` vào trong một luồng riêng (`threading.Thread`). Luồng này chạy ẩn phía sau, liên tục cập nhật biến ảnh `self.rgb_image` mỗi khi có khung hình mới. Lúc AI gọi `observe()`, nó chỉ cần tóm lấy cái ảnh mới nhất đang nằm trong biến đó.
- **Publish:** Hàm `execute(command)` chuyển tham số `linear_x`, `angular_z` thành một gói tin `Twist` chuẩn ROS và ném vào Topic `cmd_vel`. Gazebo Plugin nhận được sẽ tự động quay bánh xe theo vận tốc đó.
