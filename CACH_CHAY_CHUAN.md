# Hướng dẫn chạy và Deploy Simulation C2-Live (Chuẩn hóa 3 phần)

File này lưu lại toàn bộ các bước thiết lập, biên dịch, chạy và deploy dự án từ trạng thái "chưa có gì" cho đến khi hệ thống hoạt động hoàn chỉnh trực tuyến.

---

## PHẦN A: Xây dựng và Khởi tạo từ đầu (Build from Scratch)
*(Dành cho máy mới clone dự án về lần đầu, chưa có Docker Image hay Container nào)*

### 1. Chuẩn bị môi trường Host (Linux/WSL)
*   Đảm bảo máy đã cài đặt **Docker** và **Docker Compose**.
*   Bật phần mềm hỗ trợ hiển thị XServer trên máy host Windows (ví dụ VcXsrv hoặc Xming đối với WSL) để hiển thị giao diện Gazebo Sim từ Docker.
*   Xóa thư mục clone trùng lặp nếu có để tránh xung đột gói khi biên dịch:
    ```bash
    rm -rf unified_autonomy_stack/workspaces/ws_sim/src/C2-App-139
    ```

### 2. Tải và build các Docker Image (Khoảng 6 images của Simulator & Web)
Chạy lệnh sau tại thư mục `unified_autonomy_stack` để build toàn bộ các Docker Image được định nghĩa trong hệ thống:
```bash
cd unified_autonomy_stack
docker buildx bake ros2_sim
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml build
```
Quá trình build có thể mất từ 10-15 phút tùy thuộc vào cấu hình mạng và phần cứng máy của bạn để tải các gói ROS 2 Humble và Gazebo Sim về.

---

## PHẦN B: Khởi chạy và Biên dịch Workspace mô phỏng
*(Dành cho máy đã build xong Image, chạy Simulator và biên dịch code ROS 2 lần đầu hoặc sau mỗi lần sửa đổi file)*

### 1. Terminal 1: Build workspace mô phỏng trước khi chạy
Container `ros2_launch_ugv_sim` sẽ thoát với code `2` nếu chưa có `/workspace/install/setup.bash`. Vì vậy hãy build workspace trước lần chạy đầu tiên:
```bash
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile build run --rm build_sim
```

### 2. Terminal 1: Khởi động Simulator Gazebo
Thiết lập các biến môi trường cần thiết và bật mô phỏng thế giới bệnh viện:
```bash
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0

docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim
```
*   **Lưu ý**: Hãy đợi khoảng 100 giây cho đến khi bản đồ bệnh viện tải xong và thấy log `[spawn_model]: Requested creation of entity` báo hiệu robot đã được đặt thành công vào bản đồ.

### 3. Terminal 2: Biên dịch lại package UGV sau khi sửa model
Do chúng ta có các chỉnh sửa về liên kết khớp động và chủ đề điều khiển trong `model.sdf`, ta cần chạy colcon để cập nhật mô hình vào thư mục chạy thực tế:
```bash
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && cd /workspace && colcon build --symlink-install --packages-select ugv_gz"
```
*   **Sau khi biên dịch xong**: Quay lại Terminal 1, bấm `Ctrl + C` để tắt Simulator và chạy lại lệnh ở Bước 1 để hệ thống nạp lại mô hình robot mới được biên dịch.

### 4. Terminal 3: Khởi chạy Web UI và Proxy Gateway dưới Local
Bật giao diện React Dashboard (cổng 3000) và Nginx Reverse Proxy (cổng 8000):
```bash
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export C2_GZ_WORLD=hospital
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml up -d backend_proxy frontend_ui
```
*   **Lưu ý**: Nếu bạn đang muốn chạy mô phỏng trên máy local nhưng lại muốn thử nghiệm kết nối trực tuyến với Vercel (Online Hybrid), bạn **không cần** bật `frontend_ui` ở đây (vì ta dùng giao diện trên Vercel). Thay vào đó, hãy khởi động Cloudflare Tunnel `cloudflared` để liên kết cổng API local ra Internet:
    ```bash
    cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
    export DOMAIN_ID=0
    export C2_GZ_WORLD=hospital
    export DISPLAY=:0
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml up -d backend_proxy cloudflared
    ```


