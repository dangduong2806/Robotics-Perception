# Phân Tích Luồng Hoạt Động Của VLM (Vision-Language Model)

Dưới đây là tài liệu phân tích chi tiết toàn bộ vòng đời (lifecycle) của một khung hình (frame) kể từ lúc Camera của Robot chụp được cho đến khi được gửi lên VLM xử lý và biến thành hành động di chuyển của Robot.

## 1. Tổng quan Luồng Dữ Liệu (General Flow)

Quá trình này diễn ra thành một vòng lặp kín (Closed-loop) ở mỗi step.

```mermaid
sequenceDiagram
    participant Gazebo as Gazebo Sim (Camera)
    participant Bridge as ROS2 Bridge
    participant Main as Autonomy Workflow
    participant VLM as VLM Detector
    participant HF as Hugging Face API
    participant Planner as Semantic Planner
    participant Controller as Ground Controller

    Gazebo->>Bridge: Gửi ảnh RGB (ROS Image)
    Bridge->>Main: cv_bridge chuyển thành Numpy Array
    Main->>VLM: Gọi hàm detect(ảnh, "bed")
    VLM->>VLM: Nén ảnh thành Base64
    VLM->>HF: Gửi Prompt + Ảnh Base64 qua API
    HF-->>VLM: Trả về Text Response (Tọa độ Box)
    VLM->>VLM: Parse Text ra JSON/Tọa độ & Ghi Log
    VLM-->>Main: Trả về Bounding Box [x1, y1, x2, y2]
    Main->>Planner: Chuyển Box vào Logic lên lịch trình
    Planner->>Planner: Tính độ lệch tâm (Offset) -> Yaw
    Planner-->>Main: Trả về Waypoint (X, Yaw)
    Main->>Controller: Đưa Waypoint vào Controller
    Controller-->>Bridge: Lệnh Twist (linear_x, angular_z)
    Bridge->>Gazebo: Robot di chuyển & Xoay góc
```

---

## 2. Phân Tích Chi Tiết Qua Từng File & Code

### Bước 1: Thu thập Hình ảnh từ Môi trường ảo (Gazebo)
**File xử lý:** `src/env/ros2_hospital_bridge.py`

- Lớp `Ros2HospitalBridge` tạo một Subscriber lắng nghe Topic `/smb_arl/cam/rgb` từ ROS2.
- Hàm callback `rgb_callback` sẽ liên tục nhận các message hình ảnh thô.
- Thư viện `cv_bridge` (được dùng ngầm hoặc trực tiếp qua `np.ndarray`) biến mảng byte của ROS thành một mảng ma trận điểm ảnh (Numpy Array) hiểu được bởi OpenCV. Mảng này được gắn vào biến `self.rgb_image`.

### Bước 2: Vòng lặp tự hành kích hoạt Perception
**File xử lý:** `src/pipeline/autonomy_workflow.py` -> `src/perception/semantic_perception.py`

- Vòng lặp chính trong `autonomy_workflow.py` sẽ gọi `observation = self.env.observe()` lấy ảnh RGB mới nhất.
- Sau đó, nó gọi `self.perception.process(observation, target_name)`.
- Lớp `SemanticPerception` lúc này nhận nhiệm vụ chuyển giao tấm ảnh đó cho "Bộ não" VLM.

### Bước 3: Đóng gói dữ liệu và Giao tiếp VLM
**File xử lý:** `src/perception/vlm_detector.py` và `src/utils/hf_client.py`

Đây là "Trái tim" của hệ thống nhận diện.
1. **Nén ảnh:** Hàm `numpy_to_base64(image_array)` trong `hf_client.py` sẽ nén ma trận ảnh thành chuẩn JPEG Base64 để tiết kiệm băng thông khi gửi qua mạng.
2. **Soạn Prompt:** Hàm `detect()` trong `vlm_detector.py` tạo ra một văn bản (Prompt) cực kỳ chặt chẽ:
   ```python
   prompt = (
       f"Identify the object: '{target_name}' in the image.\n"
       f"The image dimensions are: width={width}, height={height}.\n\n"
       "You must respond in one of these formats:\n"
       f"1. A JSON object: {{\"box\": [x_min, y_min, x_max, y_max]}} ...\n"
   )
   ```
