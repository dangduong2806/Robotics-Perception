# Báo cáo Thay đổi Hệ thống (THAY_DOI_HETHONG.md)

Tài liệu này ghi nhận toàn bộ cấu trúc tái thiết kế (Refactoring) hệ thống điều khiển tự hành **C2-Live** kết hợp Dashboard nhằm đạt được các mục tiêu: **giảm thiểu độ phụ thuộc (Decoupling)**, **đảm bảo khả năng mở rộng lâu dài (Scalability)**, và **tối ưu hóa thiết kế vi dịch vụ (Microservices)**.

---

## 1. Các thay đổi kiến trúc chính

### Thay đổi 1: Tách biệt luồng Nhiệm vụ (Mission Decoupling)
*   **Vấn đề cũ**: FastAPI ghi đè trực tiếp thuộc tính `global_runner.mission` của tiến trình chạy ngầm. Thiết kế này tạo ra biến Global kết nối trực tiếp (Tight Coupling), rất khó quản lý nếu sau này hệ thống mở rộng thành nhiều Robot, nhiều User gửi lệnh cùng lúc, hoặc nhiều nhiệm vụ kế tiếp nhau.
*   **Giải pháp mới**: 
    *   Tạo lớp [MissionManager](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/core/mission_manager.py) tích hợp hàng đợi an toàn luồng (`queue.Queue()`).
    *   FastAPI đóng vai trò là Gateway thuần túy: chỉ tiếp nhận request chat từ client, gọi module dịch ý định (Intent), và đẩy (Push) ý định đó vào hàng đợi nhiệm vụ.
    *   Lớp [AutonomyWorkflowRunner](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/pipeline/autonomy_workflow.py) ở mỗi vòng lặp (Step) sẽ tự động kiểm tra và lấy (Pop) nhiệm vụ kế tiếp từ hàng đợi để thực thi.
    *   *Lợi ích*: Dễ dàng mở rộng cho các bài toán lập lịch chuỗi nhiệm vụ (Mission queueing) và hệ thống đa robot.

### Thay đổi 2: Trạng thái Robot tập trung (Robot State Decoupling)
*   **Vấn đề cũ**: API stream video và thông tin robot phụ thuộc trực tiếp vào adapter ROS2 thông qua `global_runner.env.ros2_bridge`. Nếu thay đổi công cụ mô phỏng từ Gazebo sang NVIDIA Isaac Sim hoặc chạy trên robot thật, toàn bộ code API sẽ bị ảnh hưởng.
*   **Giải pháp mới**:
    *   Tạo thực thể lưu trữ trạng thái trung gian độc lập [RobotState](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/core/robot_state.py).
    *   **[MODIFY] [ros2_hospital_bridge.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/env/ros2_hospital_bridge.py)**: 
   - Cập nhật dữ liệu từ các Subscriber của ROS2 (ảnh camera thứ nhất, tọa độ thực, tốc độ di chuyển) thẳng vào `shared_robot_state`.
   - **Mới**: Đăng ký thêm Subscriber lắng nghe topic `/global_camera/image` (Overhead Camera) và ghi vào `shared_robot_state.latest_top`.
*   **[MODIFY] [api.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/backend/api.py)**: 
   - Đã gỡ bỏ hoàn toàn biến `global_runner`.
   - `/stream/front` đọc trực tiếp từ `shared_robot_state.latest_rgb`.
   - **Mới**: Thêm endpoint `/stream/top` đọc trực tiếp từ `shared_robot_state.latest_top` để stream Camera góc nhìn từ trên xuống.
   - Thêm endpoint `/api/status` để trả về dữ liệu Telemetry của robot cho UI.
   - `/api/chat` giờ đây chỉ đóng vai trò nhận câu chat ➔ gọi `VlmIntentClassifier` dịch sang Intent ➔ Đẩy vào `shared_mission_manager`.

### Thay đổi 3: Loại bỏ Business Logic khỏi Gateway
*   **Vấn đề cũ**: API `/api/chat` chứa các khối lệnh so khớp từ khóa IF/ELSE (`if 'phòng' in msg: ...`) để phân loại hành động của robot. Việc này biến API thành một Planner nghiệp vụ và phình to rất nhanh khi tập lệnh tăng lên.
*   **Giải pháp mới**:
    *   Tách biệt logic dịch ý định sang lớp [VlmIntentClassifier](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/perception/intent_classifier.py).
    *   Trong tương lai, ta có thể dễ dàng thay đổi logic trong file này để gọi tới các mô hình ngôn ngữ lớn (như Qwen2.5-VL API hoặc GPT-4o) mà không cần chỉnh sửa bất kỳ dòng code nào trong file API Gateway.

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
[VlmIntentClassifier]                                    │
       │ (Dịch câu chat thành Dict Intent)               │
       ▼                                                 │
[MissionManager] ───► Đẩy vào Queue                       │
       │                                                 │
       ▼ (Đọc ở đầu mỗi vòng lặp Step)                   │
[AutonomyWorkflowRunner] ──────────────────────────► Cập nhật odom/cam
```

---

## 3. Cập nhật giao diện động (Web UI)
*   Đã chỉnh sửa component [App.jsx](file:///home/dat-tufdash/document/AI_20K/project_VLM/new_github/src/frontend/src/App.jsx) sử dụng React Hook `useEffect` để liên tục kéo (Poll) trạng thái thực tế của Robot từ endpoint `/api/status` định kỳ **500ms**.
*   Các chỉ số trên Dashboard bao gồm: **SPEED (Tốc độ thực tế từ Odometry)**, **BATTERY (Dung lượng pin)**, và **STATE (Trạng thái lập kế hoạch: NAVIGATE, EXPLORE, STOP)** sẽ thay đổi động và đồng bộ với di chuyển thực tế của xe trong mô phỏng!

---

## 4. Hướng dẫn chạy và kiểm thử trực tiếp

Để chạy thử nghiệm luồng điều khiển mới đã được tách biệt cấu trúc, bạn thực hiện theo các bước sau:

### Bước 1: Khởi động hệ thống mô phỏng & Web UI
Mở Terminal 1 và chạy lệnh khởi động toàn bộ cụm Container (Simulator + UI + Proxy):
```bash
# Khởi động mô phỏng
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy frontend_ui
```

### Bước 2: Chạy Core AI Autopilot
Mở Terminal 2 và khởi động file chạy chính `main.py` với cờ chạy vô hạn bước để đảm bảo giữ kết nối API:
```bash
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode explore --detector none --max-steps 999999"
```

### Bước 3: Kiểm thử tương tác trực tiếp
1. Truy cập vào giao diện web `http://localhost:3000`.
2. Bạn sẽ thấy các đồng hồ chỉ số bắt đầu cập nhật dữ liệu động (SPEED, BATTERY, STATE).
3. Nhập câu chat *"Dừng lại"* hoặc *"stop"* vào khung chat và gửi đi.
4. **Kiểm tra log ở Terminal 2**: Bạn sẽ lập tức thấy log in ra:
   `📥 [Mission Queue] Nhận nhiệm vụ mới: {'target': None, 'mode': 'stop', 'question': None}`
5. Robot trong Gazebo và trạng thái hiển thị trên Web UI sẽ chuyển ngay lập tức sang trạng thái **STOP**.
6. Nhập tiếp *"Khám phá hành lang"* hoặc *"explore"*, robot sẽ nhận nhiệm vụ mới từ hàng đợi và tiếp tục di chuyển, chỉ số SPEED trên Dashboard sẽ tự động tăng lên tương ứng!
