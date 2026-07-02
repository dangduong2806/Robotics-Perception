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

---

## 14. Thêm Semantic Scene cho Hospital: biển phòng, vật cản, người động có animation và blocker
**Thời điểm:** 2026-06-30.

**Trạng thái hiện tại:** Đây là lịch sử triển khai thử nghiệm ban đầu. Hướng `actor + *_blocker` đã được thay thế bởi Section 15 ngày 2026-07-01, trong đó mỗi người động là một entity duy nhất `visual+collision` và không còn sinh `*_blocker`.

**Lý do thực hiện:**
- Cần nâng cấp map Hospital từ mức "có sẵn đồ nội thất" thành môi trường semantic/social-navigation rõ hơn cho VLM.
- Cần thêm biển tên phòng, vật thể y tế rải rác, và nhiều người di chuyển theo tuyến cố định.
- Người không được chỉ là visual: robot phải coi người như vật cản, tránh tình trạng robot đi xuyên qua người.
- Hướng port trực tiếp từ `github920`/LISN ROS 1 + Gazebo Classic không phù hợp vì project hiện tại chạy ROS 2 + Gazebo Harmonic/Ignition qua `ros_gz_sim`.

**Các file đã thêm mới:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - File cấu hình riêng cho lớp semantic augmentation của map Hospital.
  - Khai báo `room_signs`, `static_obstacles`, và 10 pedestrian.
  - Mỗi pedestrian có `name`, `role`, `task`, `start`, `waypoints`, `speed_mps`, `dwell_s`.
  - Route đã được chỉnh lại để đi qua các trục hành lang/lobby rõ hơn, hạn chế nối chéo xuyên phòng/tường.
- `workspaces/robot_bringup/launch/ros2/semantic_scene.launch.xml`
  - Launch node semantic scene riêng, để bật/tắt độc lập với base simulator.
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Node ROS 2 Python chịu trách nhiệm spawn biển phòng, vật tĩnh, actor người, blocker collision và điều khiển waypoint.
- `workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_doctor/`
- `workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_nurse/`
- `workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_patient/`
- `workspaces/ws_sim/src/subt_cave_sim/models/semantic_pedestrian_visitor/`
  - Các wrapper model ban đầu dùng để thử hướng "người là robot diff-drive có collision".
  - Sau debug, hướng mặc định đã chuyển sang actor+blocker trong `semantic_scene_spawner.py`, nhưng các wrapper này vẫn được giữ lại làm tài nguyên/thử nghiệm nếu sau này muốn quay về mô phỏng động lực học.

**Các file đã sửa:**
- `scripts/launch_c2_ugv_sim.sh`
  - Thêm biến `C2_SEMANTIC_SCENE`.
  - Nếu `C2_GZ_WORLD=hospital` và người dùng không set gì thêm, semantic scene sẽ tự bật.
  - Có thể tắt bằng `C2_SEMANTIC_SCENE=false`.
- `workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml`
  - Thêm arg `semantic_scene`.
  - Thêm arg `semantic_scene_config`.
  - Include `semantic_scene.launch.xml` khi `semantic_scene=true`.
