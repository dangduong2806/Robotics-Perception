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

class CommandRoomRequest(BaseModel):
    room: str

# Hardcoded safe teleport poses in the hallways (5-7m away from signs, clear line of sight, facing the rooms)
SAFE_TELEPORT_POSES = {
    "Reception": {"x": -6.4, "y": 3.2, "z": 0.5, "yaw": 0.0},        # Trong sảnh chờ, nhìn về phía quầy lễ tân (x=-0.4)
    "Ward A": {"x": -4.4, "y": -13.4, "z": 0.5, "yaw": 3.14159},    # Trong hành lang dọc phía tây, nhìn về phía Ward A (x=-10.4)
    "Ward B": {"x": 4.4, "y": -17.0, "z": 0.5, "yaw": 0.0},         # Trong hành lang dọc phía đông, nhìn về phía Ward B (x=10.4)
    "ICU": {"x": 0.0, "y": 8.5, "z": 0.5, "yaw": 3.14159},          # Trong hành lang dọc trung tâm, nhìn về phía ICU (x=-6.0)
    "Pharmacy": {"x": 0.0, "y": 5.6, "z": 0.5, "yaw": 0.0},          # Trong hành lang dọc trung tâm, nhìn về phía Pharmacy (x=6.7)
}

def quaternion_from_euler(roll, pitch, yaw):
    import math
    cy = math.cos(yaw * 0.5)
    sy = math.sin(yaw * 0.5)
    cp = math.cos(pitch * 0.5)
    sp = math.sin(pitch * 0.5)
    cr = math.cos(roll * 0.5)
    sr = math.sin(roll * 0.5)
    return {
        "w": cy * cp * cr + sy * sp * sr,
        "x": cy * cp * sr - sy * sp * cr,
        "y": sy * cp * sr + cy * sp * cr,
        "z": sy * cp * cr - cy * sp * sr
    }

@app.post("/api/robot/command_room")
def api_command_room(req: CommandRoomRequest, user: dict = Depends(get_current_user)):
    from src.core.robot_state import set_thread_robot_namespace
    from pathlib import Path
    import subprocess
    import yaml

    robot_name = get_robot_name_for_user(user["username"])
    set_thread_robot_namespace(robot_name)

    room_name = req.room
    safe_pose = SAFE_TELEPORT_POSES.get(room_name)

    if not safe_pose:
        # Fallback to reading YAML if not in hardcoded list
        try:
            scene_candidates = [
                Path("/workspace/src/robot_bringup/config/ros2/hospital_semantic_scene.yaml"),
                Path("unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml"),
            ]
            scene_path = next((path for path in scene_candidates if path.exists()), None)
            if scene_path is None:
                raise FileNotFoundError("hospital_semantic_scene.yaml not found")

            with scene_path.open("r", encoding="utf-8") as f:
                scene = yaml.safe_load(f) or {}

            for sign in scene.get("room_signs", []):
                if sign.get("label") == room_name:
                    p = sign["pose"]
                    # Calculate naive offset (move 5m backwards along yaw)
                    import math
                    yaw = p["yaw"]
                    safe_pose = {
                        "x": p["x"] - 5.0 * math.cos(yaw),
                        "y": p["y"] - 5.0 * math.sin(yaw),
                        "z": 0.5,
                        "yaw": yaw
                    }
                    break
        except Exception as e:
            print(f"Error reading YAML for room parsing: {e}")

    if not safe_pose:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy tọa độ phòng: {room_name}")

    print(f"📍 [Command] User: {user['username']} | Robot: {robot_name} | Target Room: {room_name}")
    print(f"📍 [Command] Teleporting to safe pose: {safe_pose} (Hardcoded to avoid obstacles)")

    # 1. Teleport via Gazebo service
    q = quaternion_from_euler(0, 0, safe_pose["yaw"])
    gz_req = (
        f"name: \"{robot_name}\", "
        f"position: {{x: {safe_pose['x']}, y: {safe_pose['y']}, z: {safe_pose['z']}}}, "
        f"orientation: {{w: {q['w']}, x: {q['x']}, y: {q['y']}, z: {q['z']}}}"
    )
    cmd = [
        "gz", "service", "-s", "/world/map/set_pose",
        "--reqtype", "gz.msgs.Pose",
        "--reptype", "gz.msgs.Boolean",
        "--timeout", "2000",
        "--req", gz_req
    ]

    try:
        subprocess.run(cmd, check=False)
    except Exception as e:
        print(f"⚠️ [Command] Teleport execution failed: {e}")

    # 2. Wait for physics to settle
    time.sleep(2.0)

    # 3. Push navigation mission
    shared_mission_manager.push_mission({
        "mode": "navigate",
        "target": room_name
    })

    print(f"📍 [Command] Mission pushed for {robot_name}: navigate to {room_name}")
    return {"message": f"Đã ra lệnh di chuyển tới {room_name}"}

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
