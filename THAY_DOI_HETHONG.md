# Báo cáo Thay đổi Hệ thống (THAY_DOI_HETHONG.md)

Tài liệu này ghi nhận toàn bộ cấu trúc tái thiết kế (Refactoring) hệ thống điều khiển tự hành **C2-Live** kết hợp Dashboard nhằm đạt được các mục tiêu: **giảm thiểu độ phụ thuộc (Decoupling)**, **đảm bảo khả năng mở rộng lâu dài (Scalability)**, và **tối ưu hóa thiết kế vi dịch vụ (Microservices)** sử dụng kiến trúc **Embodied AI Agent + Tool Calling**.

---

## 1. Các thay đổi kiến trúc chính

### Thay đổi 1: Tách biệt luồng Nhiệm vụ (Mission Decoupling & Queue)
*   **Vấn đề cũ**: FastAPI ghi đè trực tiếp thuộc tính `global_runner.mission` của tiến trình chạy ngầm. Thiết kế này tạo ra biến Global kết nối trực tiếp (Tight Coupling), rất khó quản lý nếu sau này hệ thống mở rộng thành nhiều Robot hoặc nhiều User gửi lệnh cùng lúc.
*   **Giải pháp mới**: 
    *   Tạo lớp [MissionManager](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/core/mission_manager.py) tích hợp hàng đợi an toàn luồng (`queue.Queue()`).
    *   Lớp [AutonomyWorkflowRunner](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/pipeline/autonomy_workflow.py) ở mỗi vòng lặp (Step) sẽ tự động kiểm tra và lấy (Pop) nhiệm vụ kế tiếp từ hàng đợi để thực thi.
    *   *Lợi ích*: Dễ dàng mở rộng cho các bài toán lập lịch chuỗi nhiệm vụ (Mission queueing) và hệ thống đa robot.

### Thay đổi 2: Trạng thái Robot tập trung (Robot State Decoupling)
*   **Vấn đề cũ**: API stream video và thông tin robot phụ thuộc trực tiếp vào adapter ROS2 thông qua `global_runner.env.ros2_bridge`. Nếu thay đổi công cụ mô phỏng từ Gazebo sang NVIDIA Isaac Sim hoặc chạy trên robot thật, toàn bộ code API sẽ bị ảnh hưởng.
*   **Giải pháp mới**:
    *   Tạo thực thể lưu trữ trạng thái trung gian độc lập [RobotState](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/core/robot_state.py).
    *   **[MODIFY] [ros2_hospital_bridge.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/env/ros2_hospital_bridge.py)**: 
        *   Cập nhật dữ liệu từ các Subscriber của ROS2 (ảnh camera thứ nhất, tọa độ thực, tốc độ di chuyển) thẳng vào `shared_robot_state`.
        *   **Mới**: Đăng ký thêm Subscriber lắng nghe topic `/global_camera/image` (Overhead Camera) và ghi vào `shared_robot_state.latest_top`.
    *   **[MODIFY] [api.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/backend/api.py)**: 
        *   Đã gỡ bỏ hoàn toàn biến `global_runner`.
        *   `/stream/front` đọc trực tiếp từ `shared_robot_state.latest_rgb`.
        *   `/stream/top` đọc trực tiếp từ `shared_robot_state.latest_top` để stream Camera góc nhìn từ trên xuống.
        *   Thêm endpoint `/api/status` để trả về dữ liệu Telemetry của robot cho UI.

### Thay đổi 3: Embodied AI Agent & Tool Calling (Loại bỏ Business Logic khỏi Gateway)
*   **Vấn đề cũ**: API `/api/chat` chứa các khối lệnh so khớp từ khóa IF/ELSE (`if 'phòng' in msg: ...`) để phân loại hành động của robot. Việc này biến API thành một Planner nghiệp vụ và phình to rất nhanh khi tập lệnh tăng lên.
*   **Giải pháp mới**:
    *   **[NEW] [embodied_agent.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/agent/embodied_agent.py)**: Tích hợp một AI Agent thực thụ sử dụng OpenAI API (`gpt-4o-mini`) hỗ trợ cơ chế **Tool Calling** (Gọi hàm).
    *   Agent có quyền truy cập vào 6 Tools (hàm Python) để điều khiển và giám sát robot:
        1.  `navigate_to_room(target)`: Đẩy nhiệm vụ di chuyển đến đích vào `shared_mission_manager`.
        2.  `explore_corridor()`: Bật chế độ tự hành khám phá.
        3.  `stop_robot()`: Dừng robot khẩn cấp.
        4.  `ask_vision_vqa(question)`: Lấy ảnh RGB hiện tại từ `shared_robot_state.latest_rgb`, nén và gửi lên mô hình VLM **`gpt-4o-mini` (OpenAI Vision)** để phân tích ngữ cảnh ảnh và trả lời VQA về môi trường cho người dùng (Phương thức này thay thế cho mô hình Qwen2-VL của Hugging Face vốn hay bị quá tải hoặc từ chối dịch vụ trên serverless).
        5.  `get_robot_telemetry()`: Lấy thông số pin, tốc độ và tọa độ thực tế của robot.
        6.  `set_robot_speed(linear_speed, angular_speed)`: Tùy chỉnh vận tốc tịnh tiến (linear) và vận tốc quay (angular) tối đa của robot.
    *   FastAPI nay đóng vai trò là Gateway thuần túy: chỉ nhận tin nhắn chat từ client, đẩy qua cho `shared_embodied_agent.chat()`, và trả kết quả về giao diện.

---

## 2. Bản đồ tương tác thành phần mới

