import threading
import time
import cv2
import uvicorn
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel

from src.core import shared_robot_state, shared_mission_manager
from src.backend.auth import register_user, authenticate_user, create_token, verify_token

app = FastAPI(title="C2 Autonomy Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Token không hợp lệ hoặc đã hết hạn")
    return payload

class AuthRequest(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    message: str

def get_robot_name_for_user(username: str):
    from main import active_robots, active_robots_lock
    with active_robots_lock:
        data = active_robots.get(username)
        if data:
            return data["robot_name"]
    return "smb_arl_1"

def generate_frames(robot_name: str, annotated: bool = True):
    """
    Liên tục lấy frame mới nhất từ shared_robot_state và stream qua HTTP (MJPEG).
    """
    from src.core.robot_state import set_thread_robot_namespace
    set_thread_robot_namespace(robot_name)
    while True:
        frame = shared_robot_state.latest_annotated_rgb if annotated else None
        if frame is None:
            frame = shared_robot_state.latest_rgb
        
        if frame is not None:
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            ret, buffer = cv2.imencode('.jpg', bgr_frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        time.sleep(0.05)

def generate_top_frames(robot_name: str):
    """
    Liên tục lấy frame mới nhất từ shared_robot_state.latest_top (Camera từ trên xuống)
    và stream qua HTTP (MJPEG).
    """
    from src.core.robot_state import set_thread_robot_namespace
    set_thread_robot_namespace(robot_name)
    while True:
        frame = shared_robot_state.latest_top
        
        if frame is not None:
            bgr_frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
            ret, buffer = cv2.imencode('.jpg', bgr_frame)
            if ret:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
        
        time.sleep(0.05)

@app.post("/api/auth/register")
def api_register(req: AuthRequest):
    if not req.username or not req.password:
        raise HTTPException(status_code=400, detail="Vui lòng điền đầy đủ username và password")
    success = register_user(req.username, req.password)
    if not success:
        raise HTTPException(status_code=400, detail="Tài khoản đã tồn tại")
    return {"message": "Đăng ký thành công"}

@app.post("/api/auth/login")
def api_login(req: AuthRequest):
    user = authenticate_user(req.username, req.password)
    if not user:
        raise HTTPException(status_code=401, detail="Tên đăng nhập hoặc mật khẩu không chính xác")
    token = create_token(user["username"], user["role"])
    return {"token": token, "username": user["username"], "role": user["role"]}

@app.post("/api/robot/spawn")
def api_spawn_robot(user: dict = Depends(get_current_user)):
    from main import active_robots, active_robots_lock, spawn_robot_and_start_autopilot
    username = user["username"]
    
    with active_robots_lock:
        if username in active_robots:
            raise HTTPException(status_code=400, detail=f"Bạn đã sở hữu robot {active_robots[username]['robot_name']}.")
        count = len(active_robots)
        if count >= 3:
            raise HTTPException(status_code=400, detail="Hệ thống đã đạt giới hạn tối đa 3 robot mô phỏng.")
        
        idx = count + 1
        robot_name = f"smb_arl_{idx}"
        x = 2.0 * (idx - 1)
        y = 15.0
        z = 0.5
        yaw = -1.570796

    res = spawn_robot_and_start_autopilot(username, robot_name, x, y, z, yaw)
    if not res["success"]:
        raise HTTPException(status_code=400, detail=res["message"])
    return {"message": res["message"], "robot_name": robot_name}

@app.get("/stream/front")
def stream_front(token: str = None):
    robot_name = "smb_arl_1"
    if token:
        payload = verify_token(token)
        if payload:
            robot_name = get_robot_name_for_user(payload["username"])
    return StreamingResponse(generate_frames(robot_name, annotated=True), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/stream/front/raw")
def stream_front_raw(token: str = None):
    robot_name = "smb_arl_1"
    if token:
        payload = verify_token(token)
        if payload:
            robot_name = get_robot_name_for_user(payload["username"])
    return StreamingResponse(generate_frames(robot_name, annotated=False), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/stream/top")
def stream_top(token: str = None):
    robot_name = "smb_arl_1"
    if token:
        payload = verify_token(token)
        if payload:
            robot_name = get_robot_name_for_user(payload["username"])
    return StreamingResponse(generate_top_frames(robot_name), media_type="multipart/x-mixed-replace; boundary=frame")

@app.get("/api/status")
def get_robot_status(user: dict = Depends(get_current_user)):
    from src.core.robot_state import set_thread_robot_namespace
    robot_name = get_robot_name_for_user(user["username"])
    set_thread_robot_namespace(robot_name)
    perception = shared_robot_state.latest_perception
    safety_map = perception.get("safety_map", {}) if perception else {}
    road_map = safety_map.get("road_map", {}) if safety_map else {}
    return {
        "pose": shared_robot_state.pose,
        "goal": shared_robot_state.goal,
        "status": shared_robot_state.status,
        "battery": shared_robot_state.battery,
        "speed": shared_robot_state.speed,
        "spawned": shared_robot_state.spawned,
        "perception": {
            "detection_count": len(perception.get("detections", [])) if perception else 0,
            "danger_count": safety_map.get("danger_count", 0),
            "safety_status": safety_map.get("status"),
            "blocked_ahead": safety_map.get("blocked_ahead", False),
            "object_blocked_ahead": safety_map.get("object_blocked_ahead", False),
            "pointcloud_blocked_ahead": safety_map.get("pointcloud_blocked_ahead", False),
            "road_available": road_map.get("available", False),
            "road_status": road_map.get("status", safety_map.get("status")),
            "free_space_confidence": road_map.get("free_space_confidence"),
            "safe_line_x": road_map.get("safe_line_x"),
            "steering_error": road_map.get("steering_error"),
            "pointcloud_obstacle_points": road_map.get("pointcloud_obstacle_points", 0),
        },
        "planner": shared_robot_state.latest_plan,
        "command": shared_robot_state.latest_command,
    }

@app.get("/api/perception")
def get_robot_perception(user: dict = Depends(get_current_user)):
    from src.core.robot_state import set_thread_robot_namespace
    robot_name = get_robot_name_for_user(user["username"])
    set_thread_robot_namespace(robot_name)
    return shared_robot_state.latest_perception

@app.post("/api/chat")
async def chat_vlm(req: ChatRequest, user: dict = Depends(get_current_user)):
    from src.core.robot_state import set_thread_robot_namespace
    robot_name = get_robot_name_for_user(user["username"])
    set_thread_robot_namespace(robot_name)
    
    from src.agent.embodied_agent import shared_embodied_agent
    response = shared_embodied_agent.chat(req.message)
    return {"response": response}

def run_uvicorn(port):
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="warning")

def start_dashboard(runner=None, port=8080):
    print(f"🚀 [Microservices] Bật Web Dashboard API tại cổng {port}")
    t = threading.Thread(target=run_uvicorn, args=(port,), daemon=True)
    t.start()