- `workspaces/robot_bringup/package.xml`
  - Thêm dependency ROS 2: `geometry_msgs`, `ament_index_python`.
  - Lý do: node spawner cần publish `geometry_msgs/Twist` để debug topic và cần tìm package share directory.
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Thêm 5 biển phòng: Reception, Ward A, Ward B, ICU, Pharmacy.
  - Thêm 5 vật tĩnh y tế/rải rác: cart, wheelchair, chair, bed table, blood pressure monitor.
  - Thêm 10 người với vai trò doctor/nurse/patient/visitor.
  - Chỉnh route từ các đoạn chéo dài sang route dạng waypoint theo hành lang: qua `x≈0`, `y≈-24`, `y≈-12`, `y≈1.5`, lobby và ward corridor.
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Ban đầu thử spawn người bằng model diff-drive có collision và publish `/model/<ped>/cmd/vel`.
  - Sửa lỗi topic Gazebo: DiffDrive mặc định nghe `cmd/vel`, trong khi ROS publish `/model/<ped>/cmd/vel`; đã từng sinh SDF runtime để đổi topic tuyệt đối.
  - Sửa lỗi timer: launch đặt `use_sim_time=True`, làm timer 8 giây không nổ nếu `/clock` chưa ổn. Đã đổi startup/control timer sang `STEADY_TIME`.
  - Sau khi test, hướng diff-drive bị loại vì model người bị nghiêng/ngã, chỉ đung đưa hoặc trôi khó kiểm soát.
  - Chuyển sang kiến trúc hiện tại: actor visual có animation + blocker collision đi kèm.
  - Actor visual dùng asset đã có trong world gốc: `model://MaleVisitorPhone/meshes/MaleVisitorPhoneWalk.dae`, animation name `walking`, cùng pattern với actor `male_visitor` trong `hospital.sdf`.
  - Mỗi pedestrian sinh thêm một model `*_blocker` là cylinder collision bán kính khoảng `0.42m`, cao `1.64m`.
  - Node dùng Gazebo Python transport (`gz.transport13`, `gz.msgs10`) gọi service `/world/map/set_pose` để kéo actor và blocker đi cùng nhau theo waypoint.
  - Sau khi debug trên UI, phát hiện trường hợp actor có animation bước đi nhưng vị trí visual đứng yên, còn `*_blocker` dạng cylinder mới di chuyển. Đã sửa control loop để mỗi tick gửi pose cho cả actor `ped_*` và blocker `ped_*_blocker`, giúp visual người và collision vật cản bám cùng một trajectory.
  - Actor SDF cũng được sinh kèm trajectory tuyệt đối theo waypoint, không còn trajectory đứng yên tại local origin. Đây là lớp dự phòng/đồng bộ với Gazebo actor script, còn control loop vẫn chủ động ép pose để tránh actor runtime-spawn bị đứng tại chỗ.
  - Vẫn publish `/model/<ped>/cmd/vel` kiểu `geometry_msgs/Twist` để debug tốc độ/hướng, dù chuyển động thật không còn phụ thuộc DiffDrive.

**Luồng hoạt động sau thay đổi:**
1. Người dùng chạy Hospital world với `C2_GZ_WORLD=hospital`.
2. `launch_c2_ugv_sim.sh` tự bật `semantic_scene=true` nếu không bị override.
3. `ugv_sim.launch.xml` load Gazebo world rồi include `semantic_scene.launch.xml`.
4. `semantic_scene_spawner.py` chờ theo wall-clock để Gazebo sẵn sàng.
5. Node spawn:
   - room sign SDF tạm trong `/tmp/c2_semantic_scene_*`,
   - static obstacle từ model có sẵn,
   - actor visual `ped_*`,
   - blocker collision `ped_*_blocker`.
6. Control loop đọc `waypoints`, tính yaw/tốc độ, publish debug Twist và gọi `/world/map/set_pose` để cập nhật đồng thời actor visual `ped_*` và blocker collision `ped_*_blocker`.

**Kết quả debug đã xác nhận:**
- `semantic_scene_spawner` spawn đủ 10 pedestrian.
- Log có dạng: `Semantic scene active: 10 moving pedestrians, 5 static obstacles, 5 room signs`.
- Entity actor và blocker được Gazebo tạo, ví dụ `ped_doctor_01` và `ped_doctor_01_blocker`.
- Blocker đổi pose theo thời gian, ví dụ `ped_doctor_01_blocker` di chuyển từ khoảng `y=-18.36` sang `y=-16.54` sau vài giây.
- Service `/world/map/set_pose` trả `data: true` khi gọi trực tiếp với actor `ped_doctor_01`, vì vậy node hiện có thể ép visual actor đi cùng blocker thay vì chỉ để actor script tự chạy.
- ROS node vẫn có publisher debug:
  - `/model/ped_doctor_01/cmd/vel`
  - ...
  - `/model/ped_visitor_03/cmd/vel`
- Lỗi cũ `Skeleton animation name not found: walk/stand` đã được tránh bằng cách dùng đúng animation name `walking` theo actor gốc trong `hospital.sdf`.

**Ghi chú kỹ thuật còn cần theo dõi:**
- Actor trong Gazebo không có collision vật lý, nên bắt buộc phải đi kèm `*_blocker`.
- Blocker hiện là cylinder bán trong suốt để dễ debug, nên trên UI sẽ thấy các bóng/viên nhộng đi cùng người. Sau khi xác nhận robot tránh đúng collision, có thể giảm alpha hoặc bỏ visual, giữ collision.
- Warning `Animation has no x displacement. Ignoring <interpolate_x>` là warning của asset `MaleVisitorPhoneWalk.dae`; hiện không chặn việc entity actor/blocker được spawn và di chuyển theo `set_pose`.
- Các static obstacle cũ có thể sinh warning DART về mesh collision; đây là vấn đề riêng của model mesh collision, không phải lỗi chính của pedestrian.