```text
[Web UI (Browser)] 
       │ (HTTP GET /api/status - định kỳ 500ms)
       ▼
[FastAPI Gateway (api.py)] ────► Đọc ────► [RobotState (shared_robot_state)]
       │                                                 ▲ (Cập nhật telemetry)
       │ (HTTP POST /api/chat)                           │
       ▼                                                 │
[EmbodiedAgent (LLM Agent)] ───► Gọi Tool (VQA) ───────► VLM (Qwen2-VL)
       │ (Gọi Tool di chuyển / dừng / tốc độ)            │
       ▼                                                 │
[MissionManager] ───► Đẩy vào Queue                       │
       │                                                 │
       ▼ (Đọc ở đầu mỗi vòng lặp Step)                   │
[AutonomyWorkflowRunner] ──────────────────────────► Cập nhật odom/cam
```

---

## 3. Hướng dẫn chạy và kiểm thử từng bước một

Để khởi động toàn bộ hệ thống đã được tái cấu trúc và kết nối các mô hình AI với nhau, bạn thực hiện đúng các bước sau:

### Bước 1: Khởi động hệ thống mô phỏng & Web UI
Mở **Terminal 1** và chạy lệnh sau để khởi động Gazebo, Web UI, Nginx Proxy và Cloudflare Tunnel:
```bash
# Di chuyển vào thư mục stack
cd unified_autonomy_stack

# Thiết lập biến môi trường và chạy container (thêm cloudflared để mở tunnel online)
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy frontend_ui cloudflared
```
*(Đợi khoảng 1-2 phút cho đến khi Gazebo spawn robot thành công và các dịch vụ mạng được thiết lập hoàn tất).*

### Bước 2: Chạy Core AI Autopilot (Chương trình điều khiển chính)
Mở **Terminal 2** và khởi động file chạy chính `main.py` bên trong container:
```bash
# Di chuyển vào thư mục stack
cd unified_autonomy_stack

# Chạy main.py trong container với cờ max-steps lớn để duy trì kết nối
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub openai && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode explore --detector none --max-steps 999999"
```
*(Màn hình terminal sẽ in log thông báo: `🚀 [Microservices] Bật Web Dashboard API tại cổng 8080 (Background Thread)` và bắt đầu chu kỳ khám phá của robot).*

### Bước 3: Kiểm thử các chức năng trên Giao diện Web
Truy cập vào trình duyệt tại địa chỉ: **`http://localhost:3000`** (nếu chạy local) hoặc **`https://c2-app-139.vlmCanxiHospital.com`** (nếu chạy bản đã deploy online).

1.  **Kiểm tra Telemetry**: Các chỉ số **SPEED** (Vận tốc), **BATTERY** (Pin), và **STATE** (Trạng thái) sẽ thay đổi động mỗi 500ms theo đúng di chuyển của robot trong Gazebo.
2.  **Kiểm tra Camera góc nhìn từ trên cao**: Khung ảnh góc trái dưới (Minimap) sẽ hiển thị camera góc nhìn từ trên trần bệnh viện xuống, bám sát hành trình robot.
3.  **Kiểm thử Tool Calling (Di chuyển, Dừng & Tốc độ)**:
    *   Gõ vào ô chat: *"Hãy dừng robot lại ngay lập tức"* ➔ Lập tức robot dừng bánh, chỉ số STATE trên màn hình chuyển sang màu đỏ **STOP**.
    *   Gõ vào ô chat: *"Robot đi tìm cửa phòng bệnh đi"* ➔ Agent sẽ nhận diện ý định và tự động gọi Tool `navigate_to_room` để đẩy nhiệm vụ mới vào queue, robot sẽ tiếp tục đi tìm cửa.
    *   Gõ vào ô chat: *"Robot hãy chạy nhanh lên, tăng tốc độ tối đa lên 2.5 m/s"* ➔ Agent sẽ gọi Tool `set_robot_speed` để đặt lại giới hạn tốc độ. Ở chu kỳ di chuyển tiếp theo, robot trong mô phỏng sẽ phóng với tốc độ 2.5 m/s thay vì 1.5 m/s mặc định, và đồng hồ SPEED trên Web UI sẽ phản hồi tăng tốc tức thì!
4.  **Kiểm thử Visual Question Answering (VQA)**:
    *   Gõ vào ô chat: *"Phía trước camera của bạn có thấy người hay vật cản nào không?"*
    *   **Luồng hoạt động**: Agent nhận câu hỏi ➔ Kích hoạt Tool `ask_vision_vqa` ➔ Lấy ảnh camera gửi sang **GPT-4o-mini (OpenAI VLM)** ➔ Trả lời bạn chính xác những gì đang diễn ra phía trước robot (Ví dụ: *"Phía trước là hành lang trống, có một biển báo chỉ dẫn..."*).
    *   Gõ vào ô chat: *"Robot hiện tại đang ở tọa độ nào và pin còn bao nhiêu?"* ➔ Agent sẽ gọi Tool `get_robot_telemetry` và phản hồi chính xác tọa độ x, y và mức pin thực tế của robot.

---

## 5. Cấu hình các API Key
Hệ thống sẽ tự động đọc các Key từ file [.env](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/.env) ở thư mục gốc:
*   `OPENAI_API_KEY`: Dùng cho cả Embodied Agent (quyết định gọi tool và phản hồi chat) và Vision Tool VQA (`gpt-4o-mini`).
*   `HF_API_TOKEN`: Chỉ dùng cho VLM cục bộ trong file `vlm_detector.py` nếu được kích hoạt.
*   `DEFAULT_MODEL`: Mặc định là `gpt-4o-mini` để tối ưu chi phí và tốc độ gọi tool. Bạn có thể đổi sang `gpt-4o` nếu muốn tăng khả năng suy luận phức tạp.