### 5. Terminal 4: Khởi động Core Autopilot (main.py)
Chạy bộ điều khiển tự hành, cầu nối ROS 2 và YOLO safety perception:
```bash
cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
export DOMAIN_ID=0
export DISPLAY=:0
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 -c 'import torch; print(\"CUDA available:\", torch.cuda.is_available()); print(\"CUDA device:\", torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\")' && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode stop --detector yolo --safety-detector yolo --max-steps 999999"
```

Nếu muốn dùng VLM để tìm mục tiêu theo ngôn ngữ tự nhiên nhưng vẫn dùng YOLO cho safety/WAD overlay:
```bash
docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -e HF_API_TOKEN=$HF_API_TOKEN -e OPENAI_API_KEY=$OPENAI_API_KEY -e OPENAI_BASE_URL=$OPENAI_BASE_URL -e OPENROUTER_API_KEY=$OPENROUTER_API_KEY ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 -c 'import torch; print(\"CUDA available:\", torch.cuda.is_available()); print(\"CUDA device:\", torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\")' && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode stop --detector vlm --safety-detector yolo --max-steps 999999"
```
*   **Lưu ý**: Các dependency Python cho API, VLM client và YOLO safety đã được cài sẵn trong image `unified_autonomy:ros2_sim`. Nếu muốn kiểm tra CUDA trong container, chạy:
    ```bash
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec ros2_launch_ugv_sim bash -c "python3 -c 'import torch; print(\"CUDA available:\", torch.cuda.is_available()); print(\"CUDA device:\", torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\")'"
    ```
*   **Vận hành**: Truy cập `http://localhost:3000` trên trình duyệt để điều khiển trực tiếp dưới máy local.

---

## PHẦN C: Deploy hệ thống Hybrid Online lên Internet
*(Hướng dẫn chi tiết từ không có gì để đưa Frontend lên Vercel và Backend API local thông qua Cloudflare Tunnel)*

### 1. Chuẩn bị Tên miền (Domain DNS)
*   Sở hữu một tên miền riêng (ví dụ: `vlmcanxihospital.com`) và trỏ Nameservers quản lý về Cloudflare.
*   Định nghĩa sẵn hai địa chỉ URL trực tuyến:
    *   **Frontend (Vercel)**: `https://c2-app-139.vlmcanxihospital.com`
    *   **Backend (Cloudflare Tunnel)**: `https://c2-app-139-api.vlmcanxihospital.com`

### 2. Thiết lập cấu hình và Build Frontend bản Production tĩnh
*   Tạo hoặc chỉnh sửa file cấu hình môi trường `src/frontend/.env.production` trỏ đường dẫn API đến URL Backend Cloudflare:
    ```env
    VITE_API_URL=https://c2-app-139-api.vlmcanxihospital.com
    ```
*   Build bản phân phối tĩnh của React thông qua Container Node (để không cần cài Node.js trên máy host và tránh tràn bộ nhớ):
    ```bash
    cd src/frontend
    docker run --rm -v $(pwd):/app -w /app node:20-alpine sh -c "npm install && npm run build"
    ```

### 3. Deploy Frontend lên Vercel bằng Windows PowerShell
*   Cài đặt Vercel CLI toàn cục trên Windows nếu chưa có:
    ```powershell
    npm install -g vercel
    ```
*   Mở **Windows PowerShell**, đăng nhập vào tài khoản Vercel của bạn:
    ```powershell
    vercel login
    ```
*   Di chuyển tới thư mục chứa code Frontend (sử dụng đường dẫn WSL tương ứng trên Windows):
    ```powershell
    cd \\wsl.localhost\Ubuntu\home\dat-tufdash\document\AI_20K\project_VLM\new_github\src\frontend
    ```
*   Chạy lệnh deploy chính thức:
    ```powershell
    vercel --prod
    ```
    *   *Thiết lập khi được hỏi*:
        *   Set up and deploy? ➔ Chọn `Y`
        *   Which scope? ➔ Chọn tài khoản của bạn.
        *   Link to existing project? ➔ Chọn `N` (để tạo mới).
        *   Project name? ➔ Nhập `c2-app-139`
        *   Directory? ➔ Nhập `./`