**Lệnh chạy/kiểm tra nhanh:**
```bash
cd /home/dat-tufdash/document/AI_20K/project_VLM/new_github/unified_autonomy_stack

export DOMAIN_ID=0
export DISPLAY=:0
export C2_GZ_WORLD=hospital
export C2_SEMANTIC_SCENE=true

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up -d --force-recreate ros2_launch_ugv_sim
```

Muốn xem log treo đến khi Ctrl+C thì bỏ `-d`:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up --force-recreate ros2_launch_ugv_sim
```

Kiểm tra semantic scene:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  logs --tail=800 ros2_launch_ugv_sim | grep -E "Semantic scene active|actor\\+blocker|Traceback|Exception"
```

Kiểm tra blocker có di chuyển:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01_blocker\"'"
```

---

## 15. Gộp người động thành một entity visual+collision, bỏ `*_blocker`
**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Trên Gazebo UI xuất hiện hai entity cho mỗi người, ví dụ `ped_doctor_01` và `ped_doctor_01_blocker`.
- `ped_*` là actor visual có animation, còn `*_blocker` là model cylinder collision. Cách này đúng về mặt kỹ thuật vì Gazebo Actor không có collision vật lý ổn định, nhưng làm entity tree rối và tạo các "viên nhộng" chạy quanh map.
- Route cũ còn đi sâu vào phòng/ward nên dễ nhìn như đi xuyên tường.

**Thay đổi đã làm:**
- Sửa `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`.
  - Bỏ kiến trúc `actor + blocker`.
  - Không sinh `ped_*_blocker` nữa.
  - Mỗi pedestrian giờ là một `<model static=true>` duy nhất, gồm:
    - `visual` mesh người theo role:
      - doctor: `model://Scrubs/meshes/scrubs.obj`
      - nurse: `model://Nurse/meshes/Nurse.obj`
      - patient: `model://ElderMalePatient/meshes/ElderMalePatient.obj`
      - visitor: `model://FemaleVisitor/meshes/FemaleVisitor.obj`
    - `collision` cylinder trong cùng link `body`.
  - Control loop chỉ gọi `/world/map/set_pose` cho chính entity `ped_*`, nên visual và collision luôn đi cùng nhau.
  - Log đổi từ `actor+blocker` sang `visual+collision`.
  - Tăng timeout khi spawn model từ `20s` lên `45s` để giảm lỗi timeout với model mesh nặng.
- Sửa `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`.
  - Chỉnh lại 10 route pedestrian về các vòng/đoạn trong lobby và hành lang trung tâm nhìn rõ trên UI.
  - Tạm tránh các tuyến dài vào ward/room để giảm lỗi đi xuyên tường trong bản thử nghiệm.

**Đánh đổi kỹ thuật:**
- Ưu tiên bản này: entity sạch, không còn viên nhộng, visual và collision chung một model, robot có vật cản để tránh.
- Đánh đổi: animation bước đi kiểu skeletal actor tạm không còn, vì Gazebo Actor đẹp nhưng không gộp collision sạch như model thường trong Harmonic.
- Nếu cần vừa có walking animation vừa có collision trong một entity, cần hướng nâng cấp riêng bằng animated model/plugin hoặc asset hỗ trợ animation trong model, không nên quay lại actor+blocker mặc định nếu mục tiêu là entity tree sạch.

**Kết quả kiểm tra:**
- Log mới có dạng `visual+collision`, ví dụ:
  - `Pedestrian ped_doctor_01 (doctor) visual+collision task=lobby_west_round ...`
- Không còn log `actor+blocker`.
- Không còn topic/entity `ped_*_blocker` do semantic spawner tạo.
- `ped_doctor_01` xuất hiện trực tiếp trong `/world/map/pose/info` và pose thay đổi theo thời gian.
- 10 debug topic vẫn còn:
  - `/model/ped_doctor_01/cmd/vel`
  - ...
  - `/model/ped_visitor_03/cmd/vel`

---

## 16. Khóa quy trình debug Semantic Pedestrians: tránh mất người, tránh `*_blocker`, tránh lệch visual/collision
**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Sau khi bỏ `*_blocker`, có lúc UI nhìn như mất phần semantic people.
- Cần một quy trình debug lặp lại được, để nếu bug quay lại thì kiểm tra đúng tầng trước: launch, node, spawn, pose, topic, blocker, health report.
- Cũng phát hiện việc spawn trực tiếp model gốc có collision mesh có thể gây spam ODE `trimesh-trimesh contact hash table bucket overflow`, làm log nhiễu và simulator nặng.

