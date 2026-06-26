# Tài liệu đặc tả MVP & Cấu trúc Dự án (MVP Spec & Project Structure)

Tài liệu này mô tả chi tiết kiến trúc, cấu trúc thư mục, đặc tả các class/hàm và hướng dẫn chạy cho MVP của robot tự hành trong môi trường 3D giả lập AI2-THOR.

---

## 📐 Kiến trúc Hệ thống (System Architecture)

Luồng hoạt động chính của hệ thống MVP được mô tả qua sơ đồ dưới đây:

```mermaid
graph TD
    Pipeline[PipelineRunner <br> src/pipeline/runner.py] -->|1. Reset / 5. Step| Env[AI2ThorEnv <br> src/env/ai2thor_env.py]
    Env -->|2. Image Frame| Pipeline
    Pipeline -->|3. Image Frame & Target| Detector[YoloDetector <br> src/perception/detector.py]
    Detector -->|4. Bounding Box| Pipeline
    Pipeline -->|5. Bounding Box & Width| Agent[RuleBasedAgent <br> src/agent/heuristic_bot.py]
    Agent -->|6. Action String| Pipeline
```

---

## 📁 Cấu trúc Thư mục Dự án

```text
├── docs/
│   └── mvp_spec.md           # [FILE NÀY] Tài liệu thiết kế và hướng dẫn chạy MVP
├── src/
│   ├── env/
│   │   ├── __init__.py
│   │   └── ai2thor_env.py    # Bước 1: Wrapper tương tác với môi trường AI2-THOR
│   ├── perception/
│   │   ├── __init__.py
│   │   └── detector.py       # Bước 2: Nhận diện vật thể mục tiêu (YOLO/Vision Model)
│   ├── agent/
│   │   ├── __init__.py
│   │   └── heuristic_bot.py  # Bước 3: Bộ não điều hướng dựa trên quy tắc (Rule-based)
│   ├── pipeline/
│   │   ├── __init__.py
│   │   └── runner.py         # Bước 4: Điều phối vòng lặp điều khiển (Control Loop)
│   └── utils/
│       ├── __init__.py
│       └── visualizer.py     # Hỗ trợ hiển thị/vẽ bounding box hoặc debug
├── main.py                   # Điểm kích hoạt chương trình chính
```

---

## 🛠️ Chi tiết Đặc tả các Bước (MVP Specification)

### 🚪 Bước 1: Xây dựng Môi trường (The Environment)
Cầu nối giữa code điều khiển và thế giới 3D của AI2-THOR.
* **File:** [ai2thor_env.py](file:///home/dat-tufdash/document/AI_20K/project_VLM/github/src/env/ai2thor_env.py)
* **Class:** `AI2ThorEnv`
* **Hàm chi tiết:**
  * `__init__(self, config_dict)`: Khởi tạo và khởi động controller của ai2thor (ví dụ: `self.controller.start()`), thiết lập các tham số môi trường như độ phân giải (width, height), loại agent, scene và kích thước lưới di chuyển (gridSize).
  * `reset(self)`: Đặt lại môi trường, đưa robot vào một vị trí ngẫu nhiên trong phòng để bắt đầu một lượt chạy mới (episode).
  * `get_state(self)`: Trích xuất mảng ảnh RGB từ frame hiện tại (`self.last_event.frame`) và chuyển thành định dạng mảng NumPy chuẩn cho mô hình nhận diện xử lý.
  * `step(self, action_string)`: Nhận vào tên hành động (ví dụ: `"MoveAhead"`, `"RotateRight"`, `"RotateLeft"`) và thực thi hành động đó trong trình giả lập qua `self.controller.step()`. Trả về trạng thái (event) mới của môi trường.

---

### 👁️ Bước 2: Xây dựng Hệ thống Nhận thức (The Eyes)
Nơi tiếp nhận hình ảnh từ robot và xuất ra tọa độ của vật thể mục tiêu cần tìm kiếm.
* **File:** `src/perception/detector.py`
* **Class:** `YoloDetector` (hoặc `VisionModel`)
* **Hàm chi tiết:**
  * `__init__(self, model_path)`: Tải trọng số (weights) của mô hình (ví dụ: file `.pt` của YOLO) lên thiết bị xử lý phù hợp (CPU hoặc GPU/VRAM) khi khởi động.
  * `detect(self, image_array, target_name="apple")`: Nhận ma trận ảnh từ `get_state()`. Chạy suy luận qua mô hình nhận diện, lọc các kết quả tìm thấy và chỉ trả về tọa độ hộp giới hạn (Bounding Box) dưới dạng `[x_min, y_min, x_max, y_max]` của vật thể có nhãn trùng với `target_name`. Nếu không phát hiện thấy mục tiêu, hàm trả về `None`.

---

### 🧠 Bước 3: Xây dựng Bộ não Quyết định (The Brain)
Tính toán logic để điều hướng robot dựa trên những gì mắt nhìn thấy.
* **File:** `src/agent/heuristic_bot.py`
* **Class:** `RuleBasedAgent`
* **Hàm chi tiết:**
  * `__init__(self)`: Khởi tạo các biến trạng thái nội bộ để theo dõi quá trình di chuyển của robot (ví dụ: `self.is_searching = True`, `self.stuck_counter = 0` để đếm số lần kẹt tường).
  * `get_action(self, bounding_box, image_width)`: Hàm tư duy đưa ra quyết định hành động tiếp theo. Nhận tọa độ bounding box từ detector.
    * **Logic hoạt động:**
      * Tính trung điểm $X_{center}$ của bounding box.
      * Nếu không tìm thấy hộp giới hạn (`bounding_box` là `None`) $\rightarrow$ Robot tiếp tục xoay để tìm vật thể: trả về `"RotateRight"`.
      * Nếu tâm hộp lệch về bên trái màn hình $\rightarrow$ Xoay sang trái để căn chỉnh vật thể vào giữa: trả về `"RotateLeft"`.
      * Nếu tâm hộp lệch về bên phải màn hình $\rightarrow$ Xoay sang phải để căn chỉnh vật thể vào giữa: trả về `"RotateRight"`.
      * Nếu tâm hộp đã nằm tương đối ở giữa màn hình $\rightarrow$ Đi thẳng tới vật thể: trả về `"MoveAhead"`.

---

### 🔄 Bước 4: Lắp ráp Vòng lặp Sống còn (The Nervous System)
Liên kết tất cả các module đơn lẻ lại với nhau để tạo thành vòng lặp điều khiển khép kín.
* **File:** `src/pipeline/runner.py`
* **Class:** `PipelineRunner`
* **Hàm chi tiết:**
  * `__init__(self)`: Tạo các thực thể tương ứng gồm `AI2ThorEnv`, `YoloDetector` và `RuleBasedAgent`.
  * `run_episode(self, max_steps=100)`: Khởi động vòng lặp kiểm soát chính:
    1. Gọi `env.reset()` để lấy bức ảnh đầu tiên từ trình giả lập.
    2. Trong vòng lặp tối đa `max_steps`:
       - Đưa ảnh vào `detector.detect()`.
       - Lấy kết quả bounding box đưa vào `agent.get_action()`.
       - Lấy hành động trả về từ agent đưa vào `env.step()`.
       - Lấy trạng thái/ảnh mới và lặp lại cho đến khi chạm mục tiêu hoặc hết lượt.

---

### 🏁 File kích hoạt chính
* **File:** `main.py`
* **Hàm chi tiết:**
  * `main()`: Khởi tạo thực thể `PipelineRunner` và gọi hàm `run_episode()` để bắt đầu mô phỏng và điều hướng robot.

---
