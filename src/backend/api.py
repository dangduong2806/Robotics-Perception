import threading
import time
import cv2
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

app = FastAPI(title="C2 Autonomy Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Reference to the actual AutonomyWorkflowRunner instance
global_runner = None

def generate_frames():
    """
    Liên tục lấy frame mới nhất từ ROS2 Bridge (trong mạng AutonomyWorkflowRunner)
    và stream qua HTTP (chuẩn MJPEG). Zero-copy memory access vì chạy chung process.
    """
    while True:
        frame = None
        if global_runner and hasattr(global_runner.env, "ros2_bridge") and global_runner.env.ros2_bridge:
            # Lấy ảnh trực tiếp từ bộ nhớ đệm của ROS2 bridge đang chạy ngầm
            frame = global_runner.env.ros2_bridge.latest_rgb
            
        if frame is not None:
            # OpenCV encode
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            ret, buffer = cv2.imencode('.jpg', bgr_frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        # Stream ở tốc độ 20 FPS (phù hợp với tốc độ cập nhật của bridge)
        time.sleep(0.05)

@app.get("/stream/front")
def stream_front():
    """Luồng Video trực tiếp từ Robot cho Frontend"""
    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")


# --- Các tính năng tương tác VLM ---
class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
async def chat_vlm(req: ChatRequest):
    """
    Nhận lệnh từ giao diện Web, xử lý logic VLM (nếu có),
    và thay đổi trực tiếp mission (mục tiêu) của luồng AutonomyWorkflowRunner.
    """
    if not global_runner:
        return {"response": "Autonomy pipeline chưa sẵn sàng hoặc chưa gắn runner."}
    
    msg = req.message.lower()
    
    # ---------------------------------------------------------
    # Tương tác trực tiếp thay đổi tham số của luồng main.py
    # Bạn có thể gọi HuggingFace API ở đây, sau đó diễn dịch kết quả
    # thành sự thay đổi cho global_runner.mission
    # ---------------------------------------------------------
    
    if "phòng" in msg or "phong" in msg or "door" in msg or "cửa" in msg:
        global_runner.mission["target"] = "door"
        global_runner.mission["mode"] = "navigate"
        response = "VLM: Đã hiểu, chuyển mục tiêu của Robot thành CỬA (door) và bắt đầu điều hướng."
    elif "hành lang" in msg or "hanh lang" in msg or "explore" in msg:
        global_runner.mission["target"] = None
        global_runner.mission["mode"] = "explore"
        response = "VLM: Đã chuyển sang chế độ Khám phá hành lang (Explore)."
    elif "người" in msg or "nguoi" in msg or "person" in msg:
        global_runner.mission["target"] = "person"
        global_runner.mission["mode"] = "navigate"
        response = "VLM: Đã chuyển mục tiêu thành NGƯỜI (person)."
    elif "dừng" in msg or "stop" in msg:
        global_runner.mission["mode"] = "stop"
        response = "VLM: Đã nhận lệnh Dừng khẩn cấp."
    else:
        # Giả lập lệnh bất kỳ
        global_runner.mission["target"] = "unknown" 
        response = f"VLM: Đã nhận lệnh '{req.message}'. Đang tự phân tích ngữ nghĩa..."
        
    return {"response": response}


def run_uvicorn(port):
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

def start_dashboard(runner, port=8080):
    """
    Hàm khởi động Dashboard ngầm dưới dạng Thread.
    Được gọi từ main.py trước khi runner.run() bắt đầu vòng lặp.
    """
    global global_runner
    global_runner = runner
    print(f"🚀 [Microservices] Bật Web Dashboard API tại cổng {port} (Background Thread)")
    t = threading.Thread(target=run_uvicorn, args=(port,), daemon=True)
    t.start()
