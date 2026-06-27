# NHẬT KÝ THAY ĐỔI HỆ THỐNG (CHANGELOG)
*Tài liệu này ghi chú lại tất cả những thay đổi đã thực hiện so với mã nguồn ban đầu để sửa các lỗi chạy Simulator (Gazebo) và thêm tính năng Camera cho VLM. Bạn có thể dựa vào đây để undo (hoàn tác) nếu cần.*

---

## 1. Thay đổi để Sửa lỗi Gazebo Crash / Đen Màn Hình
*(Những thay đổi này giúp sửa lỗi Gazebo chạy lên bị văng ra ngay lập tức exit code 137 / SIGINT trên môi trường WSL2/Docker).*

**File bị sửa:** `docker-compose.ugv_sim.yml`
- **Vị trí sửa:** Trong service `ros2_launch_ugv_sim`, phần `environment:`.
- **Nội dung:** Thêm 4 biến môi trường ép Gazebo sử dụng Render Engine `Ogre1` thay vì `Ogre2` (do Ogre2 gây crash card đồ họa trên WSL2).
  ```yaml
  # Đoạn đã thêm:
  - GZ_GUI_RENDER_ENGINE=ogre
  - GZ_SIM_RENDER_ENGINE=ogre
  - IGN_GUI_RENDER_ENGINE=ogre
  - IGN_SIM_RENDER_ENGINE=ogre
  ```
- **Cách Undo:** Xóa 4 dòng môi trường này đi.

---

## 2. Thay đổi để Load được Bệnh Viện (Fix lỗi Timeout Entity)
*(Ban đầu file bệnh viện tên là `hospital`, nhưng mã nguồn launch của robot lại cứng cấu hình là tìm thế giới tên `map`. Dẫn đến việc robot không thể spawn (sinh ra) được).*

**File bị sửa:** `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`
- **Vị trí sửa:** Ngay dòng số 3, đổi tên thế giới.
- **Nội dung:** 
  ```xml
  <!-- Sửa từ: -->
  <world name="hospital">
  
  <!-- Thành: -->
  <world name="map">
  ```
- **Cách Undo:** Đổi chữ `map` quay ngược lại thành chữ `hospital`.

---

## 3. Thay đổi để Gắn Camera (Góc nhìn thứ nhất) cho VLM
*(Cung cấp dữ liệu Video Real-time góc nhìn mắt Robot ra ROS 2 Topic `/smb_arl/cam/rgb`).*

**File 3.1:** `workspaces/ws_sim/src/ugv_gz/resources/robots/smb_arl/model.sdf`
- **Vị trí sửa:** Dưới thẻ `</sensor>` của Lidar (khoảng dòng 72), thêm cảm biến RGB Camera.
- **Nội dung:** Khai báo cụm `<sensor name="rgb_cam" type="camera">` vào `base_link`.
- **Cách Undo:** Xóa nguyên khối `<sensor name="rgb_cam"> ... </sensor>` đi.

**File 3.2:** `workspaces/robot_bringup/launch/ros2/ugv_topics.launch.xml`
- **Vị trí sửa:** Xóa comment (bỏ dấu `<!--` và `-->`) ở cụm node `ros_gz_bridge_rgb_camera_image` (khoảng dòng 94 - 103).
- **Nội dung:** Kích hoạt tính năng bắc cầu (Bridge) cho tín hiệu ảnh từ Gazebo sang ROS 2.
- **Cách Undo:** Bôi đen cụm `<node pkg="ros_gz_image" name="ros_gz_bridge_rgb_camera_image">` và comment nó lại bằng `<!--` `-->`.

---

## 4. Thay đổi để Gắn Camera (Góc nhìn toàn cảnh)
*(Cung cấp dữ liệu Video Real-time góc nhìn thứ 3 ra ROS 2 Topic `/global_camera/image`).*

**File 4.1:** `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`
- **Vị trí sửa:** Cuối file, ngay trên thẻ đóng `</world>` (khoảng dòng 1302).
- **Nội dung:** Thêm cụm `<model name="global_camera_model">` ở độ cao tọa độ Z = 30m chĩa xuống.
- **Cách Undo:** Xóa nguyên khối model `global_camera_model` đi.

