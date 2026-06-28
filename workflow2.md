# C2 Autonomy Dashboard Architecture Flow (workflow2)

Tài liệu này mô tả chi tiết luồng dữ liệu, tương tác mạng và cấu trúc vi dịch vụ (Microservices) của hệ thống điều khiển tự hành **C2-Live** kết hợp giao diện Web Dashboard (React) hiện tại, đồng thời đối chiếu sự giống và khác nhau với luồng nguyên bản trong [workflow.md](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/workflow.md).

---

## 1. Sơ đồ kiến trúc tổng thể (Mermaid Diagram)

```mermaid
graph TD
    %% Tầng mô phỏng & ROS
    subgraph Sim_ROS ["MÔI TRƯỜNG MÔ PHỎNG & ROS2 (Host VM Network)"]
        GZ[Gazebo Simulator] -- "1. /smb_arl/cam/rgb" --> Bridge[ROS2 Hospital Bridge]
        GZ -- "2. /global_camera/image" --> Bridge
        GZ -- "3. /smb_arl/odom" --> Bridge
        CmdSub[/smb_arl/cmd/vel] --> GZ
    end

    %% Tầng Trạng thái & Nhiệm vụ trung gian (Decoupled Core Core)
    subgraph Core_Data ["CORE DATA CONTAINERS (Tách biệt logic)"]
        State[RobotState (shared_robot_state)]
        Queue[MissionManager (shared_mission_manager)]
    end

    %% Cập nhật Telemetry từ Bridge sang RobotState
    Bridge -- "Ghi telemetry: pose, speed, rgb, top" --> State

    %% Tầng Core AI (Chạy trong container ros2_launch_ugv_sim ở chế độ Host Network)
    subgraph Core_AI ["CORE PIPELINE RUNNER (ros2_launch_ugv_sim)"]
        Runner[Autonomy Workflow Runner]
        Runner -- "1. Pop nhiệm vụ tiếp theo" --> Queue
        Runner -- "2. Lập kế hoạch & Cập nhật trạng thái" --> State
        Runner -- "3. Tính toán vận tốc & publish" --> CmdSub
    end

    %% Tầng API Gateway & LLM Agent (FastAPI chạy song song với Runner trong ros2_launch_ugv_sim)
    subgraph API_Gateway ["API GATEWAY & EMBODIED AGENT"]
        API[FastAPI Web Server :8080]
        Agent[EmbodiedAgent - LLM Mind]
        DB[(SQLite DB: users.db)]
        
        API -- "1. Gửi tin nhắn Chat" --> Agent
        API -- "2. Đọc ảnh camera & odom" --> State
        API -- "Xác thực tài khoản" --> DB
        API -- "Subprocess: ros2 run ros_gz_sim create" --> GZ
        
        %% Trực quan hóa Tool Calling
        Agent -- "Tool: get_robot_telemetry / set_robot_speed" --> State
        Agent -- "Tool: ask_vision_vqa (VLM)" --> State
        Agent -- "Tool: navigate / stop" --> Queue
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
        Browser -- "1. Lấy Stream Camera: /stream/front & /stream/top" --> Proxy
        Browser -- "2. Gửi lệnh VLM Chat: /api/chat" --> Proxy
        Browser -- "3. Pull Telemetry động: /api/status (500ms)" --> Proxy
        Browser -- "4. Xác thực & Kích hoạt: /api/auth & /api/robot/spawn" --> Proxy
    end
```

---

## 2. Chi tiết luồng dữ liệu (Data Pipeline)

### Luồng 1: Stream hình ảnh kép thời gian thực (Dual Camera Stream)
1. **Gazebo** render các góc nhìn của Robot (First-Person View) và góc nhìn từ trên cao (Global Overhead View).
2. Các topic `/smb_arl/cam/rgb` và `/global_camera/image` được đẩy về ROS2 thông qua QoS `sensor_data` (Best Effort).
3. **`Ros2HospitalBridge`** lắng nghe cả 2 topic, tự động chuyển đổi thành ma trận ảnh qua `CvBridge` và ghi trực tiếp vào thuộc tính tương ứng `latest_rgb` và `latest_top` của thực thể [shared_robot_state](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/core/robot_state.py).
4. **FastAPI Gateway** (`api.py`) mở hai endpoint `/stream/front` và `/stream/top` đọc trực tiếp từ `shared_robot_state` (Zero-copy) và stream dưới dạng MJPEG.
5. Trình duyệt React của Client kết nối qua **Nginx Proxy cổng 8000** để lấy đồng thời cả hai luồng video mượt mà, hiển thị song song ở hình nền chính và khung Minimap góc trái dưới.

