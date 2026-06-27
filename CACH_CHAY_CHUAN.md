# Hướng dẫn chạy Simulation C2-Live (Đã chuẩn hóa)

File này lưu lại toàn bộ các bước chạy chuẩn, không bị lỗi, để máy khác có thể chạy một luồng thông suốt từ đầu đến cuối.

## 1. Mở Terminal 1: Chạy Simulator và Spawn Robot
Chạy lệnh sau tại thư mục `unified_autonomy_stack`:

```bash
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim
```

**Lưu ý:** 
- Map Hospital rất nặng, lệnh spawn robot đã được cấu hình delay 100 giây. Bạn hãy kiên nhẫn đợi đến khi thấy dòng `[spawn_model]: Requested creation of entity` hiện ra trong log. Lúc đó robot đã được đặt thành công vào sảnh bệnh viện (cùng vị trí với người đi bộ).

## 2. Mở Terminal 2: Bật Web UI và Proxy
Sau khi Gazebo đã lên hình chuẩn, mở Terminal 2 và chạy lệnh sau để bật giao diện React (Cổng 3000) và Nginx Proxy (Cổng 8000):

```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml up -d backend_proxy frontend_ui
```

## 3. Mở Terminal 3: Chạy Core AI (main.py)
Để hệ thống tự hành bắt đầu hoạt động và truyền video/API ra Web UI, hãy chạy lệnh sau:

```bash
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode explore --detector none --max-steps 999999"
```

**Lưu ý:**
- Bắt buộc phải thêm `'numpy<2'` vào lệnh pip install để tránh lỗi `_ARRAY_API` xung đột với cv_bridge.
- Lệnh này chỉ hiện cửa sổ camera NẾU Terminal 1 đã spawn xong robot thành công (đã qua 100 giây). Nếu chạy trước đó, nó sẽ treo ở "Waiting for images...".

## 3. Mở Terminal 3: Chạy Workflow Tự Hành (Dùng VLM)
Mở terminal thứ 3, cd vào `unified_autonomy_stack`. Để AI có thể nhận diện vật thể và tự động lên lịch trình di chuyển, chúng ta sẽ gọi file `main.py` của dự án với cờ `--detector vlm` (thay vì `none`).

Bạn có thể cấu hình Token trong file `.env` hoặc truyền trực tiếp vào biến môi trường:

```bash
# Export Token (nếu chưa có trong file .env)
export HF_API_TOKEN="hf_XXXXXXXXXXXXXXXX"

export DOMAIN_ID=0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -e HF_API_TOKEN=$HF_API_TOKEN ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' requests opencv-python huggingface_hub pyyaml && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --detector vlm --target bed --max-steps 20 --output-dir /tmp/c2_hospital_live"
```

**Lưu ý:**
- Bắt buộc phải dùng `--detector vlm` thì VLM (`Qwen2.5-VL-72B-Instruct`) mới được kích hoạt.
- Trong quá trình chạy, nếu VLM không nhìn thấy giường (0 detections), robot sẽ tự động xoay quanh trục (Spin) để quét camera ra các hướng khác nhau xung quanh phòng. Khi phát hiện ra giường, nó sẽ ngừng xoay và phóng thẳng tới mục tiêu với tốc độ 1.5 m/s.
- Camera góc nhìn từ trên cao (Global Camera) giờ đây đã được gắn liền lên đỉnh đầu robot, giúp bạn luôn có một góc nhìn trực diện theo hướng đi của robot!
- **Theo dõi Log VLM:** Toàn bộ nội dung Prompt gửi cho VLM và Response trả về ở mỗi bước sẽ được tự động lưu lại vào file `/tmp/c2_hospital_live/vlm_interactions.log`. Bạn có thể mở file này ra để đối chiếu xem VLM suy luận đúng sai thế nào.



# CHẠY UI
## 1. Mở Terminal 1: Chạy Simulator và Spawn Robot
Chạy lệnh sau tại thư mục `unified_autonomy_stack`:

```bash
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim
```

## 2. Mở Terminal 2: Bật Web UI và Proxy

``` bash
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode explore --detector none --max-steps 999999"
```
lên web tại http://localhost:3000 



Tạm thời như này đã fix thêm sau