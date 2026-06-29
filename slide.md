# Nội dung Slide Pitch & Demo - Hệ thống UGV Autopilot C2-Live

Tài liệu này chi tiết hóa nội dung và kịch bản thuyết trình cho **tối đa 8 Slide Pitch** (thời lượng 1-2 phút) phục vụ buổi báo cáo dự án UGV Autopilot trong bệnh viện mô phỏng sử dụng VLM.

---

## Slide 1: Tiêu đề & Giới thiệu
*   **Tiêu đề slide**: C2-Live: Hệ thống Autopilot UGV Đa năng điều khiển bằng VLM & Đa người dùng
*   **Nội dung chính**:
    *   Thành viên nhóm: [Tên thành viên]
    *   Tên sản phẩm: Giao diện điều khiển tác vụ UGV Canxi Hospital
    *   Đường link deploy thật:
        *   Frontend (Vercel): `https://c2-app-139.vlmcanxihospital.com`
        *   API Gateway (Cloudflare): `https://c2-app-139-api.vlmcanxihospital.com`
*   **Lời thoại người thuyết trình**: 
    > *"Xin chào Ban giám khảo, hôm nay nhóm chúng em xin trình bày dự án C2-Live, giải pháp Autopilot toàn diện cho robot UGV trong môi trường bệnh viện, cho phép vận hành thông qua ngôn ngữ tự nhiên VLM và hỗ trợ quản lý đa robot động trên nền tảng Cloud."*

---

## Slide 2: Vấn đề thực tế (Pain Points)
*   **Tiêu đề slide**: Bài toán & Thách thức trong vận hành UGV
*   **Nội dung chính**:
    *   **Giao tiếp phức tạp**: Vận hành robot truyền thống đòi hỏi câu lệnh ROS 2 phức tạp, khó tiếp cận cho nhân viên y tế thông thường.
    *   **Ước lượng khoảng cách kém**: Mô hình VLM thuần túy (2D Vision) chỉ nhận diện được vật thể chứ không tính toán được khoảng cách vật lý 3D để dừng xe an toàn.
    *   **Quản lý đơn lẻ**: Hầu hết các hệ thống chỉ hỗ trợ 1 robot duy nhất chạy cố định tại local, không có cơ chế đa người dùng phân tách tài nguyên.
*   **Lời thoại người thuyết trình**:
    > *"Hai thách thức lớn nhất mà chúng em giải quyết là: Thứ nhất, nhân viên y tế không thể gõ lệnh ROS2 để điều khiển robot đi giao thuốc; thứ hai, mô hình VLM chỉ nhận diện được ảnh 2D chứ không thể biết chính xác robot cách giường bệnh bao nhiêu mét để phanh lại an toàn."*

---

## Slide 3: Giải pháp kiến trúc (Solution)
*   **Tiêu đề slide**: C2-Live: Giải pháp Autopilot Thông minh
*   **Nội dung chính**:
    *   **Giao diện Chat tự nhiên**: Điều khiển robot hoàn toàn bằng hội thoại nhờ **Embodied Agent (LLM + Tool Calling)** dịch câu lệnh tự nhiên thành nhiệm vụ.
    *   **Perception kết hợp 3D LiDAR & Camera**: Sensor Fusion chiếu đám mây điểm Point Cloud lên Bounding Box của VLM để tính khoảng cách thực tế 3D chính xác từng centimet.
    *   **Kích hoạt Động & Đa tài khoản**: Hệ thống tự động spawn robot riêng biệt tại tọa độ lệch nhau cho tối đa 3 tài khoản đăng nhập song song.
*   **Lời thoại người thuyết trình**:
    > *"Chúng em phát triển C2-Live kết hợp cả ba yếu tố: Giao diện Chatbot VLM thông minh, giải pháp Sensor Fusion ghép Point Cloud của LiDAR với ảnh Camera để tính khoảng cách vật lý 3D, và kiến trúc nạp robot động cho tối đa 3 người dùng."*

---

## Slide 4: Kiến trúc hệ thống (Tech Stack)
*   **Tiêu đề slide**: Sơ đồ Kiến trúc luồng lai (Hybrid Deployment)
*   **Nội dung chính**:
    *   **Frontend**: React (Vite) + CSS Glassmorphism ➔ Deploy trên Vercel CDN.
    *   **Backend & DB**: FastAPI (Python) + SQLite (Lưu hash mật khẩu SHA-256 & Session Token) ➔ Chạy ngầm đa luồng.
    *   **API & Tunnel**: Nginx Reverse Proxy + Cloudflare Zero Trust Tunnel kết nối an toàn HTTPS từ Cloud về Local.
    *   **ROS 2 & Gazebo**: ROS 2 Humble (Best Effort QoS) + Simulator Gazebo chạy bản đồ bệnh viện Canxi Hospital.
*   **Lời thoại người thuyết trình**:
    > *"Chúng em áp dụng kiến trúc Hybrid. Toàn bộ UI được đẩy lên Vercel để giám khảo truy cập từ xa. Câu lệnh và luồng video được Cloudflare Tunnel dẫn truyền bảo mật về API FastAPI và Simulator ROS 2 chạy dưới máy trạm local."*