### Luồng 2: Tương tác người dùng thông qua VLM Chat Gateway (LLM Agent & Tool Calling)
1. Người dùng gõ câu lệnh điều khiển tự nhiên (ví dụ: *"Robot hãy đi đến phòng bệnh số 3"*, *"Tăng tốc độ robot lên 2.5 m/s"*, hoặc *"Phía trước có người không?"*) trên Web Chat.
2. Câu lệnh được gửi dưới dạng POST tới `/api/chat` của Nginx Proxy ➔ FastAPI.
3. FastAPI đóng vai trò Gateway nhận message và chuyển giao lập tức cho **[EmbodiedAgent](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/agent/embodied_agent.py)**.
4. `EmbodiedAgent` sử dụng OpenAI Chat Completion (ví dụ: `gpt-4o-mini`) có cấu hình **Tool Calling** để phân tích câu lệnh:
   *   Nếu người dùng yêu cầu di chuyển ➔ Agent tự động chọn gọi Tool `navigate_to_room(target)` ➔ Tool này ghi dữ liệu nhiệm vụ vào hàng đợi `shared_mission_manager`.
   *   Nếu người dùng yêu cầu thay đổi tốc độ ➔ Agent gọi Tool `set_robot_speed(linear_speed, angular_speed)` ➔ Cập nhật giá trị vào `shared_robot_state`. Ở chu kỳ tiếp theo, **Controller** (`ground_controller.py`) sẽ đọc giá trị này và áp vận tốc tối đa mới lên robot.
   *   Nếu người dùng hỏi VQA về cảnh quan ➔ Agent tự động chọn gọi Tool `ask_vision_vqa(question)` ➔ Tool này lấy ảnh RGB thực tế từ `shared_robot_state.latest_rgb` gửi lên **GPT-4o-mini (OpenAI VLM)** để phân tích nhanh và trả về câu trả lời đáng tin cậy.
   *   Nếu người dùng hỏi về pin/vận tốc ➔ Agent gọi Tool `get_robot_telemetry()`.
5. Đầu mỗi chu kỳ chạy (`Step`) của [AutonomyWorkflowRunner](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/pipeline/autonomy_workflow.py), Runner sẽ lấy nhiệm vụ tiếp theo từ hàng đợi `shared_mission_manager`, đồng bộ mục tiêu sang `shared_robot_state`, và đưa vào bộ lập kế hoạch (Planner) để đổi hướng di chuyển thực tế của Robot.

### Luồng 3: Cập nhật Telemetry động lên Dashboard (Dashboard Polling)
1. Trong lúc di chuyển, `Ros2HospitalBridge` liên tục nhận odom từ `/smb_arl/odom` và ghi tọa độ pose (`x`, `y`, `yaw`) cùng tốc độ thực tế (`speed`) vào `shared_robot_state`.
2. Trình duyệt Web gửi request GET định kỳ mỗi **500ms** tới endpoint `/api/status`.
3. Giao diện React giải nén kết quả và hiển thị trực tiếp lên các đồng hồ đo của Dashboard (SPEED, BATTERY, STATE). Chỉ số SPEED và trạng thái STATE sẽ thay đổi động theo từng phản ứng thực tế của xe trong mô phỏng.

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
| **Cơ chế truyền video** | Lưu trữ từng frame xuống ổ đĩa cứng (`data/test_images/step_*.png`) và ghi thành file `.mp4` sau khi tắt hệ thống. | Stream trực tiếp luồng camera kép không buffer (MJPEG Stream) thông qua cổng HTTP `8000` trực tiếp lên Browser với độ trễ < 100ms. |
| **Kiến trúc AI điều khiển** | Không hỗ trợ (Mục tiêu `mission` được gán cứng lúc khởi động). | Sử dụng kiến trúc **LLM Reasoning Agent + Tool Calling** để tự phân tích mục tiêu và đưa ra chỉ thị điều khiển gián tiếp. |
| **Trạng thái Telemetry** | Log ra terminal. | Cập nhật động 500ms trực tiếp lên giao diện Dashboard (SPEED, STATE, BATTERY) lấy từ `RobotState`. |
| **Thời gian chạy (Duration)** | Bị giới hạn nghiêm ngặt bởi tham số `max_steps` (mặc định là 30 bước - khoảng 15 giây rồi tự thoát). | Chạy liên tục vô hạn (`--max-steps 999999`) để phục vụ kết nối Web UI lâu dài. |
| **CORS / Proxy** | Không áp dụng. | Sử dụng **Nginx** làm Reverse Proxy để giải quyết vấn đề Cross-Origin (CORS) giữa cổng React (3000) và API (8080) và sửa lỗi định tuyến của Docker Desktop Windows. |