3. **Gửi API:** Lời gọi `send_request()` kích hoạt HuggingFace `InferenceClient`. Code sẽ thử gửi tối đa 4 lần (với tính năng retry khi lỗi mạng) lên server của `Qwen/Qwen2.5-VL-72B-Instruct` qua mạng Internet.
4. **Ghi Log:** Trước khi phân tích, Prompt và nguyên văn Text mà VLM trả về được lưu vào `/tmp/c2_hospital_live/vlm_interactions.log`.
5. **Trích xuất Tọa độ (Parsing):** Hàm `parse_vlm_response()` sử dụng Regex (biểu thức chính quy) để tìm và bắt các giá trị tọa độ Box mà VLM xuất ra, bất kể nó là định dạng thẻ `<box_2d>` của Qwen hay là cấu trúc JSON. Nếu tọa độ từ 0-1000, nó sẽ tự nội suy về kích thước ảnh gốc (Ví dụ: 1280x720).

### Bước 4: Lập Kế hoạch (Planning)
**File xử lý:** `src/planning/semantic_graph_planner.py`

Khi `VlmDetector` trả về được một Bounding Box (ví dụ Box cái giường), `SemanticGraphPlanner` sẽ tính toán:
1. **Kiểm tra khoảng cách:** Nếu Box quá to (chiếm hơn nửa màn hình, `width > 600`), Planner quyết định là đã `target_reached` (Đến đích) và dừng lại.
2. **Định hướng (Steering):** Nếu chưa đến đích, code sẽ tìm trung điểm của Box:
   ```python
   center_x = (x_min + x_max) / 2.0
   offset = 640.0 - center_x # (1280/2 = 640)
   target_yaw = (offset / 640.0) * 0.5
   ```
   *Giải thích:* Nếu tâm giường nằm ở bên trái màn hình (`center_x < 640`), `offset` sẽ là số dương -> `target_yaw` sẽ ra góc dương (quay qua trái).
3. **Chế độ Khám phá (Explore):** Nếu `VlmDetector` trả về 0 detections (không thấy giường), Planner sẽ thiết lập lệnh quay đầu để tìm kiếm:
   ```python
   return Plan(waypoints=[Pose2D(x=0.0, y=0.0, yaw=0.8)])
   ```

### Bước 5: Điều Khiển (Control) và Gửi xuống Gazebo
**File xử lý:** `src/navigation/ground_controller.py`

- `GroundPathController` nhận cái `target_yaw` và vận tốc `x` từ Planner.
- Nó quy đổi thành bản tin `geometry_msgs/Twist` của ROS. Trong đó:
  - `linear.x = 1.5` m/s (nếu có hướng đi).
  - `angular.z = target_yaw` (tốc độ bẻ lái tương ứng với góc lệch).
- Lệnh Twist này được `cmd_pub.publish(twist)` trả ngược lại vào Bridge, đẩy xuống môi trường Gazebo để bánh xe thật sự lăn.

---
**Tóm tắt:** 
- `main.py` -> Quản lý vòng lặp
- `ros2_hospital_bridge.py` -> Mắt (Camera) và Tay chân (Bánh xe)
- `vlm_detector.py` -> Bộ phận giao tiếp trung gian, dịch hình ảnh thành Text cho AI.
- `hf_client.py` -> Cục wifi (API) đẩy dữ liệu lên não bộ (Hugging Face).
- `semantic_graph_planner.py` -> Bộ phận phản xạ, đọc vị trí mục tiêu để bẻ lái.