*   **Trỏ Domain trên Vercel**: 
    *   Truy cập trang quản trị Vercel Web Dashboard ➔ Vào Project `c2-app-139` ➔ Settings ➔ Domains ➔ Thêm tên miền `c2-app-139.vlmcanxihospital.com`.
    *   Tại trang quản trị Cloudflare DNS, thêm bản ghi loại `CNAME` (Name: `c2-app-139`, Target: `cname.vercel-dns.com`, Proxy status: `DNS only`).

### 4. Cấu hình Cloudflare Tunnel cho Backend API dưới Local
*   Truy cập **Cloudflare Zero Trust Dashboard** ➔ Access ➔ Tunnels ➔ Tạo một Tunnel mới đặt tên là `c2-api-tunnel`.
*   Chọn môi trường chạy Docker để Cloudflare cung cấp cho bạn một chuỗi mã **Token** kết nối.
*   Mở file `docker-compose.c2-live.yml` dưới local, cấu hình thêm container `cloudflared` ở cuối phần `services:` và dán Token vào:
    ```yaml
      cloudflared:
        image: cloudflare/cloudflared:latest
        container_name: c2_tunnel
        restart: always
        network_mode: host
        command: tunnel --no-autoupdate run --token <MÃ_TOKEN_CỦA_BẠN>
    ```
*   Quay lại trang quản trị Cloudflare Tunnel ➔ Thêm **Public Hostname** cho Tunnel vừa tạo:
    *   Subdomain: `c2-app-139-api`
    *   Domain: Chọn `vlmcanxihospital.com` từ danh sách.
    *   Type: Chọn `HTTP`
    *   URL: Nhập `localhost:8000` (Để Cloudflare đẩy dữ liệu mã hóa về Proxy Nginx ở cổng 8000).

### 5. Khởi động chạy Live Demo trực tuyến
Khi trình diễn báo cáo, bạn chỉ cần khởi chạy các dịch vụ trên máy của mình. Nếu bạn đang dùng môi trường Conda trên host, bật môi trường trước:
```bash
conda activate ai_workspace
```

*   **Terminal 0 (Build workspace trước khi demo)**:
    ```bash
    cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
    export DOMAIN_ID=0
    export C2_GZ_WORLD=hospital
    export DISPLAY=:0
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile build run --rm build_sim
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml down --remove-orphans
    ```
*   **Terminal 1 (Bật Simulator + Proxy + Tunnel Cloudflare)**:
    ```bash
    cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
    export DOMAIN_ID=0
    export C2_GZ_WORLD=hospital
    export DISPLAY=:0
    export C2_SEMANTIC_SCENE=true
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml --profile launch up --force-recreate ros2_launch_ugv_sim backend_proxy frontend_ui cloudflared
    ```
*   **Terminal 2 (Bật Core Autopilot & API Bridge)**:
    ```bash
    cd /home/dangduong2806/motion_fixed/unified_autonomy_stack
    export DOMAIN_ID=0
    export DISPLAY=:0
    export C2_SEMANTIC_SCENE=true
    set -a
    source /home/dangduong2806/motion_fixed/.env
    set +a
    docker compose -f docker-compose.ugv_sim.yml -f docker-compose.c2-live.yml exec -e HF_API_TOKEN=$HF_API_TOKEN -e OPENAI_API_KEY=$OPENAI_API_KEY -e OPENAI_BASE_URL=$OPENAI_BASE_URL -e OPENROUTER_API_KEY=$OPENROUTER_API_KEY ros2_launch_ugv_sim bash -c "source /opt/ros/humble/setup.bash && source /workspace/install/setup.bash && cd /workspace/src/C2-App-139 && python3 -c 'import torch; print(\"CUDA available:\", torch.cuda.is_available()); print(\"CUDA device:\", torch.cuda.get_device_name(0) if torch.cuda.is_available() else \"CPU\")' && python3 main.py --env-config configs/hospital_rosnav_live.yaml --mission-mode stop --detector vlm --safety-detector yolo --max-steps 999999"
    ```


➔ Truy cập địa chỉ URL chính thức: **`https://c2-app-139.vlmcanxihospital.com`** từ bất kỳ thiết bị nào (kể cả điện thoại di động) để trải nghiệm điều khiển robot tự hành trong bệnh viện bằng ngôn ngữ tự nhiên thông qua VLM!
*(Lưu ý xóa cache trình duyệt bằng cách nhấn `Ctrl + Shift + R` nếu cập nhật giao diện mới).*