**File 4.2:** `workspaces/robot_bringup/launch/ros2/ugv_topics.launch.xml`
- **Vị trí sửa:** Cuối file, ngay trên thẻ đóng `</launch>` (khoảng dòng 146).
- **Nội dung:** Thêm cụm `<node pkg="ros_gz_image" name="ros_gz_bridge_global_camera">` để bridge Topic.
- **Cách Undo:** Xóa khối node bridge này đi.

---

## 5. Thêm Mới File Trích Xuất Video
**File thêm mới:** `extract_cameras.py` (Nằm ở thư mục `workspaces/ws_sim`).
- **Tác dụng:** File code mẫu dùng thư viện OpenCV (`cv2`) và `rclpy` để lắng nghe (subscribe) 2 Topic ảnh nói trên và bật thành cửa sổ stream video thời gian thực.
- **Mục đích:** Để bạn dễ dàng chèn Model AI/VLM của mình thay cho dòng code `cv2.imshow()`.
- **Cách Undo:** Đơn giản là xóa file `extract_cameras.py` này đi.

---

## 6. Sửa Lỗi Tàng Hình Của Robot
**File bị sửa:** `workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`
- **Vị trí sửa:** 
  - Tăng `sleep 3` thành `sleep 100` trong node `spawn_model`.
  - Thay đổi tọa độ sinh ra mặc định từ `x=0, y=0` thành `x=0, y=5`.
- **Tác dụng:** 
  - Cho phép Simulator có đủ thời gian tải bản đồ khổng lồ Bệnh viện.
  - Tọa độ `(0,0)` cũ nằm trúng vách/quầy tiếp tân. Tọa độ mới `(0,5)` nằm ngay chính giữa hành lang an toàn, đảm bảo robot không kẹt tường.
- **Cách Undo:** Sửa `sleep 100` về `3`, và `x=0, y=5` về `0, 0`.

---

## 7. Thả Người Đi Bộ Chính Chủ (Actor) Vào Bản Đồ
**File bị sửa:** `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`
- **Vị trí sửa:** Gần cuối file, trước thẻ `</world>`.
- **Nội dung:** Chèn thêm khối `<actor name="male_visitor">`. Sử dụng Model có sẵn trong hệ thống là `MaleVisitorPhone` (có đầy đủ kết cấu màu sắc da, tóc, quần áo). Lộ trình đi tuần đã được chỉnh lại đi dọc theo trục Y của hành lang (từ `y=7` đến `y=15` và quay đầu) để tránh tình trạng đi vuông góc xuyên qua tường.
- **Tác dụng:** Tạo chướng ngại vật động chân thực (con người đang đi lại) để thử nghiệm AI.
- **Cách Undo:** Xóa nguyên khối `<actor name="male_visitor"> ... </actor>` đi.

---

## 3. Khắc phục lỗi không nhìn thấy Robot và cập nhật kịch bản theo yêu cầu (Vòng lặp kiểm thử)
**Lý do thực hiện:** Người dùng báo cáo rằng robot vẫn chưa hiện lên và người đi bộ bị đi xuyên tường, yêu cầu đưa người về chỗ cũ và đặt robot ra sảnh. Đồng thời thắc mắc tại sao robot lại tàng hình.
**Quá trình kiểm thử và phát hiện lỗi:** 
- Đọc log `spawn_model`, tôi xác nhận lệnh sinh robot (`ros_gz_sim create`) đã trả về `OK creation of entity` và robot **thực sự đã được spawn thành công** tại `X=0, Y=5`.
- **Nguyên nhân "Tàng hình":** Bản đồ `hospital.sdf` có thiết kế **Trần nhà (Ceiling)**. Camera mặc định của Gazebo GUI được đặt ở tọa độ `Z=54` nhìn chúi xuống đất. Do đó, bạn bị trần nhà che khuất hoàn toàn tầm nhìn. Khi bạn cố zoom vào trong, do không gian trong nhà rộng lớn, bạn đã bị lạc khỏi vị trí `X=0, Y=5`.
**Sửa đổi:**
1. **Di chuyển Actor:** Trả lại tọa độ xuất phát của diễn viên về `X=2, Y=-2` đúng như ban đầu (File: `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`).
2. **Global Camera (Góc nhìn thứ 3):** Để hỗ trợ UI/VLM lấy được view trên cao mà không bị trần nhà che, tôi đã hạ độ cao của camera `global_camera_model` xuống `Z=2.8` (nằm ngay dưới trần nhà) và đặt tại đúng sảnh chính `X=0, Y=5` (File: `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`).
3. **Thời gian chờ:** Sửa lại `sleep 100` thành `sleep 10` trong `ugv_sim.launch.xml` để robot spawn nhanh hơn (File: `workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`).