---

## 4. Cách bảo trì và mở rộng luồng
* **Thêm Tool mới cho Agent**: Viết thêm định nghĩa hàm trong list `self.tools` của [embodied_agent.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/agent/embodied_agent.py) và cấu hình xử lý hàm đó trong `execute_tool()`.
* **Thêm dữ liệu cảm biến mới lên UI**: Cập nhật dữ liệu đó vào `shared_robot_state` trong file [ros2_hospital_bridge.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/env/ros2_hospital_bridge.py). Sau đó sửa hàm `/api/status` trong [api.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/backend/api.py) để trả về giá trị đó. Dùng React fetch định kỳ trên giao diện.

---

## 5. Giải trình kỹ thuật chuyên sâu (Technical Q&A)

### Câu hỏi 1: Tại sao module Perception/VLM không xác định được khoảng cách vật lý (distance_m = None)?
*   **Nguyên nhân gốc rễ**: Robot UGV `smb_arl` trong mô phỏng Gazebo chỉ được trang bị một **RGB Camera thường** (sensor phẳng) và **3D LiDAR** (quét đám mây điểm Point Cloud). Xe **không có cảm biến Depth Camera** (Camera chiều sâu vật lý).
*   **Hậu quả**: Topic ảnh chiều sâu không tồn tại, khiến `Ros2HospitalBridge` gán cứng `depth = None` trong đối tượng `Observation`. Khi module `GeometricSemanticPerception` chạy hàm `_median_depth()`, nó không tìm thấy ma trận depth nên trả về `None`.
*   **Hướng khắc phục**: 
    1.  *Heuristic (Đã làm)*: Ước lượng khoảng cách dựa trên kích thước tỷ lệ của Bounding Box trên khung hình (ảnh rộng 1280px, nếu hộp nhận diện rộng > 600px coi như robot đã đến sát mục tiêu).
    2.  *Sensor Fusion (Mở rộng)*: Chiếu các điểm 3D Point Cloud từ LiDAR lên hệ tọa độ 2D của camera và lấy trung vị khoảng cách của các điểm rơi vào bên trong Bounding Box của VLM.

### Câu hỏi 2: Thiết kế Đăng nhập & Kích hoạt Robot động (Auth & Dynamic Spawning - Phương án A)
*   **Giải pháp vận hành**:
    *   **Xác thực (SQLite + Session)**: Tích hợp cơ sở dữ liệu SQLite (`data/users.db`) để lưu trữ thông tin người dùng và mã hóa mật khẩu bằng SHA-256. Hệ thống cấp một Token phiên để người dùng gửi kèm trong header `Authorization` khi gọi các API tương tác và chat.
    *   **Kích hoạt Robot động**: Khi simulator khởi chạy, bản đồ bệnh viện ở trạng thái trống hoàn toàn (chưa có robot). Khi Operator đã đăng nhập và nhấn nút "Kích hoạt Robot & Bắt đầu vận hành":
        1. API Gateway gọi lệnh shell `ros2 run ros_gz_sim create ...` để sinh robot UGV tại sảnh bệnh viện.
        2. Gateway kích hoạt luồng Autopilot chạy ngầm (`runner.run()`) dưới dạng Background Thread.
        3. Dashboard Web UI tự động mở khóa các tính năng Live Stream Camera và Chatbot VLM.
    *   **Giới hạn**: Khóa tối đa 1 robot spawn để bảo vệ tài nguyên phần cứng máy chủ.

### Câu hỏi 3: Luồng hoạt động đứng yên khi khởi động (Idle-wait Autonomy Loop)
*   Mặc định hệ thống khởi chạy với tham số `--mission-mode stop`.
*   Khi chạy, robot giữ nguyên trạng thái tĩnh. Khi hoàn thành bất kỳ nhiệm vụ nào (ví dụ: robot đã tìm thấy giường bệnh và dừng lại), `AutonomyWorkflowRunner` thay vì ngắt vòng lặp (`break`) và tắt chương trình, nó sẽ tự động chuyển cấu hình nhiệm vụ hiện tại thành `{"mode": "stop", "target": None}`.
*   Điều này giúp tiến trình Autopilot duy trì hoạt động tuần hoàn mãi mãi, liên tục phát Twist vận tốc bằng 0 về `/smb_arl/cmd/vel` và kiểm tra hàng đợi `shared_mission_manager` để phản hồi lập tức khi có lệnh mới từ Web Chat.