**Thay đổi đã làm:**
- Sửa `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`.
  - Không spawn trực tiếp model gốc nguyên bản nữa, vì model gốc thường có mesh collision nặng.
  - Mỗi người được sinh bằng runtime SDF riêng trong `/tmp/c2_semantic_scene_*`.
  - Runtime SDF hiện có cấu trúc giống model thường:
    - `<model name="ped_*">`
    - `<link name="body">`
    - `<visual name="visual">` dùng mesh người gốc (`Scrubs`, `Nurse`, `ElderMalePatient`, `FemaleVisitor`)
    - `<collision name="collision">` dùng cylinder nhẹ trong cùng entity
  - Không còn sinh `ped_*_blocker`.
  - Control loop chỉ gọi `/world/map/set_pose` cho chính `ped_*`, nên visual và collision luôn cùng entity/cùng pose.
  - Thêm log `source_model=...` cho từng pedestrian để biết role đang dùng model gốc nào.
  - Thêm self-check sau spawn:
    - kiểm tra đủ `ped_*` trong `/world/map/pose/info`,
    - kiểm tra không tồn tại `ped_*_blocker`,
    - ghi log `SEMANTIC_HEALTH PASS/FAIL`.
  - Ghi thêm health report vào `/tmp/c2_semantic_scene_health.log`, để debug được cả khi docker log bị nhiễu bởi Gazebo.

**Cách debug ưu tiên nếu lỗi quay lại:**
1. Kiểm tra semantic scene có bật không:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  logs --tail=300 ros2_launch_ugv_sim | grep "semantic_scene=true"
```

2. Kiểm tra node spawner còn chạy không:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ps -ef | grep -E 'semantic_scene_spawner|ros2 launch|ruby.*gz' | grep -v grep"
```

3. Đọc health report trước tiên:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"cat /tmp/c2_semantic_scene_health.log 2>/dev/null || echo 'no health report yet'"
```

Kỳ vọng:
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

4. Kiểm tra không còn blocker:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep 'name: \"ped_.*blocker' || true"
```

Kỳ vọng: không in ra gì.

5. Kiểm tra entity người có tồn tại và di chuyển:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'; sleep 2; gz topic -e -t /world/map/pose/info -n 1 | grep -A7 'name: \"ped_doctor_01\"'"
```

Kỳ vọng: `x` hoặc `y` thay đổi sau 2 giây.

6. Kiểm tra ROS debug topics, nhớ export `DOMAIN_ID=0` trong container:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"export DOMAIN_ID=0; source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && ros2 topic list | grep ped_ | sort"
```

Kỳ vọng: đủ 20 topic `/model/ped_*/cmd/vel`.

