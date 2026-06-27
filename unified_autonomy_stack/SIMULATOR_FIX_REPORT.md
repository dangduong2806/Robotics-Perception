# Báo Cáo Sửa Lỗi & Hướng Dẫn Chạy Simulator (Unified Autonomy Stack)

Tài liệu này tổng hợp toàn bộ các lỗi đã được xử lý để hệ thống giả lập Gazebo (Hospital) có thể hoạt động thành công trên môi trường WSL/Conda, kèm theo giải thích chi tiết và hướng dẫn sử dụng.

---

## 1. Các Thay Đổi Đã Thực Hiện (Changelog)

### 1.1. Chống treo máy & Tràn RAM (OOM) khi Build
- **File thay đổi:** `docker-compose.build.yml`
- **Chi tiết:** Thêm tham số `--parallel-workers 1` và `-j 1` vào các lệnh `colcon build`.
- **Lý do:** Trước đây hệ thống biên dịch song song toàn bộ các package nặng (như `ugv_gz`, `rmf_gz`), ngốn sạch RAM và CPU khiến máy tính bị "treo" (freeze) hoặc văng tiến trình (Out of Memory). Việc ép chạy đơn luồng giúp quá trình build chậm hơn một chút nhưng an toàn 100%.

### 1.2. Sửa lỗi sập `parameter_bridge` (Exit code -11)
- **File thay đổi:** `docker-compose.ugv_sim.yml`
- **Chi tiết:** Bổ sung biến môi trường `LIBGL_ALWAYS_SOFTWARE=1` và `GALLIUM_DRIVER=llvmpipe`.
- **Lý do:** Tiến trình cầu nối (bridge) của ROS 2 bị Segmentation Fault (Lỗi -11) khi cố truy cập vào OpenGL của Card rời (NVIDIA) qua lớp WSL. Chuyển sang vẽ đồ họa bằng phần mềm (Software Rendering) giúp giải quyết triệt để lỗi này.

### 1.3. Bổ sung Bản đồ Bệnh viện (Hospital Map) bị thiếu
- **Thao tác:** Copy toàn bộ thư mục `gazebo_models` (hơn 100 object y tế) và file `hospital.world` từ repo `github920` sang `workspaces/ws_sim/src/subt_cave_sim/`. Sau đó chạy lệnh Build lại `ws_sim`.
- **Lý do:** Mặc định hệ thống VLM gọi bản đồ `hospital`, nhưng trong source code gốc không hề tồn tại file này, khiến Gazebo không tìm thấy file và tự động tắt ngay lập tức (kéo theo sập toàn bộ hệ thống ROS). 

### 1.4. Đồng bộ tên Bản đồ (Map Entity)
- **File thay đổi:** `hospital.sdf` (được đổi tên từ `hospital.world`)
- **Chi tiết:** Đổi thẻ `<world name="world">` thành `<world name="map">`.
- **Lý do:** Script `spawn_model` (code thả robot vào bản đồ) được viết cứng là phải thả vào bản đồ tên là `map`. Nếu không đổi tên, hệ thống thả robot sẽ bị Timeout (hết hạn chờ) và thất bại.

### 1.5. Khắc phục lỗi Crash Giao diện Gazebo (Ogre2)
- **File thay đổi:** `docker-compose.ugv_sim.yml`
- **Chi tiết:** Thêm biến `GZ_GUI_RENDER_ENGINE=ogre` và `IGN_GUI_RENDER_ENGINE=ogre`.
- **Lý do:** Động cơ đồ họa mặc định của Gazebo (Ogre2) không hỗ trợ tốt chế độ khử răng cưa khi chạy phần mềm qua WSL, dẫn đến việc cửa sổ bật lên rồi tắt bụp. Đổi sang động cơ Ogre (bản 1) giúp giao diện khởi chạy ổn định.

### 1.6. Sửa luồng kết nối Màn hình (X11 Display)
- **Thao tác:** Hướng dẫn sử dụng `DISPLAY=:0` thay vì IP mạng.
- **Lý do:** Đi qua IP mạng TCP bị Tường lửa Windows chặn lại. Tận dụng cổng Unix Socket (volume `/tmp/.X11-unix` có sẵn trong Docker) giúp dữ liệu hình ảnh truyền thẳng qua XLaunch mà không bị rớt.

---

## 2. Hướng Dẫn Chạy Chuẩn Nhất

Mỗi khi bạn muốn bật Simulator để test, hãy làm đúng theo các bước này:

**Bước 1:** Bật `XLaunch` trên Windows. Nhớ cấu hình `Display number = 0` và bắt buộc đánh dấu tick vào ô **"Disable access control"**.

**Bước 2:** Mở Terminal của bạn (Conda/Ubuntu), nhập lần lượt các lệnh sau:
```bash
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

# Khởi động hệ thống
docker compose \
  -f docker-compose.ugv_sim.yml \
  -f docker-compose.c2-live.yml \
  --profile launch \
  up --force-recreate ros2_launch_ugv_sim
```
*(Lưu ý: Màn hình ban đầu sẽ đen khoảng 3-5 phút do máy phải nạp hàng nghìn Model 3D y tế vào RAM, hãy kiên nhẫn chờ đợi).*

---

## 3. Cẩm nang quan sát Robot trong Gazebo

Khi màn hình Gazebo đã nạp xong bản đồ, bạn có thể thay đổi góc nhìn như sau:

### 🚁 Góc nhìn Toàn cảnh (Bird's Eye View)
- Mặc định khi mở lên, camera đang ở độ cao 50m nhìn xuống.
- **Thao tác:** Nhấn giữ **Chuột phải** và di chuột để xoay góc nhìn. Cuộn **Con lăn chuột** (Scroll) để zoom cận cảnh hoặc lùi ra xa. Nhấn giữ **Chuột giữa** (hoặc Shift + Chuột trái) để trượt (pan) camera quanh bệnh viện.

### 🚶 Góc nhìn Thứ 3 (Theo sát Robot)
- Ở bảng Menu bên trái màn hình, tìm mục **Entity Tree** (Danh sách vật thể).
- Mở rộng nhánh `map` -> Tìm vật thể mang tên con robot là `smb_arl`.
- Nhấn **Chuột phải** vào chữ `smb_arl` -> Chọn **Follow** (Đi theo).
- Lúc này camera sẽ bị khóa chặt vào con robot. Khi module VLM điều khiển robot chạy đi đâu, camera sẽ bay theo sát phía sau nó y như chơi game nhập vai!

### 👁️ Góc nhìn Thứ Nhất (Mắt của Robot / Camera Stream)
Góc nhìn này giúp bạn thấy chính xác những gì con VLM đang nhìn thấy để phân tích.
1. Nhìn lên góc trên cùng bên phải của Gazebo, có nút biểu tượng 3 dấu chấm dọc (Menu Plugins). Click vào đó.
2. Tìm và chọn Plugin có tên là **"Image Display"** (Hoặc Camera).
3. Một cửa sổ đen nhỏ sẽ hiện ra. Ở khung nhập liệu phía trên cửa sổ đó, nhấn nút làm mới (Refresh) để chọn Topic ảnh.
4. Chọn Topic truyền ảnh của robot (thường là `/camera/image_raw`, `/front_camera/image`, hoặc `/smb_arl/sensors/camera...`).
5. Hình ảnh thực tế từ mắt con robot sẽ stream trực tiếp lên cửa sổ nhỏ này!
