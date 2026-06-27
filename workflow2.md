# C2 Autonomy Dashboard Architecture Flow (workflow2)

Tài liệu này mô tả chi tiết luồng dữ liệu, tương tác mạng và cấu trúc vi dịch vụ (Microservices) của hệ thống điều khiển tự hành **C2-Live** kết hợp giao diện Web Dashboard (React) hiện tại, đồng thời đối chiếu sự giống và khác nhau với luồng nguyên bản trong [workflow.md](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/workflow.md).

---

## 1. Sơ đồ kiến trúc tổng thể (Mermaid Diagram)

```mermaid
graph TD
    %% Tầng mô phỏng & ROS
    subgraph Sim_ROS ["MÔI TRƯỜNG MÔ PHỎNG & ROS2 (Host VM Network)"]
        GZ[Gazebo Simulator] -- "/smb_arl/cam/rgb (sensor_data)" --> Bridge[ROS2 Hospital Bridge]
        CmdSub[/smb_arl/cmd/vel] --> GZ
    end

    %% Tầng Core AI & FastAPI (Chạy trong container ros2_launch_ugv_sim ở chế độ Host Network)
    subgraph Core_AI ["CORE PIPELINE & FASTAPI (ros2_launch_ugv_sim: host mode)"]
        Runner[Autonomy Workflow Runner]
        Bridge -- "Zero-Copy memory sharing (latest_rgb)" --> API[FastAPI Web Server :8080]
        API -- "Thay đổi global_runner.mission ở Runtime" --> Runner
        Runner -- "Tính toán vận tốc & publish" --> CmdSub
    end

    %% Tầng mạng Docker Bridge
    subgraph Docker_Bridge ["MẠNG DOCKER BRIDGE (c2_net: 172.28.0.0/16)"]
        Proxy[Nginx Proxy :8000]
        Proxy -- "Proxy qua Gateway 172.28.0.1:8080" --> API
    end

    %% Tầng Người dùng (Browser)
    subgraph User_Interface ["GIAO DIỆN NGƯỜI DÙNG (Windows Host Browser)"]
        Vite[Vite React Server :3000] --> Browser["Trình duyệt (http://localhost:3000)"]
        Browser -- "Load trang & chạy code JS" --> Vite
        Browser -- "1. Lấy Stream Camera: /stream/front" --> Proxy
        Browser -- "2. Gửi lệnh VLM Chat: /api/chat" --> Proxy
    end
```

---

## 2. Chi tiết luồng dữ liệu (Data Pipeline)

### Luồng 1: Stream hình ảnh thời gian thực (Camera Stream)
1. **Gazebo** render các khung cảnh 3D của bệnh viện ở tần số cao.
2. Cầu nối **`ros_gz_image`** đẩy luồng ảnh thô vào topic `/smb_arl/cam/rgb` sử dụng cấu hình QoS `sensor_data` (Best Effort).
3. **`Ros2HospitalBridge`** (chạy bên trong thread của `main.py`) subcribe topic trên và lưu trữ frame ảnh RGB mới nhất dưới dạng mảng Numpy vào biến nội bộ `latest_rgb`.
4. Một thread độc lập chạy **FastAPI Server** (`api.py`) liên tục đọc trực tiếp biến `latest_rgb` (Zero-copy, chia sẻ bộ nhớ vì cùng chung tiến trình Python).
5. FastAPI mã hóa ảnh RGB thành ảnh `.jpg` thông qua OpenCV (`cv2.imencode`) và yield ra luồng **MJPEG stream** tại HTTP endpoint `/stream/front`.
6. Client (Trình duyệt của người dùng) kết nối qua cổng **`8000` của Nginx Proxy**. Nginx đứng ở mạng Bridge nhận yêu cầu và chuyển tiếp (Proxy pass) qua Gateway của host `172.28.0.1:8080` để đi vào container của ROS2. Luồng Video hiển thị trực tiếp lên hình nền chính của UI.

