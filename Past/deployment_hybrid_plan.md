# Kế hoạch triển khai kiến trúc lai (Hybrid Deployment) cho C2-Live Dashboard

Kế hoạch này hướng dẫn chi tiết cách deploy dự án theo **Cách B (Hybrid)**:
*   **Giao diện Web UI (React + Nginx)**: Chạy trên Cloud VPS (Online 24/7).
*   **Hệ thống AI & Mô phỏng (FastAPI + ROS2 + Gazebo)**: Chạy dưới máy Local Laptop (WSL2).
*   **Kết nối bảo mật**: Sử dụng **Cloudflare Tunnel** (Dockerized) làm cầu nối HTTPS an toàn.

---

## 1. Sơ đồ luồng mạng Hybrid

```text
[Trình duyệt của Giám khảo] 
       │ (Truy cập URL Web VPS: http://IP_VPS hoặc https://domain_cua_ban)
       ▼
 ┌─────────── VPS Cloud (Docker) ───────────┐
 │   React App (Nginx Web Server)           │
 └─────────────────┬────────────────────────┘
                   │
                   │ (Gửi API requests đến: https://api.domain_cua_ban)
                   ▼
         [Cloudflare Edge Network]
                   │
                   ▼ (Thông qua Cloudflare Tunnel kết nối an toàn)
 ┌─────────── Local Laptop (WSL2) ──────────┐
 │   Docker: cloudflared (Tunnel Agent)     │
 │                    │                     │
 │                    ▼ (Cổng 8000)         │
 │   Docker: backend_proxy (Nginx Proxy)    │
 │                    │                     │
 │                    ▼ (Cổng 8080)         │
 │   Docker: FastAPI Gateway (api.py)       │
 └──────────────────────────────────────────┘
```

---

## 2. Các bước chuẩn bị và triển khai

### PHẦN I: CẤU HÌNH TẠI LOCAL LAPTOP (MÁY CHẠY MÔ PHỎNG)

Để tránh VPS giá rẻ bị tràn RAM (OOM) khi compile mã nguồn React, chúng ta sẽ **build React tại máy local** rồi chỉ upload thư mục tĩnh `dist` lên Cloud VPS.

#### Bước 1: Build React Production trên máy local
1. Mở Terminal dưới local, di chuyển vào thư mục frontend:
   ```bash
   cd src/frontend
   ```
2. Cập nhật URL API của Backend trong file cấu hình `.env` của React (hoặc cấu hình cứng URL API public của bạn vào code React):
   *   Ví dụ API URL sẽ là: `VITE_API_URL=https://api.yourdomain.com` (hoặc link tunnel).
3. Chạy lệnh build:
   ```bash
   npm run build
   ```
   Lệnh này sẽ tạo ra một thư mục tên là **`dist`** chứa toàn bộ HTML/JS/CSS tĩnh của Web UI.

