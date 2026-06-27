# Hướng dẫn chạy Simulation C2-Live (Đã chuẩn hóa)

File này lưu lại toàn bộ các bước chạy chuẩn, không bị lỗi, để máy khác có thể chạy một luồng thông suốt từ đầu đến cuối.

## 1. Mở Terminal 1: Chạy Simulator và Spawn Robot
Chạy lệnh sau tại thư mục `unified_autonomy_stack`:

```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim
```

**Lưu ý:** 
- Map Hospital rất nặng, lệnh spawn robot đã được cấu hình delay 100 giây. Bạn hãy kiên nhẫn đợi đến khi thấy dòng `[spawn_model]: Requested creation of entity` hiện ra trong log. Lúc đó robot đã được đặt thành công vào sảnh bệnh viện (cùng vị trí với người đi bộ).

## 2. Mở Terminal 2: Xem Camera
Mở một terminal mới, chui vào thư mục `unified_autonomy_stack` và chạy lệnh sau để bật 2 cửa sổ Camera (từ góc nhìn Robot và góc nhìn từ trên cao):

```bash
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' opencv-python && python3 /workspace/src/C2-App-139/unified_autonomy_stack/workspaces/ws_sim/extract_cameras.py"
```

**Lưu ý:**
- Bắt buộc phải thêm `'numpy<2'` vào lệnh pip install để tránh lỗi `_ARRAY_API` xung đột với cv_bridge.
- Lệnh này chỉ hiện cửa sổ camera NẾU Terminal 1 đã spawn xong robot thành công (đã qua 100 giây). Nếu chạy trước đó, nó sẽ treo ở "Waiting for images...".
