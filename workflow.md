[Gazebo / Hospital World + Robot smb_arl]
Input:
  - Môi trường 3D bệnh viện
  - Robot ground smb_arl
  - LiDAR
  - Camera RGB/Depth
  - Odom/TF

Output:
  - Point cloud LiDAR: /smb_arl/lidar/points
  - Ảnh RGB: /smb_arl/cam/rgb
  - Depth image / depth point cloud: /smb_arl/cam/depth, /smb_arl/cam/pc
  - Pose robot: /smb_arl/odom
  - TF: /tf

Nguồn:
  (workspaces/ws_sim/src/ugv_gz/)
  (robots/smb_arl/model.sdf)
  (docker-compose.ugv_sim.yml)

        →
[ROS COMMUNICATION LAYER]
Input:
  - Toàn bộ sensor topics từ Gazebo
  - /clock
  - /tf
  - /smb_arl/odom
  - /smb_arl/lidar/points
  - /smb_arl/cam/rgb
  - /smb_arl/cam/depth

Output:
  - Các topic được phân phối cho perception, VLM, planning, navigation
  - Bridge ROS1 ↔ ROS2 nếu planner dùng ROS1

Nguồn:
  (docker-compose.ugv_sim.yml)
  (ros2_launch_ros1_bridge)
  (ros1_launch_roscore)

        →
[PERCEPTION: GEOMETRIC + SEMANTIC]
Input:
  - Point cloud thô từ LiDAR: /smb_arl/lidar/points
  - Odom robot: /smb_arl/odom
  - TF giữa robot, LiDAR, camera: /tf
  - Ảnh RGB: /smb_arl/cam/rgb
  - Depth hoặc camera point cloud: /smb_arl/cam/depth, /smb_arl/cam/pc

Processing:
  - Làm thưa point cloud
  - Xây bản đồ vật cản hình học
  - Object detection trên ảnh RGB
  - VLM hiểu ngữ cảnh: cửa, người, giường bệnh, xe đẩy, hành lang, vật cản
  - Gắn nhãn ngữ nghĩa vào không gian 3D bằng point cloud/depth

Output:
  - Point cloud nhẹ hơn: /smb_arl/lidar/points_downsampled
  - Map vật cản
  - Danh sách vật thể: person, bed, door, cart, chair, corridor...
  - Vị trí 3D của vật thể
  - Semantic map: khu vực nào là hành lang, cửa, vật cản, vùng cần tránh
  - Câu trả lời VQA nếu có câu hỏi từ user

Nguồn:
  (workspaces/robot_bringup/scripts/pc_sparsify.py)
  (workspaces/ws_mimosa/src/mimosa/)
  (workspaces/ws_vlm/src/detection_vlm/)

        →
[PLANNING]
Input:
  - Pose hiện tại của robot: /smb_arl/odom
  - Point cloud/map vật cản: /smb_arl/lidar/points_downsampled
  - Semantic objects từ VLM/object detection
  - Mục tiêu nhiệm vụ: đi tới phòng, khám phá hành lang, tránh người, kiểm tra khu vực
  - Ràng buộc ground robot: kích thước xe, bán kính an toàn, không đi xuyên tường, không đi vào vùng cấm

Processing:
  - Xây local graph quanh robot
  - Xây global graph vùng đã biết
  - Loại bỏ vùng có vật cản hình học
  - Ưu tiên đường phù hợp ngữ nghĩa, ví dụ:
      tránh người
      tránh xe đẩy
      ưu tiên hành lang
      không chắn cửa
      không đi vào khu vực nguy hiểm
  - Chọn path tiếp theo

Output:
  - Đường đi robot cần bám theo: /gbplanner_path
  - Target waypoint tiếp theo
  - Có thể kèm semantic cost, ví dụ vùng đông người có cost cao hơn

Nguồn:
  (workspaces/ws_gbplanner/src/exploration/)
  (workspaces/ws_gbplanner/src/mapping/)
  (workspaces/ws_gbplanner/src/misc/)

        →
[NAVIGATION / CONTROL]
Input:
  - Đường đi từ planner: /gbplanner_path
  - Pose hiện tại: /smb_arl/odom
  - TF robot
  - Ràng buộc vận tốc của ground robot

Processing:
  - Bám đường bằng controller
  - Tính robot cần tiến bao nhiêu, quay bao nhiêu
  - Chuyển path thành vận tốc thực thi

Output:
  - Lệnh vận tốc cho robot: /smb_arl/cmd/vel
  - linear.x: tốc độ tiến/lùi
  - angular.z: tốc độ quay trái/phải

Nguồn:
  (workspaces/ws_sim/src/ugv_gz/path_tracker.py)

        →
[ROBOT EXECUTION]
Input:
  - Lệnh vận tốc: /smb_arl/cmd/vel

Processing:
  - Gazebo áp vận tốc lên robot smb_arl
  - Robot di chuyển trong môi trường bệnh viện
  - LiDAR/camera/odom cập nhật theo vị trí mới

Output:
  - Pose mới: /smb_arl/odom
  - Point cloud mới: /smb_arl/lidar/points
  - Ảnh mới: /smb_arl/cam/rgb
  - Depth mới: /smb_arl/cam/depth

Nguồn:
  (workspaces/ws_sim/src/ugv_gz/)