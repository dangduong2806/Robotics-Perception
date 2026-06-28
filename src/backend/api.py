import threading
import time
import cv2
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from src.core import shared_robot_state, shared_mission_manager
from src.perception.intent_classifier import VlmIntentClassifier

app = FastAPI(title="C2 Autonomy Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def generate_frames():
    """
    Liên tục lấy frame mới nhất từ shared_robot_state và stream qua HTTP (MJPEG).
    Hoàn toàn tách biệt khỏi simulation engine hay ROS runner.
    """
    while True:
        frame = shared_robot_state.latest_rgb
        
        if frame is not None:
            # OpenCV encode
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            ret, buffer = cv2.imencode('.jpg', bgr_frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        # Stream ở tốc độ 20 FPS (50ms)
        time.sleep(0.05)

def generate_top_frames():
    """
    Liên tục lấy frame mới nhất từ shared_robot_state.latest_top (Camera từ trên xuống)
    và stream qua HTTP (MJPEG).
    """
    while True:
        frame = shared_robot_state.latest_top
        
        if frame is not None:
            # OpenCV encode
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            ret, buffer = cv2.imencode('.jpg', bgr_frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        time.sleep(0.05)

@app.get("/stream/front")
def stream_front():
    """Luồng Video trực tiếp từ Robot cho Frontend (Đọc từ RobotState)"""
    return StreamingResponse(generate_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/stream/top")
def stream_top():
    """Luồng Video góc nhìn từ trên xuống cho Minimap"""
    return StreamingResponse(generate_top_frames(), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/api/status")
def get_robot_status():
    """Lấy toàn bộ trạng thái hiện tại của Robot để hiển thị lên Dashboard"""
    return {
        "pose": shared_robot_state.pose,
        "goal": shared_robot_state.goal,
        "status": shared_robot_state.status,
        "battery": shared_robot_state.battery,
        "speed": shared_robot_state.speed
    }

# --- Các tính năng tương tác VLM ---
class ChatRequest(BaseModel):
    message: str

@app.post("/api/chat")
async def chat_vlm(req: ChatRequest):
    """
    Nhận lệnh từ giao diện Web, gọi VLM Intent Classifier để dịch ý định (intent),
    và đẩy vào Mission Manager Queue. FastAPI đóng vai trò Gateway thuần túy.
    """
    # 1. Gateway dịch ý định bằng VlmIntentClassifier
    intent = VlmIntentClassifier.classify(req.message)
    
    # 2. Đẩy ý định mới vào hàng đợi nhiệm vụ để Planner đọc ở vòng lặp kế tiếp
    shared_mission_manager.push_mission(intent)
    
    # 3. Trả về phản hồi cho người dùng
    mode_text = intent["mode"].upper()
    target_text = f" -> {intent['target']}" if intent["target"] else ""
    response = f"VLM Gateway: Đã phân tích ý định và thêm vào hàng đợi: {mode_text}{target_text}"
    
    return {"response": response}

def run_uvicorn(port):
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

def start_dashboard(runner=None, port=8080):
    """
    Hàm khởi động Dashboard ngầm dưới dạng Thread.
    """
    print(f"🚀 [Microservices] Bật Web Dashboard API tại cổng {port} (Background Thread)")
    t = threading.Thread(target=run_uvicorn, args=(port,), daemon=True)
    t.start()