#### Bước 2: Tạo Cloudflare Tunnel miễn phí
1. Đăng ký tài khoản miễn phí tại [Cloudflare](https://dash.cloudflare.com/).
2. Truy cập vào **Zero Trust** ➔ **Access** ➔ **Tunnels** ➔ Chọn **Create a Tunnel**.
3. Đặt tên Tunnel (Ví dụ: `c2-hospital-tunnel`) và lưu lại.
4. Chọn môi trường chạy là **Docker**. Cloudflare sẽ cấp cho bạn một đoạn mã chạy Docker chứa Token:
   *   Ví dụ: `cloudflare/cloudflared:latest tunnel --no-autoupdate run --token eyJ...`
5. Trong giao diện cấu hình Cloudflare Tunnel, thêm một **Public Hostname**:
   *   Subdomain: `api`
   *   Domain: `yourdomain.com` (Nếu bạn đã add domain vào Cloudflare).
   *   Service: **`http://localhost:8000`** (Trỏ về cổng của local Nginx proxy).
   *   *(Lưu ý: Nếu không có domain riêng, Cloudflare Tunnel vẫn hỗ trợ tạo Quick Tunnel cấp URL ngẫu nhiên hoàn toàn miễn phí).*

#### Bước 3: Tích hợp Tunnel vào docker-compose local
Chúng ta sẽ khai báo container `cloudflared` trực tiếp vào file Docker Compose dưới local để nó khởi động cùng hệ thống.
Thêm service sau vào file `docker-compose.c2-live.yml`:
```yaml
  cloudflared:
    image: cloudflare/cloudflared:latest
    container_name: c2_tunnel
    restart: always
    network_mode: host
    command: tunnel --no-autoupdate run --token <TOKEN_MÀ_CLOUDFLARE_CẤP>
```

---

### PHẦN II: CẤU HÌNH TRÊN CLOUD VPS (SERVER ONLINE)

Bạn có thể mua một VPS Ubuntu rẻ nhất (khoảng $4 - $5/tháng) tại DigitalOcean, Vultr hoặc Hetzner.

#### Bước 1: Cài đặt Docker & Docker Compose trên VPS
Kết nối SSH vào VPS và chạy lệnh cài đặt:
```bash
sudo apt update
sudo apt install -y docker.io docker-compose
sudo systemctl start docker
sudo systemctl enable docker
```

#### Bước 2: Upload thư mục `dist` lên VPS
Sử dụng công cụ SCP hoặc SFTP để sao chép thư mục `dist` đã build ở Phần I lên VPS:
```bash
# Chạy lệnh này từ máy local để upload lên thư mục /home/ubuntu/c2_frontend trên VPS
scp -r src/frontend/dist ubuntu@IP_VPS:/home/ubuntu/c2_frontend/
```

#### Bước 3: Tạo cấu hình Docker Compose cho Web trên VPS
Trên VPS, tạo file `/home/ubuntu/c2_frontend/docker-compose.yml` với nội dung cực nhẹ sau:
```yaml
version: '3.8'

services:
  web_ui:
    image: nginx:alpine
    container_name: c2_web_ui
    ports:
      - "80:80"  # Expose ra cổng 80 công cộng
    volumes:
      - ./dist:/usr/share/nginx/html
      - ./nginx_vps.conf:/etc/nginx/conf.d/default.conf
    restart: always
```

Tạo file cấu hình Nginx `/home/ubuntu/c2_frontend/nginx_vps.conf` trên VPS để phục vụ Single Page Application (React):
```nginx
server {
    listen 80;
    server_name localhost;

    location / {
        root /usr/share/nginx/html;
        index index.html index.htm;
        try_files $uri $uri/ /index.html;
    }

    error_page 500 502 503 504 /50x.html;
    location = /50x.html {
        root /usr/share/nginx/html;
    }
}
```

#### Bước 4: Khởi chạy Web trên VPS
Chạy lệnh khởi động Docker trên VPS:
```bash
cd /home/ubuntu/c2_frontend
docker-compose up -d
```

---

## 3. Cách vận hành & Demo

1.  **Mỗi khi chạy demo**: Bạn chỉ cần khởi động cụm Docker Compose dưới Local Laptop (bao gồm Gazebo, FastAPI, ROS2, Local Proxy và `c2_tunnel`).
2.  **Truy cập**: Người dùng/Giám khảo truy cập vào IP của VPS (hoặc tên miền của bạn) ➔ Trang web React sẽ tải.
3.  **Tương tác**: Các câu lệnh chat và yêu cầu lấy ảnh video sẽ được gửi từ trình duyệt tới `https://api.yourdomain.com` ➔ Cloudflare Tunnel tự động định tuyến an toàn về máy tính local của bạn để xử lý thời gian thực ➔ Kết quả phản hồi ngược lại Web UI online.

---

## 4. Xác minh và Kiểm tra (Verification)
*   [ ] Kiểm tra link `https://api.yourdomain.com/api/status` có trả về JSON odom không.
*   [ ] Kiểm tra giao diện Web trên VPS có load được hai luồng stream camera mượt mà không bị lỗi Mixed Content (lỗi HTTPS gọi HTTP).
    *   *(Mẹo: Cloudflare Tunnel tự cấp chứng chỉ SSL/HTTPS miễn phí nên link api sẽ có HTTPS, đảm bảo không bị trình duyệt chặn).*