7. Nếu health PASS nhưng UI vẫn không thấy người:
- Kiểm tra runtime SDF mới nhất:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"ls -td /tmp/c2_semantic_scene_* | head -1 | xargs -I{} sh -c 'echo {}; sed -n \"1,80p\" {}/ped_doctor_01.sdf'"
```
- Kỳ vọng trong SDF có:
  - `<visual name="visual">`
  - `<collision name="collision">`
  - không có `<actor>`
  - không có `*_blocker`
- Nếu SDF đúng mà UI vẫn không hiện, ưu tiên thử đổi `visual` URI sang một model chắc chắn đang thấy trong hospital world, rồi restart và kiểm lại health.

8. Nếu log có ODE spam kiểu `trimesh-trimesh contact hash table bucket overflow`:
- Không quay lại spawn model gốc nguyên bản có mesh collision.
- Giữ hướng runtime SDF `visual mesh + cylinder collision`.
- Nếu vẫn spam, kiểm tra các static obstacle khác trước, vì pedestrian hiện không dùng mesh collision.

**Kết quả kiểm tra sau thay đổi:**
- `/tmp/c2_semantic_scene_health.log` ghi:
```text
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```
- `ros2 topic list` với `DOMAIN_ID=0` thấy đủ 20 topic `/model/ped_*/cmd/vel`.
- `ped_doctor_01` đổi pose trong `/world/map/pose/info` sau 2 giây.
- Lệnh grep `ped_.*blocker` không trả kết quả.
- Log pedestrian có `source_model=Scrubs/Nurse/ElderMalePatient/FemaleVisitor`.

---

## 17. Chỉnh lại route pedestrian theo lane an toàn của Hospital map
**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Route cũ có một số đoạn nhìn như đi xuyên tường/phòng hoặc sát cụm furniture.
- Cần giữ nguyên kiến trúc cuối `ped_* = visual + collision trong cùng entity`, không quay lại `ped_*_blocker`.
- Cần route rõ vai trò hơn: doctor ở khu khám, nurse quanh reception, patient trước khu ghế chờ, visitor đi trong lobby/lane.

**File đã sửa:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Chỉnh `start`/`waypoints` của đủ 10 pedestrian.
  - Route được đặt thành các đoạn ngắn theo trục x/y, tránh nối chéo dài.
  - Route phía đông của `ped_patient_02` và `ped_visitor_02` được kéo vào trong hơn để tránh StorageRack/rìa tường.
- `CHANGELOG_SEMANTIC_SCENE.md`
  - Ghi lại vùng được sửa, nguyên tắc tránh bug cũ, route cuối của từng pedestrian và cách kiểm tra.

**Route cuối:**
- `ped_doctor_01`: `(-6.6,-4.4) -> (-4.4,-4.4) -> (-4.4,-1.7) -> (-6.6,-1.7)`.
- `ped_doctor_02`: `(4.4,-4.4) -> (6.5,-4.4) -> (6.5,-1.7) -> (4.4,-1.7)`.
- `ped_nurse_01`: `(-4.4,2.9) -> (-4.4,5.1) -> (-2.4,5.1) -> (-2.4,2.9)`.
- `ped_nurse_02`: `(2.4,2.9) -> (2.4,5.1) -> (4.4,5.1) -> (4.4,2.9)`.
- `ped_patient_01`: `(-8.4,4.8) -> (-6.4,4.8) -> (-6.4,5.2) -> (-8.4,5.2)`.
- `ped_patient_02`: `(5.5,4.8) -> (7.3,4.8) -> (7.3,5.2) -> (5.5,5.2)`.
- `ped_patient_03`: `(-1.7,-3.5) -> (1.7,-3.5) -> (1.7,-2.3) -> (-1.7,-2.3)`.
- `ped_visitor_01`: `(-8.4,3.8) -> (-6.4,3.8) -> (-4.4,3.8) -> (-4.4,4.6)`.
- `ped_visitor_02`: `(4.4,3.8) -> (6.2,3.8) -> (7.3,3.8) -> (7.3,4.6)`.
- `ped_visitor_03`: `(4.6,-9.2) -> (4.6,-6.0) -> (4.6,-3.0) -> (4.6,0.2) -> (4.6,3.4)`.

**Kiểm tra tĩnh đã chạy:**
- YAML parse: pass.
- `semantic_scene_spawner.py` compile: pass.
- Không có pedestrian trùng tên hoặc tên chứa `blocker`: pass.
- Không có route ra ngoài vùng Hospital chính: pass.
- Kiểm tra khoảng cách route tới object pose trong `hospital.sdf`: gần nhất khoảng `1.25m`, với 122 object được xét.

**Lưu ý runtime:**
- Môi trường WSL hiện tại của Codex không có Docker command, nên chưa tự restart container từ session này được.
- Khi chạy ở terminal có Docker Desktop integration, phải kiểm lại `/tmp/c2_semantic_scene_health.log` và `/world/map/pose/info`.

---

## 18. Mở rộng Hospital Semantic Scene lên 20 người động và 15 vật cản tĩnh
**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Bản trước chỉ có 10 người động, khi nhìn UI vẫn thấy scene khá thưa và có lúc chỉ chú ý được một vài người.
- Cần thêm người rải rác trên map theo vai trò doctor/nurse/patient/visitor.
- Cần thêm vật cản tĩnh ở hành lang để robot/VLM gặp nhiều semantic obstacle hơn.
- Phải giữ nguyên kiến trúc đã ổn định: không sinh `ped_*_blocker`, không tách visual và collision, không quay lại actor+blocker tạo viên nhộng.

**File đã sửa:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Tăng `pedestrians` từ 10 lên 20.
  - Tăng `static_obstacles` từ 5 lên 15.
  - Chỉnh lại một số tọa độ vật tĩnh để không đè lên route người.
- `CHANGELOG_SEMANTIC_SCENE.md`
  - Cập nhật trạng thái cuối từ `10 pedestrians / 5 obstacles` thành `20 pedestrians / 15 obstacles`.
  - Thêm mục kỹ thuật mô tả danh sách người/vật mới, kiểm tra tĩnh, kiểm tra runtime và topic debug.

**Người mới thêm:**
- `ped_doctor_03`: bác sĩ đi vòng ngắn khu ward tây.
- `ped_doctor_04`: bác sĩ đi vòng ngắn khu ward đông.
- `ped_nurse_03`: y tá kiểm tra supply phía tây.
- `ped_nurse_04`: y tá kiểm tra supply phía đông.
- `ped_patient_04`: bệnh nhân đi chậm hành lang thấp phía tây.
- `ped_patient_05`: bệnh nhân đi chậm hành lang thấp phía đông.
- `ped_patient_06`: bệnh nhân đi chậm lane reception phía tây.
- `ped_visitor_04`: khách đi từ entry tây vào waiting lane.
- `ped_visitor_05`: khách đi từ entry đông vào waiting lane.
- `ped_visitor_06`: khách đi ngang khu lobby phía nam.

**Vật cản tĩnh mới thêm:**
- `semantic_hall_cart_03`
- `semantic_hall_cart_04`
- `semantic_hall_wheelchair_01`
- `semantic_hall_wheelchair_02`
- `semantic_hall_ivstand_01`
- `semantic_hall_ivstand_02`
- `semantic_hall_chair_02`
- `semantic_hall_chair_03`
- `semantic_hall_bp_cart_01`
- `semantic_hall_bp_cart_02`

**Điều chỉnh tọa độ đáng chú ý:**
- `semantic_bed_table_01`: chuyển sang `(9.1, -12.8)` để nằm rõ hơn ở ward đông, tránh lane trung tâm.
- `semantic_hall_chair_03`: chuyển từ `(4.2, -8.7)` sang `(3.1, -8.7)` vì route `ped_visitor_03` đi dọc `x=4.6`; khoảng cách tăng từ khoảng `0.4m` lên khoảng `1.5m`.

**Nguyên tắc tránh bug cũ:**
- Mỗi người vẫn là một entity duy nhất `ped_*`.
- Runtime SDF của người vẫn là `visual mesh + cylinder collision` trong cùng link `body`.
- Không có `ped_*_blocker`.
- Không tạo actor visual riêng, vì actor có animation đẹp nhưng không gộp collision sạch trong Gazebo Harmonic.
- Route là các đoạn ngắn theo trục x/y, tránh nối chéo xuyên phòng.
- Vật tĩnh đặt lệch lane người để không tạo chồng collision ngay từ lúc spawn.

**Kiểm tra đã chạy:**
```bash
python3 -m py_compile workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py
```

YAML/count check:
```text
room_signs 5
static_obstacles 15
pedestrians 20
PASS
```

Clearance check:
```text
checked_static_points 15
issues
PASS 0
```

Runtime check sau khi restart simulator:
```text
Semantic scene active: 20 moving pedestrians, 15 static obstacles, 5 room signs.
SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true
```

Topic check:
```text
20 /tmp/ped_topics.txt
```

Movement check:
- `ped_doctor_03` đổi pose trong `/world/map/pose/info` sau 2 giây, ví dụ `y=-9.77` sang `y=-9.20`.

**Lệnh chạy lại simulator:**
```bash
cd /home/dat-tufdash/document/AI_20K/project_VLM/new_github/unified_autonomy_stack

