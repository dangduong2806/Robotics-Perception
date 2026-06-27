# Luồng Khởi Tạo Mô Phỏng & Docker (Simulation & Bringup Flow)

Tài liệu này giải thích cơ chế "khởi động" toàn bộ hệ thống từ con số 0. Từ lúc bạn gõ lệnh `docker compose` cho đến khi xuất hiện Robot trong thế giới ảo Gazebo.

## 1. Sơ đồ luồng hoạt động (Sequence Diagram)

```mermaid
sequenceDiagram
    participant User as Người dùng
    participant Docker as Docker Compose
    participant ROS2 as ROS2 Launch System
    participant Gazebo as Gazebo Sim
    participant Robot as UGV Model (smb_arl)

    User->>Docker: Chạy lệnh `docker compose up ...`
    Docker->>Docker: Build/Nạp Image Ubuntu + ROS2 Humble
    Docker->>ROS2: Chạy lệnh `ros2 launch ugv_sim.launch.xml`
    ROS2->>Gazebo: `ros_gz_sim` nạp bản đồ (`hospital.sdf`)
    Gazebo->>Gazebo: Tải vật thể, ánh sáng, vật lý (30-50 giây)
    
    ROS2->>ROS2: Gọi file `ugv_topics.launch.xml`
    ROS2->>ROS2: Khởi tạo các Node Bridge (Topic Ảnh, Vận tốc)
    
    ROS2->>Robot: Đợi `sleep 50` giây chờ Gazebo tải xong map
    ROS2->>Gazebo: Gửi lệnh `ros_gz_sim create` 
    Gazebo->>Robot: Sinh ra Robot tại Tọa độ Y=15, Yaw=-90 độ
    Robot-->>Gazebo: Báo cáo đã xuất hiện
    Robot-->>ROS2: Gửi dữ liệu Camera, Odom qua Bridge
```

## 2. Chi tiết theo File và Code

### 2.1. File `docker-compose.ugv_sim.yml` & `docker-compose.c2-live.yml`
Đây là tệp tin cấu hình Container ảo hóa.
- Nó chỉ định Image gốc chứa ROS2 Humble và môi trường Linux.
- Nó Mount (Bọc) toàn bộ thư mục mã nguồn (`unified_autonomy_stack` và `C2-App-139`) từ máy thật của bạn vào ổ đĩa ảo `/workspace/src` của Docker. Bằng cách này, khi bạn sửa code ở máy thật, code trong Docker cũng cập nhật ngay lập tức mà không cần Build lại toàn bộ container.
- Cấu hình môi trường đồ họa (X11, Display) để đẩy cửa sổ hình ảnh từ Docker ra màn hình Desktop thật của bạn.

### 2.2. File `ugv_sim.launch.xml`
Đây là kịch bản khởi động (Launch script) của hệ thống ROS2.
- **Nạp Bản Đồ (World):** Nó thiết lập biến môi trường trỏ đến file `hospital.sdf`, gọi engine Gazebo (dùng `Ogre1` để chống văng lỗi GPU) và bắt đầu render cảnh vật. Bản đồ bệnh viện rất nặng, tốn nhiều thời gian tải.
- **Sinh Robot (Spawn):** Nó sử dụng nút `ros_gz_sim create` để thả con robot tên `smb_arl` (file `model.sdf` của robot) vào một tọa độ xác định. Đoạn code `sleep 50` được gài vào đây để hệ thống ngủ 50 giây, chừa đủ thời gian cho Gazebo dựng xong các bức tường và giường bệnh trước khi thả robot xuống. Nếu thả sớm quá, robot có thể rơi xuyên lòng đất do thế giới chưa tải xong va chạm vật lý (Collision).

### 2.3. Lớp tương tác vật lý (SDF)
- **Bản đồ (`hospital.sdf`):** Định nghĩa toàn bộ hành lang, đèn chiếu sáng, giường bệnh nhân, tủ thuốc. Đây là thế giới tĩnh.
- **Robot (`smb_arl/model.sdf`):** Định nghĩa chiếc xe tự hành, bao gồm khối lượng bánh xe (để ma sát lăn), cụm cảm biến Lidar, Camera trước để nhìn, và **Global Camera** (gắn trên đỉnh đầu nhìn xuống đất). Bất kỳ sửa đổi nào về trường nhìn (FOV) hay độ phân giải ảnh đều được thực hiện ở đây.

### 2.4. File `ugv_topics.launch.xml`
Kịch bản này làm nhiệm vụ nối dây cáp mạng ảo (Bridge).
- Thế giới Gazebo (Gz) và thế giới ROS2 dùng hai chuẩn giao tiếp mạng khác nhau.
- File này sẽ định nghĩa: "Lấy cái Topic hình ảnh của Gazebo `.../sensor/rgb_cam/image` và cắm nó vào ống nước của ROS2 có tên `/smb_arl/cam/rgb`".
- Không có file này, Camera chạy trong Gazebo nhưng code Python của AI không bao giờ nhận được hình ảnh.
