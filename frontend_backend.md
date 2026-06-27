# Frontend & Backend Process (Web UI)

Tài liệu này ghi chú lại luồng hoạt động của Backend/Frontend vừa được xây dựng và cách chạy nó một cách "chuẩn khoa học", không ảnh hưởng tới workflow gốc của dự án.

## 1. Process Update (Cách hệ thống UI hoạt động)

Chúng ta đã tạo ra một thư mục `src/web_ui` để đảm nhận phần giao diện người dùng. Hệ thống UI này hoạt động theo cơ chế **Minimal Backend** (Flask) đóng vai trò trung gian giữa nền tảng ROS2 cứng nhắc và Trình duyệt Web linh hoạt.

- **Về mặt luồng tiến trình (Thread):**
  - Khi chạy `app.py`, nó sẽ mở ra **2 luồng song song (Multi-threading)**.
  - **Luồng 1 (ROS2 Thread):** Kế thừa từ kịch bản `extract_cameras.py` cũ. Nó khai báo một ROS2 Node tên là `web_camera_node` để `subscribe` (lắng nghe) vào topic `/smb_arl/cam/rgb` và `/global_camera/image`. Mỗi khi có khung hình mới (Numpy array), nó dùng `cv_bridge` và OpenCV dịch nó thành ảnh JPEG nhị phân (Bytes) và lưu đè vào một biến toàn cục (Global variable).
  - **Luồng 2 (Flask Thread):** Khởi chạy một Web Server gọn nhẹ ở port `5000`.

- **Về mặt kết nối truyền phát (Streaming):**
  - Trình duyệt Web sẽ render một thẻ `<img src="/video_robot">` toàn màn hình.
  - Ở phía backend, Route `/video_robot` sử dụng kỹ thuật **Multipart MJPEG Stream** (rất hay dùng ở IP Camera an ninh). Backend liên tục bốc tấm ảnh JPEG mới nhất từ biến toàn cục ném cho trình duyệt. Trình duyệt sẽ thấy thẻ ảnh này chớp nháy liên tục ở tốc độ 20-30 FPS, tạo thành cảm giác Video mượt mà.

- **Về mặt giao diện (Frontend):**
  - Giao diện áp dụng hiệu ứng kính mờ **Glassmorphism** cực kỳ hiện đại qua CSS (`style.css`).
  - Toàn bộ được đặt đè lên một Background video tạo cảm giác AR (Augmented Reality).

Cách triển khai này "Scientific" ở chỗ: Nó không ép bạn phải chuyển đổi toàn bộ logic vận hành `autonomy_workflow.py` sang một framework web cồng kềnh. Nó tuân thủ chặt chẽ nguyên lý Single Responsibility.

---

## 2. Hướng dẫn chạy (Run Instructions)

Để UI lên đúng hình như bản thiết kế và hiện luồng Camera từ robot thật, bạn cần khởi chạy toàn bộ Gazebo để Robot có thật trong mô phỏng trước.

### Bước 1: Khởi động hệ thống mô phỏng (Terminal 1)
Bạn mở Terminal ngoài máy host và gõ:
```bash
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim
```
*(Chờ khoảng 50-100 giây cho đến khi Gazebo load xong toàn bộ Map bệnh viện và Robot được spawn ra)*

### Bước 2: Chui vào Container và chạy Web UI (Terminal 2)
Mở một Terminal thứ hai, truy cập vào trong lòng của Container đang chạy mô phỏng:
```bash
cd /home/dangduong2806/C2-App-139/unified_autonomy_stack
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash
```

Khi đã vào bên trong container (Terminal lúc này sẽ hiển thị `/workspace/...`), bạn nạp môi trường và chạy Backend UI:
```bash
# Nạp ROS2 Variables
source /opt/ros/humble/setup.bash
source /workspace/install/setup.bash

# Di chuyển tới source code AI
cd /workspace/src/C2-App-139

# Cài đặt framework làm web (Bắt buộc dùng numpy<2 để không bị lỗi Segmentation fault với cv_bridge)
pip install flask opencv-python "numpy<2" requests huggingface_hub

# Khởi chạy máy chủ Web
python3 src/web_ui/app.py
```

### Bước 3: Xem thành quả trên Trình duyệt
Bây giờ, bạn chỉ cần mở Chrome hoặc Safari trên máy tính thật (hoặc máy khác nếu dùng Ngrok) và truy cập vào:
**`http://localhost:5000`**

Giao diện sẽ hiển thị:
- Cảnh hành lang bệnh viện từ góc nhìn 1 của robot.
- Ở góc dưới bên trái, bản đồ Minimap chính là Góc nhìn toàn cảnh (Global Camera) hướng từ trần nhà xuống đuôi robot.
- Thanh Chat VLM đã sẵn sàng để tích hợp logic vào Phase 3 tiếp theo.