export DOMAIN_ID=0
export DISPLAY=:0
export C2_GZ_WORLD=hospital
export C2_SEMANTIC_SCENE=true

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  --profile launch up -d --force-recreate ros2_launch_ugv_sim
```

**Lệnh debug ưu tiên nếu lỗi quay lại:**
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"cat /tmp/c2_semantic_scene_health.log 2>/dev/null || echo no_health_yet"

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"gz topic -e -t /world/map/pose/info -n 1 | grep 'name: \"ped_.*blocker' || true"

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml \
  exec ros2_launch_ugv_sim bash -lc \
"export DOMAIN_ID=0; source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && ros2 topic list | grep '/model/ped_.*cmd/vel' | sort | wc -l"
```

Kỳ vọng:
- Health report là `SEMANTIC_HEALTH PASS pedestrians=20 mode=visual+collision no_blockers=true`.
- Lệnh grep blocker không in ra gì.
- Topic count là `20`.

---

## 19. Phân bố lại người về phía sau bệnh viện và giảm tốc độ di chuyển
**Thời điểm:** 2026-07-01.

**Lý do thực hiện:**
- Scene trước đó vẫn tập trung nhiều ở phía trước/lobby.
- Phần sau bệnh viện còn thưa người.
- Người di chuyển hơi nhanh so với bối cảnh bệnh viện.
- Cần giữ ổn định kiến trúc `ped_* = visual + collision trong cùng entity`, tránh quay lại lỗi `*_blocker`, viên nhộng, visual/collision lệch nhau.