### Luồng 2: Tương tác người dùng thông qua VLM Chat (User-in-the-loop)
1. Người dùng nhập câu lệnh tự nhiên (ví dụ: *"Dừng lại"*, *"Khám phá hành lang"*, *"Đi tới phòng bệnh"*) trên Web UI.
2. Trình duyệt gửi request POST tới `http://localhost:8000/api/chat` kèm nội dung chat.
3. Nginx chuyển tiếp request tới `172.28.0.1:8080/api/chat`.
4. FastAPI tiếp nhận câu lệnh, thực hiện so khớp từ khóa (hoặc gọi mô hình VLM suy luận nếu bật detector VLM) để thay đổi thuộc tính `global_runner.mission` của hệ thống tự hành tại Runtime (ví dụ: chuyển đổi `mission_mode` từ `explore` sang `stop` hoặc đổi `target` sang `door`).
5. Ở vòng lặp tiếp theo của `AutonomyWorkflowRunner`, planner sẽ đọc `mission` mới và ngay lập tức đưa ra quyết định di chuyển tương ứng, tạo thành vòng lặp đóng (closed-loop) có sự can thiệp của con người.

---

## 3. So sánh chi tiết: workflow2 vs workflow.md

### A. Điểm GIỐNG nhau (Core Autopilot loop)
* **Contract Topics**: Vẫn sử dụng chuẩn Sensor Contract được định nghĩa trong `workflow.md` (LiDAR ở `/smb_arl/lidar/points`, Camera RGB ở `/smb_arl/cam/rgb`, Odometry ở `/smb_arl/odom`, và lệnh vận tốc `/smb_arl/cmd/vel`).
* **Autonomy Loop**: Vẫn chạy tuần tự theo quy trình khép kín: 
  $$\text{Environment} \rightarrow \text{Perception} \rightarrow \text{Planning} \rightarrow \text{Control} \rightarrow \text{Execution}$$
* **Hỗ trợ đa môi trường**: Hệ thống Core Autopilot vẫn có khả năng chạy độc lập (Headless) qua các file cấu hình YAML (`configs/hospital_rosnav_live.yaml`) mà không bắt buộc phải có Web UI.

### B. Điểm KHÁC biệt (Web Dashboard & Network Architecture)

| Tiêu chí | workflow.md (Nguyên bản) | workflow2 (Hiện tại - C2 Dashboard) |
| :--- | :--- | :--- |
| **Vai trò người dùng** | Thụ động (Chỉ theo dõi qua Terminal hoặc xem video lưu sau khi hoàn thành nhiệm vụ). | Chủ động tương tác thời gian thực thông qua Chatbot VLM và màn hình giám sát. |
| **Kiến trúc mạng** | Đơn luồng, chạy thuần túy trên mạng Host (`network_mode: host`) của ROS2. | Đa dịch vụ kết hợp: Mạng Host (dành cho ROS2) liên kết với mạng Bridge tĩnh `c2_net` (`172.28.0.0/16`) thông qua Gateway IP `172.28.0.1` của Docker Desktop. |
| **Cơ chế truyền video** | Lưu trữ từng frame xuống ổ đĩa cứng (`data/test_images/step_*.png`) và ghi thành file `.mp4` sau khi tắt hệ thống. | Stream trực tiếp không buffer (MJPEG Stream) thông qua cổng HTTP `8000` trực tiếp lên Browser với độ trễ < 100ms. |
| **Cơ chế gọi API** | Không có cổng kết nối ra ngoài. | Tích hợp sẵn một cổng API chạy dưới dạng background thread trong Python (`api.py` sử dụng Uvicorn ở cổng `8080`). |
| **Thời gian chạy (Duration)** | Bị giới hạn nghiêm ngặt bởi tham số `max_steps` (mặc định là 30 bước - khoảng 15 giây rồi tự thoát). | Chạy liên tục vô hạn (`--max-steps 999999`) để phục vụ kết nối Web UI lâu dài. |
| **CORS / Proxy** | Không áp dụng. | Sử dụng **Nginx** làm Reverse Proxy để giải quyết vấn đề Cross-Origin (CORS) giữa cổng React (3000) và API (8080) và sửa lỗi định tuyến của Docker Desktop Windows. |

---

## 4. Cách bảo trì và mở rộng luồng
* **Thêm dữ liệu cảm biến mới lên UI**: Viết thêm một hàm @app.get mới trong `src/backend/api.py`, đọc dữ liệu từ `global_runner.env` và trả về JSON.
* **Thay thế mô hình VLM thông minh hơn**: Sửa hàm `chat_vlm` trong `api.py` để kết nối trực tiếp với API HuggingFace/OpenAI thay vì các câu lệnh IF/ELSE cứng hiện tại. Dữ liệu đầu vào của VLM chính là ảnh lấy từ `global_runner.env.ros2_bridge.latest_rgb`.