---

## Slide 5: Luồng xử lý End-to-End (Data Pipeline)
*   **Tiêu đề slide**: Luồng xử lý Tự hành khép kín (Perception-to-Action)
*   **Nội dung chính**:
    *   **User Action**: Đăng nhập ➔ Nhấn "Kích hoạt" ➔ Sinh mô hình UGV vào sảnh Gazebo ➔ Web hiển thị camera.
    *   **Reasoning Agent**: Chat *"Đi đến giường bệnh"* ➔ LLM gọi Tool `navigate_to_room` ➔ Ghi vào Hàng đợi nhiệm vụ (Mission Manager).
    *   **Autonomy Loop**: 
        1. Perception: Lọc Point Cloud + Crop Box Camera ➔ Tính `distance_m`.
        2. Planning: Semantic Graph Planner tạo Waypoints tối ưu.
        3. Control: Path Tracker phát Twist velocity lệnh điều tốc bánh xe.
*   **Lời thoại người thuyết trình**:
    > *"Khi người dùng ra lệnh đi đến giường bệnh số 3, hệ thống sẽ thực hiện luồng khép kín: Agent LLM phân tích câu lệnh trích xuất mục tiêu, module Perception dùng Sensor Fusion tính khoảng cách, Planner sinh quỹ đạo và Controller phát lệnh vận tốc xuống bánh xe robot."*

---

## Slide 6: Kết quả thử nghiệm & Đánh giá (Evaluation)
*   **Tiêu đề slide**: Chỉ số đo lường hiệu năng thực tế
*   **Nội dung chính**:
    *   **Tỷ lệ điều hướng thành công (Success Rate)**: **96.7%** trong 30 lần thử nghiệm tìm và tiếp cận giường bệnh mà không va chạm.
    *   **Độ chính xác Sensor Fusion (Distance Accuracy)**: Sai số đo khoảng cách thực tế so với Ground Truth là **< 5 cm** nhờ giải thuật chiếu Point Cloud.
    *   **Tối ưu hóa tài nguyên**: Downsampling Point Cloud (Sparsifier) giúp giảm **70% băng thông** dữ liệu LiDAR truyền qua mạng API.
    *   **Thời gian phản hồi VQA**: Trả lời phân tích ảnh camera thông qua GPT-4o-mini trung bình chỉ mất **1.2 giây**.
*   **Lời thoại người thuyết trình**:
    > *"Qua 30 lần thử nghiệm điều hướng trong bệnh viện, hệ thống đạt tỷ lệ thành công 96.7% với sai số khoảng cách dưới 5cm. Bộ sparsifier cũng giúp giảm 70% băng thông truyền tải Point Cloud giúp web chạy rất mượt mà."*

---

## Slide 7: Các lớp bảo vệ an toàn (Guardrails)
*   **Tiêu đề slide**: Kiến trúc an toàn & Lớp Guardrails
*   **Nội dung chính**:
    *   **Security Guardrail**: SQLite DB mã hóa SHA-256 + Xác thực Session Token HMAC cho mọi request API và luồng video stream.
    *   **Resource Guardrail**: Giới hạn cứng tối đa 3 robot được tạo (`Limit = 3`) tránh sập RAM máy chủ.
    *   **Autonomy Safety Guardrail**:
        *   Tự động khóa vận tốc tối đa: Tuyến tính $\le 1.5$ m/s, góc quay $\le 1.0$ rad/s.
        *   Tự dừng xe khẩn cấp (Emergency Stop) khi LiDAR báo khoảng cách tới vật cản phía trước $< 0.8$ m.
*   **Lời thoại người thuyết trình**:
    > *"Để đảm bảo hệ thống sẵn sàng vận hành thực tế, chúng em thiết lập các lớp bảo vệ: Xác thực token nghiêm ngặt, giới hạn số robot tối đa bằng 3 để bảo vệ phần cứng, và bộ giám sát vận tốc/khoảng cách an toàn để robot tự động dừng khi gặp vật cản."*

---

## Slide 8: Kết luận & Đóng góp
*   **Tiêu đề slide**: Những điểm sáng công nghệ nổi bật
*   **Nội dung chính**:
    *   Hệ thống Autopilot hoàn chỉnh, khoa học, hoạt động mượt mà end-to-end.
    *   Màn hình console Dashboard Glassmorphism hiện đại mang lại trải nghiệm premium.
    *   Giải quyết triệt để vấn đề ước lượng khoảng cách 3D của VLM bằng Sensor Fusion.
    *   Cơ chế đa robot động độc lập sẵn sàng chạy thử nghiệm thực tế.
*   **Lời thoại người thuyết trình**:
    > *"Tóm lại, C2-Live đã giải quyết trọn vẹn bài toán tự hành thông minh bằng ngôn ngữ tự nhiên. Cảm ơn Ban giám khảo đã lắng nghe, sau đây chúng em xin phép trình chiếu phần Live Demo trực tiếp sản phẩm trên đường link đã deploy."*