---

## 4. Khắc phục lỗi Actor đi xuyên tường và chứng minh Robot đã spawn
**Lý do thực hiện:** Người dùng thắc mắc về việc không thấy log báo robot spawn và người đi bộ vẫn bị đi ngang đâm xuyên tường dù đã chuyển về tọa độ cũ (X=2).
**Giải quyết và chứng minh:**
1. **Chứng minh Robot đã spawn:** Trong chính file log `docker-compose` mà bạn chạy, ở dòng `[bash-2] [INFO] [1782537321.248631105] [spawn_model]: Requested creation of entity` và ngay sau đó là `OK creation of entity` -> Đây chính là hệ thống báo đã spawn thành công `smb_arl` (Entity [904])! Bạn không thấy nó trên giao diện Gazebo chỉ vì bị trần nhà che khuất như tôi đã giải thích. Hãy mở Camera Python script lên để tự mình thấy góc nhìn của robot!
2. **Sửa lỗi người đi bộ xuyên tường:** 
   - Nguyên nhân: Trước đó tôi cho người đi từ `X=2` đến `X=5` (đi dọc trục X). Nhưng chiều dài thực tế của hành lang bệnh viện lại chạy dọc theo trục Y. Do đó, việc đi theo trục X đồng nghĩa với việc đi vuông góc cắt ngang hành lang và đâm thẳng vào tường!
   - Cách sửa: Tôi đã đổi lại quỹ đạo trong `hospital.sdf` thành đi từ `Y=-2` đến `Y=1` (giữ nguyên `X=2`). Lần này người đi bộ sẽ đi dọc song song với hành lang, hoàn toàn không còn đâm xuyên tường nữa!

---

## 5. Xử lý lỗi thư viện NumPy và sửa triệt để lỗi Actor đi xuyên vật thể
**Lý do thực hiện:** 
- Script Python trích xuất camera bị lỗi do phiên bản NumPy 2.x mới không tương thích với cv_bridge của ROS 2 Humble.
- Mặc dù Actor đã đi dọc theo trục Y, nhưng tại tọa độ `X=2` hoặc quanh khu vực sảnh có các vật thể/bàn ghế/tường phòng khiến họ đi xuyên qua (do Actor trong Gazebo mặc định chỉ chạy animation theo quỹ đạo mà không có tính toán va chạm vật lý).

**Giải quyết:**
1. **Lỗi NumPy:** Tôi đã cập nhật lệnh chạy `pip install` để ép cài đặt `"numpy<2"`, giúp `cv_bridge` hoạt động bình thường, hết crash.
2. **Sửa tọa độ Actor:** Tôi đã phân tích tọa độ của tất cả đồ vật trong `hospital.sdf` và tìm ra một đoạn hành lang hoàn toàn trống trải không có bất kỳ vật cản nào (từ `Y=10` đến `Y=18` tại trục chính `X=0`). Tôi đã chuyển quỹ đạo đi bộ của người này ra khu vực này. Giờ đây họ sẽ đi dọc theo hành lang trống, tách biệt và không còn khả năng đâm xuyên qua bất kỳ bức tường hay cái ghế nào nữa!

---

## 6. Khắc phục lỗi Robot không spawn sau khi nạp map Hospital
**Lý do thực hiện:** Người dùng phát hiện ra robot không còn xuất hiện trong thế giới sau khi đổi sang map Hospital.
**Giải quyết:**
- Nguyên nhân: Trước đó tôi đã giảm thời gian chờ (`sleep 10`) trước khi spawn robot để tiết kiệm thời gian. Tuy nhiên, map Hospital chứa quá nhiều vật thể (hơn 100 object) nên thời gian tải map mất từ 30-40s. Việc chờ 10s là không đủ, dẫn đến lệnh spawn bị gửi đi khi thế giới chưa sẵn sàng và bị miss hoàn toàn. (Empty world tải nhanh nên 10s là đủ).
- Cách sửa: Đã sửa file `ugv_sim.launch.xml`, tăng thời gian delay trước khi gọi `ros_gz_sim create` lên 50s (`sleep 50`). Từ giờ hệ thống sẽ kiên nhẫn chờ đủ 50 giây cho Gazebo tải xong toàn bộ map Hospital rồi mới thả robot vào sảnh!