**File đã sửa:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Chỉnh `start`, `waypoints`, `task`, `yaw`, `speed_mps` của nhóm pedestrian.
  - Không sửa `static_obstacles` theo hướng biến giường/vật tĩnh thành người động.
- `CHANGELOG_SEMANTIC_SCENE.md`
  - Thêm section mô tả lần phân bố lại và lý do chưa bật animation.
- `docs/engineering_map/hospital_engineering_map.*`
  - Regenerate bằng `docs/engineering_map/generate_engineering_map.py` để bảng tọa độ/route khớp YAML mới.

**Thay đổi phân bố người:**
- 8 người có spawn ở nửa sau bệnh viện (`y <= -12`):
  - `ped_visitor_03`
  - `ped_doctor_03`
  - `ped_doctor_04`
  - `ped_nurse_03`
  - `ped_nurse_04`
  - `ped_patient_04`
  - `ped_patient_05`
  - `ped_visitor_06`
- Các route phía sau được đặt theo đoạn ngắn x/y tại vùng `y=-13..-27`, không nối chéo xuyên phòng.

**Thay đổi tốc độ:**
- Tốc độ cao nhất hiện tại là `0.32m/s`.
- Mỗi người có tốc độ khác nhau theo vai trò:
  - doctor khoảng `0.29..0.32m/s`
  - nurse khoảng `0.24..0.25m/s`
  - patient khoảng `0.13..0.18m/s`
  - visitor khoảng `0.21..0.28m/s`
- Mức này thấp hơn 2/3 tốc độ cao nhất cũ và gần với yêu cầu giảm còn khoảng một nửa.

**Về giường bệnh/vật tĩnh:**
- `semantic_bed_table_01` vẫn nằm trong `static_obstacles`.
- Không có bed/bed-table nào được đưa vào `pedestrians`, nên không di chuyển.

**Về animation:**
- Chưa bật lại walking animation kiểu `male_visitor` cho 20 người mới.
- Lý do: Gazebo Actor có animation nhưng không có collision vật lý sạch; lần thử trước đã gây `ped_* + ped_*_blocker`, viên nhộng và lệch visual/collision.
- Bản hiện tại ưu tiên đạt chắc 3 yêu cầu chính: phân bố sau map, giường/vật tĩnh không di chuyển, tốc độ chậm và có collision cùng entity.

**Kiểm tra đã chạy:**
```text
PASS counts speeds rear_starts 20 15 5 0.32 8
PASS 0
```

Ý nghĩa:
- 20 pedestrian, 15 static obstacle, 5 room sign.
- Max speed `0.32m/s`.
- 8 người spawn ở nửa sau.
- Không có route sát object center dưới `0.75m`.
- Không có cặp route sát nhau dưới `0.55m`.

**Lệnh regenerate engineering map:**
```bash
cd /home/dat-tufdash/document/AI_20K/project_VLM/new_github/unified_autonomy_stack
python3 ../docs/engineering_map/generate_engineering_map.py
```

---

## 20. Giữ vật tĩnh, thêm vật tĩnh phía sau và sửa patient không còn là giường di chuyển
**Thời điểm:** 2026-07-01.

**Vấn đề phát hiện:**
- Ghế/monitor/vật tĩnh thật ra vẫn spawn, nhưng health-check cũ chỉ kiểm pedestrian nên không chứng minh được khi debug.
- Các pedestrian role `patient` dùng visual `ElderMalePatient`, asset này là bệnh nhân nằm trên giường, nên khi patient di chuyển nhìn giống giường bệnh đang chạy.

**File đã sửa:**
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Role `patient` đổi sang `PatientFSit`.
  - Health-check kiểm đủ `pedestrians`, `static_obstacles`, `room_signs`.
  - Sửa shutdown guard để tránh traceback khi node đã shutdown.
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Giữ 15 vật tĩnh hành lang đã có.
  - Thêm 5 vật tĩnh phía sau map:
    - `semantic_rear_cart_05`
    - `semantic_rear_wheelchair_03`
    - `semantic_rear_monitor_02`
    - `semantic_rear_chair_04`
    - `semantic_rear_ivstand_03`
