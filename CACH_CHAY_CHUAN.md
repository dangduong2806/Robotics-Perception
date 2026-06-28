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
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' opencv-python && python3 /workspace/src/C2-App-139/unified_autonomy_stack/workspaces/ws_sim/extract_cameras.py"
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



## 4. Hướng dẫn Chạy Giao diện Web (Local Web Dashboard)
Để chạy giao diện Dashboard giám sát robot và chat VLM ngay trên máy local của bạn:

### Bước 1: Khởi chạy Simulator và Proxy (Terminal 1)
```bash
cd unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy frontend_ui
```

### Bước 2: Bật Core Autopilot & API Gateway (Terminal 2)
```bash
cd unified_autonomy_stack
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub openai && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode explore --detector none --max-steps 999999"
```
➔ Mở trình duyệt tại: **`http://localhost:3000`** để trải nghiệm.

---

## 5. Hướng dẫn Deploy Hybrid Online (c2-app-139.vlmCanxiHospital.com)
Đây là hướng dẫn từng bước giúp nhóm bạn đưa sản phẩm lên Online thực tế bằng **Vercel** và **Cloudflare Tunnel** hoàn toàn miễn phí.

### Phần A: Mua Domain & Trỏ DNS về Cloudflare
1. Bạn đăng ký mua tên miền **`vlmCanxiHospital.com`** trên Cloudflare Registrar (hoặc GoDaddy/Namecheap và đổi Nameservers về Cloudflare).
2. Khi deploy xong, hệ thống sẽ chạy qua 2 cổng:
   * **Web UI (Frontend):** `https://c2-app-139.vlmCanxiHospital.com`
   * **API Gateway (Backend):** `https://c2-app-139-api.vlmCanxiHospital.com`

### Phần B: Deploy Giao diện Web lên Vercel
1. Tạo file `.env.production` trong thư mục `src/frontend` chứa link API Cloudflare:
   ```env
   VITE_API_URL=https://c2-app-139-api.vlmCanxiHospital.com
   ```
2. Build React tĩnh bằng Docker để tránh tràn RAM (chạy lệnh này từ thư mục `src/frontend` dưới local):
   ```bash
   docker run --rm -v $(pwd):/app -w /app node:20-alpine sh -c "npm install && npm run build"
   ```
3. Mở **Windows PowerShell (Windows)**, di chuyển tới thư mục frontend và deploy lên Vercel:
   ```powershell
   # Đăng nhập Vercel (chỉ làm 1 lần)
   vercel login

   # Di chuyển vào thư mục dự án
   cd \\wsl.localhost\Ubuntu\home\dat-tufdash\document\AI_20K\project_VLM\new_github\src\frontend

   # Deploy lên Production
   vercel --prod
   ```
   * *Đặt tên project khi được hỏi:* **`c2-app-139`**
4. Trỏ tên miền riêng vào Vercel:
   * Trên trang quản trị Vercel Dashboard -> Project `c2-app-139` -> Settings -> Domains -> Nhập `c2-app-139.vlmCanxiHospital.com` và ấn **Add**.
   * Thêm bản ghi `CNAME` tương ứng vào trang quản lý DNS Cloudflare của bạn (Name: `c2-app-139`, Value: `cname.vercel-dns.com`).

### Phần C: Bật Cloudflare Tunnel cho API dưới Local
1. Vào **Cloudflare Zero Trust** -> Access -> Tunnels -> Tạo một Tunnel tên `c2-api-tunnel` và lấy mã **Token** (chọn môi trường chạy Docker).
2. Sửa file `docker-compose.c2-live.yml` dưới local, cấu hình container `cloudflared` ở cuối block `services:`:
   ```yaml
     cloudflared:
       image: cloudflare/cloudflared:latest
       container_name: c2_tunnel
       restart: always
       network_mode: host
       command: tunnel --no-autoupdate run --token <TOKEN_MÀ_CLOUDFLARE_CẤP>
   ```
3. Trên trang cấu hình Cloudflare Tunnel, thêm **Public Hostname**:
   * Subdomain: `c2-app-139-api`
   * Domain: `vlmCanxiHospital.com`
   * Type: `HTTP`
   * URL: `localhost:8000` (Trỏ về proxy local cổng 8000).

### Phần D: Khởi động Live Demo
Khi có giám khảo chấm thi, bạn chỉ cần bật máy local của mình lên và chạy:

1. **Terminal 1 (Bật Simulator + Proxy + Tunnel)**:
   ```bash
   cd unified_autonomy_stack
   export DOMAIN_ID=0
   export C2_GZ_WORLD=hospital
   export DISPLAY=:0
   docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy cloudflared
   ```
2. **Terminal 2 (Chạy Web Server & API Gateway)**:
   ```bash
   cd unified_autonomy_stack
   export DOMAIN_ID=0
   export DISPLAY=:0
   docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && pip install 'numpy<2' fastapi uvicorn requests opencv-python pydantic huggingface_hub openai && cd /workspace/src/C2-App-139 && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode stop --detector none --max-steps 999999"
   ```

➔ Truy cập trang web chính thức: **`https://c2-app-139.vlmCanxiHospital.com`** để bắt đầu demo!
*(Đăng ký/Đăng nhập tài khoản, sau đó nhấn **"Kích hoạt Robot & Bắt đầu vận hành"** trên giao diện Web để spawn robot động vào bản đồ mô phỏng).*