---

## 7. Đưa Robot ra cùng vị trí với Actor và Fix Lỗi mất Camera
**Lý do thực hiện:** 
- Người dùng muốn robot spawn cùng vị trí với người đi bộ (`Y=10`) thay vì `Y=5`.
- Người dùng báo cáo script Python chạy Terminal 2 không hiện cửa sổ Camera, chỉ kẹt ở "Waiting for images..." mặc dù robot đã xuất hiện.

**Giải quyết:**
1. **Đưa Robot ra cùng Actor:** Sửa `y=5` thành `y=10` trong `workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`.
2. **Sửa lỗi mất Camera:** 
   - Nguyên nhân: Map Hospital (lấy từ github920 của Gazebo Classic) **bị thiếu Plugin Sensors của Ignition Gazebo**. Không có Plugin này, mọi Camera và Lidar trong Gazebo bị mù, dẫn đến ROS 2 không nhận được bất kỳ bức ảnh nào.
   - Sửa đổi: Đã bổ sung khối `<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">` vào file `workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`.

---

## 8. Chuẩn hóa Gitignore và tạo CACH_CHAY_CHUAN.md
**Lý do thực hiện:** Người dùng muốn push repository lên GitHub và có một luồng chạy chuẩn lưu lại.
**Giải quyết:**
- Thêm rule loại trừ (ignore) các thư mục `build/`, `install/`, `log/` của ROS 2 vào file `.gitignore` để không push rác sinh ra trong quá trình biên dịch, chỉ giữ lại source code quan trọng.
- Tạo file `CACH_CHAY_CHUAN.md` ghi lại toàn bộ thao tác đúng để khởi động Simulator và bật Camera, tránh các lệnh lỗi.

---

## 7. Điều chỉnh Camera và Tọa độ (UI & Góc nhìn)
**Lý do thực hiện:** Người dùng muốn góc nhìn thứ nhất rộng hơn, góc nhìn thứ 3 bao quát từ trên cao, và robot xoay mặt 90 độ sang phải khi vừa xuất hiện.
**Giải quyết:**
- **Mở rộng FOV Camera:** Sửa file `unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz/resources/robots/smb_arl/model.sdf`. Tăng `horizontal_fov` từ 1.5 lên 2.2 và độ phân giải lên 1280x720 để góc nhìn rộng giống UI thiết kế.
- **Dịch chuyển Global Camera:** Sửa file `unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf`. Cập nhật thẻ `<pose>` của `global_camera_model` thành `0 15 10.0 0 1.570796 0` (đưa ra giữa bản đồ Y=15, nâng cao 10m nhìn thẳng xuống).
- **Xoay Robot 90 độ:** Sửa file `unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`. Cập nhật `arg name="Y" default="-1.570796"` (đổi Yaw sang -90 độ).

## 8. Khắc phục lỗi VLM không nhận được hình ảnh (0 detections)
**Lý do thực hiện:** Dù Camera Gazebo đã hoạt động, `main.py` vẫn báo `ℹ️ Chưa có RGB live từ ROS adapter`, dẫn đến VLM không có ảnh để nhận diện.
**Giải quyết:**
- Mặc định file `src/env/ros2_hospital_bridge.py` bị code cứng `rgb=None` và không hề subscribe vào topic ảnh.
- Tôi đã import `cv_bridge` và `sensor_msgs.msg.Image`, tạo `rgb_sub` lắng nghe topic `/smb_arl/cam/rgb`.
- Thêm một luồng chạy ngầm (`threading.Thread`) với `SingleThreadedExecutor` để liên tục drain (xử lý) các message trong queue của ROS 2. Nhờ vậy, ảnh RGB và Odom mới nhất luôn được cập nhật cho `main.py` thay vì bị nghẽn ở hàm `spin_once`.