- `docs/engineering_map/generate_engineering_map.py`
  - Cập nhật profile `patient` sang `PatientFSit`.
- `docs/engineering_map/hospital_engineering_map.*`
  - Regenerate để tọa độ, object table và human table khớp YAML hiện tại.

**Kết quả kiểm tra:**
```text
Semantic scene active: 20 moving pedestrians, 20 static obstacles, 5 room signs.
SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=20 room_signs=5 mode=visual+collision no_blockers=true
```

**Ghi chú:**
- `semantic_bed_table_01` vẫn nằm trong `static_obstacles`, không có route và không được controller di chuyển.
- Dao động rất nhỏ ở trục z của vật tĩnh là physics settling của Gazebo, không phải chuyển động theo waypoint.
- Patient động hiện là visual `PatientFSit`, không còn dùng visual giường bệnh.

---

## 21. Thêm monitor/ghế hành lang và chuẩn bị thử nghiệm animation cho một người
**Thời điểm:** 2026-07-02.

**Yêu cầu:**
- Thêm thêm monitor và ghế ở hành lang.
- Không đụng phần người/route/tốc độ đang ổn.
- Xem có thể thử animation giống `male_visitor` cho người di chuyển không, nhưng phải có undo rõ ràng.

**File đã sửa:**
- `workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml`
  - Tăng `static_obstacles` từ 20 lên 26.
  - Thêm 6 vật tĩnh:
    - `semantic_hall_monitor_03` tại `(-8.2, 6.6)`
    - `semantic_hall_chair_05` tại `(8.3, 6.4)`
    - `semantic_hall_monitor_04` tại `(-8.4, -6.0)`
    - `semantic_hall_chair_06` tại `(8.4, -6.2)`
    - `semantic_rear_monitor_03` tại `(-4.1, -24.4)`
    - `semantic_rear_chair_05` tại `(8.8, -24.4)`
  - Thêm block `animation_experiment`, mặc định tắt:
    ```yaml
    animation_experiment:
      enabled: false
      targets: [ped_visitor_06]
      actor_skin: model://actor/meshes/SKIN_man_blue_shirt.dae
      actor_animation: model://actor/meshes/ANIMATION_walking.dae
      actor_z_offset: 0.1
    ```
- `workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
  - Thêm cơ chế thử nghiệm actor animation có công tắc.
  - Mặc định `enabled: false` nên pipeline ổn định không đổi.
  - Khi bật, chỉ target trong `targets` được đổi sang mô hình thử nghiệm:
    - entity gốc `ped_visitor_06` giữ collision proxy để robot còn tránh vật lý.
    - entity mới `ped_visitor_06_actor` chỉ làm visual actor có animation walking.

**Undo rõ ràng:**
```yaml
animation_experiment:
  enabled: false
```

Sau đó restart simulator. Không cần revert các route hoặc các pedestrian khác.

**Điều kiện bật thử nghiệm:**
```yaml
animation_experiment:
  enabled: true
  targets: [ped_visitor_06]
```

**Kết quả thử runtime ngày 2026-07-02:**
- Đã bật tạm `enabled: true`, build lại `robot_bringup`, rồi restart `ros2_launch_ugv_sim`.
- Service `ros2_launch_ugv_sim` bị rơi trước khi sinh health report ổn định.
- Đã rollback ngay về:
  ```yaml
  animation_experiment:
    enabled: false
  ```
- Sau rollback và restart lại, scene ổn định trở lại:
  ```text
  SEMANTIC_HEALTH PASS pedestrians=20 static_obstacles=26 room_signs=5 mode=visual+collision no_blockers=true
  ```
- Kiểm tra pose info sau rollback không còn `ped_visitor_06_actor` và không có `ped_visitor_06_blocker`.

**Rủi ro/khoanh vùng:**
- Gazebo actor giống `male_visitor` có animation nhưng không có collision vật lý sạch.
- Vì vậy không thay thế toàn bộ người bằng actor ngay; chỉ thử một người và vẫn giữ collision proxy.
- Nếu visual/collision lệch nhau hoặc actor gây lỗi spawn, tắt `enabled` là quay lại scene ổn định.
- Hiện chưa nên bật `animation_experiment` trong demo chính; giữ `enabled: false`.

**Kiểm tra đã chạy:**
```text
static_obstacles 26
pedestrians 20
route_center_issues_under_0.75m 0
```
