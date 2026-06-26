# Modular Hospital Autonomy Workflow

Dự án đã được nâng cấp từ vòng lặp ObjectNav AI2-THOR thành workflow modular bám theo `workflow.md`: Environment/ROS contract -> Perception geometric + semantic -> Planning -> Navigation/Control -> Robot execution.

Backend môi trường hiện có thể đổi bằng cấu hình:
- `configs/default_env.yaml`: AI2-THOR, dùng được ngay với detector hiện tại.
- `configs/hospital_rosnav_env.yaml`: contract cho hospital/Gazebo/rosnav-arena 3.0 với robot `smb_arl` và topic `/smb_arl/...`.

---

## 📐 Kiến trúc Hệ thống (System Architecture)

Hệ thống hoạt động theo một workflow khép kín điều phối bởi `AutonomyWorkflowRunner`:

```mermaid
graph TD
    Env["Environment Adapter\nAI2-THOR or rosnav_hospital"]
    ROS["ROS Communication Contract\n/tf, /odom, camera, lidar, cmd_vel"]
    Perception["GeometricSemanticPerception\nDetections, obstacle map, semantic objects"]
    Planning["SemanticGraphPlanner\nGBPlanner-ready plan contract"]
    Control["GroundPathController\nTwist or discrete action"]
    Exec["Robot Execution\nSimulator applies command"]

    Env --> ROS --> Perception --> Planning --> Control --> Exec --> Env
```

### Quy trình hoạt động của từng bước (Sequence Diagram)
```mermaid
sequenceDiagram
    autonumber
    loop Mỗi bước workflow
        AutonomyWorkflowRunner->>Environment: observe/reset
        Environment-->>AutonomyWorkflowRunner: Observation RGB/Depth/PointCloud/Odom/TF
        AutonomyWorkflowRunner->>GeometricSemanticPerception: process observation + target/question
        GeometricSemanticPerception-->>AutonomyWorkflowRunner: PerceptionOutput
        AutonomyWorkflowRunner->>SemanticGraphPlanner: plan with semantic costs and obstacle map
        SemanticGraphPlanner-->>AutonomyWorkflowRunner: Plan / target waypoint / semantic costs
        AutonomyWorkflowRunner->>GroundPathController: compute command
        GroundPathController-->>AutonomyWorkflowRunner: /smb_arl/cmd/vel or AI2-THOR action
        AutonomyWorkflowRunner->>Environment: execute command
    end
```

---

## 🛠️ Hướng dẫn Cài đặt (Setup Instructions)

### 1. Khởi tạo môi trường ảo (Virtual Environment)
Khuyến khích sử dụng Conda hoặc virtualenv để tránh xung đột thư viện:

```bash
# Sử dụng Conda
conda create -n ai_workspace python=3.11 -y
conda activate ai_workspace

# Hoặc sử dụng venv
python -m venv venv
source venv/bin/activate  # Trên Linux/macOS
# venv\Scripts\activate  # Trên Windows
```

### 2. Cài đặt các thư viện từ requirements.txt
Cài đặt toàn bộ các thư viện cần thiết, đặc biệt là `ai2thor` (simulator 3D), `ultralytics` (YOLOv8), và `opencv-python` (xử lý ảnh/video):

```bash
pip install -r requirements.txt
```

---

## 🚀 Hướng dẫn Chạy thử nghiệm (Run Instructions)

Trong lần chạy đầu tiên, hệ thống sẽ thực hiện các cơ chế tải tự động sau:
- **Tải tài nguyên AI2-THOR**: Trình giả lập sẽ tự động tải các tài nguyên môi trường 3D (khoảng 700MB+) và lưu vào bộ nhớ cache. Quá trình này có thể mất vài phút tùy vào tốc độ mạng.
- **Tải trọng số YOLOv8**: Thư viện `ultralytics` sẽ tự động tải file trọng số YOLOv8n (`yolov8n.pt`) từ máy chủ Hugging Face/Ultralytics về thư mục cục bộ của bạn.

### Các câu lệnh chạy mẫu qua CLI (Sample Queries)

1. **Chạy mặc định để tìm kiếm chiếc cốc (`Cup`)**:
   ```bash
   python main.py --target Cup
   ```

2. **Chạy tìm kiếm quả táo (`Apple`) với giới hạn tối đa 50 bước di chuyển**:
   ```bash
   python main.py --target Apple --max-steps 50
   ```

3. **Chạy sử dụng mô hình VLM (Vision-Language Model) qua Hugging Face API**:
   ```bash
   python main.py --detector vlm --target chair
   ```

4. **Kiểm tra contract hospital/rosnav-arena 3.0**:
   ```bash
   python main.py --env-config configs/hospital_rosnav_env.yaml --target bed --max-steps 1
   ```

   Ở chế độ `live_execution: false`, adapter chỉ xác nhận topic contract và luồng module. Khi nối ROS thật, publish `geometry_msgs/Twist` tới `/smb_arl/cmd/vel` và subscribe các topic trong `configs/hospital_rosnav_env.yaml`.

*Sau khi chạy, kết quả hình ảnh từng bước và video hành trình tự hành (`episode.mp4`) sẽ được lưu tự động tại thư mục `data/test_images/`.*

---

## 🧪 Minh chứng Thử nghiệm (Evaluation Evidences)

Dưới đây là các hình ảnh minh chứng tương ứng với 5 kịch bản kiểm thử (Test Cases) trong quá trình vận hành robot:

1. **Test Case 1: Tìm vật thể có kích thước lớn**
   - **Mô tả**: Robot nhận diện thành công chiếc lò vi sóng (`microwave`) với kích thước box rõ nét và độ tự tin cao ($0.95$).
   - **Minh chứng**: [tc1_large_object.png](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/eval_evidences/tc1_large_object.png) (sao chép từ `step_010.png`)

2. **Test Case 2: Tìm vật thể có kích thước nhỏ**
   - **Mô tả**: Robot phát hiện bình hoa (`vase`) có kích thước nhỏ ở khoảng cách xa trong phòng.
   - **Minh chứng**: [tc2_small_object.png](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/eval_evidences/tc2_small_object.png) (sao chép từ `step_018.png`)

3. **Test Case 3: Logic dò tìm mù (Blind Search)**
   - **Mô tả**: Tại thời điểm xuất phát, mục tiêu nằm ở góc khuất phía sau. Robot tự động quay hướng để quét tìm vật thể và phát hiện ra bàn ăn và cây cảnh sau 7 bước xoay.
   - **Minh chứng**: [tc3_blind_search.png](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/eval_evidences/tc3_blind_search.png) (sao chép từ `step_004.png`)

4. **Test Case 4: Xử lý góc khuất một phần (Occlusion)**
   - **Mô tả**: Chiếc lò vi sóng bị che khuất một phần bởi góc tường, YOLO vẫn nhận dạng được với độ tự tin thấp hơn ($0.60$).
   - **Minh chứng**: [tc4_partially_occluded.png](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/eval_evidences/tc4_partially_occluded.png) (sao chép từ `step_014.png`)

5. **Test Case 5: Xử lý gỡ kẹt & tránh vật cản (Obstacle Avoidance)**
   - **Mô tả**: Robot tiến sát vào vách tường/lò vi sóng, kích hoạt cảnh báo vật cản ở cự ly gần ($0.59$m) trên Depth Map và tự hành xoay phải để gỡ kẹt.
   - **Minh chứng**: [tc5_obstacle_avoidance.png](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/eval_evidences/tc5_obstacle_avoidance.png) (sao chép từ `step_002.png`)