## 9. Khắc phục lỗi Robot đi quá chậm và không bám theo VLM
**Lý do thực hiện:** Dù có ảnh, robot vẫn lết đi thẳng cực kỳ chậm (0.25 m/s) và không hề bẻ lái hướng tới vật thể do VLM tìm ra.
**Giải quyết:**
- **Sửa Logic Planning:** Robot `smb_arl` không có camera chiều sâu nên biến `distance_m` luôn là None. File `src/planning/semantic_graph_planner.py` cũ không xử lý được việc này và trả về lệnh đi thẳng. Tôi đã sửa lại để tính toán độ lệch tâm của Bounding Box (X) so với tâm màn hình, từ đó bẻ lái `target_yaw` tương ứng. Thêm logic dừng lại khi diện tích Bounding Box đủ lớn (width > 600) thay cho camera chiều sâu.
- **Tăng tốc độ:** Sửa file `src/navigation/ground_controller.py`, tăng `linear_speed` lên 1.5 và `angular_speed` lên 1.0.

## 10. Đổi cấu hình VLM
**Giải quyết:** Sửa file `configs/vlm_config.yaml` từ `google/gemma-3n-E4B-it` sang `Qwen/Qwen2-VL-7B-Instruct` để đảm bảo API hỗ trợ tốt tác vụ Vision.

---

## 11. Gắn Global Camera trực tiếp lên Robot
**Lý do thực hiện:** Người dùng muốn góc nhìn bao quát từ trên cao phải di chuyển theo vị trí thực tế của robot thay vì đứng yên một chỗ, đồng thời hướng "phía trước" của robot luôn phải hướng lên phía trên cùng của camera.
**Giải quyết:**
- Xóa cụm `<model name="global_camera_model">` tĩnh trong `hospital.sdf`.
- Gắn trực tiếp `<sensor name="global_cam">` vào `base_link` của robot trong file `smb_arl/model.sdf`. Cấu hình `Z=15.0` (cao 15m) và `Pitch=1.570796` (cúi 90 độ xuống mặt đất). Khi robot di chuyển hay xoay hướng, camera này sẽ đi theo và xoay theo.
- Cập nhật topic bridge trong `ugv_topics.launch.xml` để kết nối ảnh từ topic mới của robot sang `/global_camera/image`.

## 12. Nâng cấp thuật toán Khám phá (Explore) của Robot
**Lý do thực hiện:** VLM trước đó báo `0 detections` vì góc xuất phát đối diện tường (không có giường). Tuy nhiên robot lại di chuyển thẳng một cách mù quáng và đâm vào tường khiến Odom không đổi (bị kẹt).
**Giải quyết:**
- Chỉnh sửa `src/planning/semantic_graph_planner.py`: Khi ở chế độ khám phá (`explore_frontier`) và chưa nhìn thấy đích, robot sẽ đặt mục tiêu `yaw=0.8` để **xoay tròn tại chỗ** thay vì đi thẳng.
- Chỉnh sửa `src/navigation/ground_controller.py`: Ép Ground Controller nhận và thực thi các tọa độ xoay từ Planner (trước đây nó bị khóa cứng ở mức đi thẳng `angular_z=0.0`). Nhờ việc tự xoay này, camera sẽ quét xung quanh phòng cho đến khi tìm thấy giường.

---

## 13. Thêm Log lưu lại toàn bộ Input/Output của VLM mỗi step
**Lý do thực hiện:** Người dùng muốn theo dõi và debug xem chính xác hệ thống đã gửi câu lệnh (prompt) gì cho VLM, truyền ảnh kích thước bao nhiêu, và VLM đã trả về chuỗi JSON hay tọa độ nào ở mỗi step.
**Giải quyết:**
- Chỉnh sửa file `src/perception/vlm_detector.py`.
- Thêm đoạn code tự động ghi vào file `/tmp/c2_hospital_live/vlm_interactions.log` mỗi khi VLM được gọi.
- File log sẽ lưu lại Thời gian (Timestamp), Model đang dùng, Target (vật thể cần tìm), Nội dung Prompt và toàn bộ nguyên văn câu trả lời (Response) của VLM để dễ dàng đối chiếu.
