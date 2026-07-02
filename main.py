import argparse
import sys
from src.env import create_environment, load_env_config
from src.navigation import GroundPathController
from src.perception import GeometricSemanticPerception
from src.pipeline import AutonomyWorkflowRunner
from src.planning import SemanticGraphPlanner

import threading
import subprocess
import time
from pathlib import Path
from xml.etree import ElementTree as ET

cli_args = None
active_robots = {} # Mapping: { username: { "robot_name": robot_name, "env": env } }
active_robots_lock = threading.Lock()

def _prepare_spawn_sdf(robot_name: str) -> str:
    """Create a per-robot SDF so Gazebo DiffDrive listens to the bridge topic."""
    candidates = [
        Path("/workspace/src/ugv_gz/resources/robots/smb_arl/model.sdf"),
        Path("/workspace/install/ugv_gz/share/ugv_gz/resources/robots/smb_arl/model.sdf"),
        Path("unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz/resources/robots/smb_arl/model.sdf"),
    ]
    source_sdf = next((path for path in candidates if path.exists()), None)
    if source_sdf is None:
        raise FileNotFoundError(
            "Could not find smb_arl model.sdf in workspace/src, install, or local repo paths."
        )

    tree = ET.parse(source_sdf)
    root = tree.getroot()
    diff_drive = None
    for plugin in root.findall(".//plugin"):
        if plugin.get("name") == "gz::sim::systems::DiffDrive":
            diff_drive = plugin
            break
    if diff_drive is None:
        raise RuntimeError(f"DiffDrive plugin not found in {source_sdf}")

    topic = diff_drive.find("topic")
    if topic is None:
        topic = ET.SubElement(diff_drive, "topic")
    topic.text = f"/model/{robot_name}/cmd/vel"

    output_dir = Path("/tmp/c2_ugv_models") / robot_name
    output_dir.mkdir(parents=True, exist_ok=True)
    output_sdf = output_dir / "model.sdf"
    tree.write(output_sdf, encoding="utf-8", xml_declaration=True)
    print(f"🛠️ Prepared spawn SDF for {robot_name}: DiffDrive topic={topic.text}")
    return str(output_sdf)

def spawn_robot_and_start_autopilot(username: str, robot_name: str, x: float, y: float, z: float, yaw: float):
    global active_robots
    from src.core.robot_state import set_thread_robot_namespace, get_active_robot_state
    detector_arg = cli_args.detector if cli_args else None
    print(
        f"🧪 [Spawn] request username={username} robot_name={robot_name} "
        f"cli_args_present={cli_args is not None} detector_arg={detector_arg}",
        flush=True,
    )
    
    with active_robots_lock:
        if username in active_robots:
            return {"success": False, "message": f"Bạn đã sở hữu robot {active_robots[username]['robot_name']}."}
        if len(active_robots) >= 3:
            return {"success": False, "message": "Hệ thống đã đạt giới hạn tối đa 3 robot mô phỏng."}

    print(f"🤖 [Option A] Spawning robot model {robot_name} dynamically in Gazebo at x={x}, y={y}...")

    try:
        spawn_sdf = _prepare_spawn_sdf(robot_name)
    except Exception as e:
        print(f"Exception while preparing spawn SDF: {e}")
        return {"success": False, "message": f"Failed to prepare robot SDF: {e}"}
    
    spawn_cmd = [
        "ros2", "run", "ros_gz_sim", "create",
        "-world", "map",
        "-name", robot_name,
        "-file", spawn_sdf,
        "-x", str(x), "-y", str(y), "-z", str(z),
        "-Y", str(yaw)
    ]
    try:
        res = subprocess.run(spawn_cmd, capture_output=True, text=True, timeout=30)
        print(f"Spawn command output:\n{res.stdout}")
        if res.returncode != 0:
            print(f"Spawn command error:\n{res.stderr}")
            return {"success": False, "message": f"Failed to spawn robot in Gazebo: {res.stderr}"}
    except Exception as e:
        print(f"Exception during spawn: {e}")
        return {"success": False, "message": f"Exception during spawn: {e}"}
        
    time.sleep(3.0)
    
    def runner_target():
        from src.core.robot_state import set_thread_robot_namespace
        set_thread_robot_namespace(robot_name)
        
        try:
            from src.env import create_environment, load_env_config
            from src.navigation import GroundPathController
            from src.perception import GeometricSemanticPerception
            from src.pipeline import AutonomyWorkflowRunner
            from src.planning import SemanticGraphPlanner
            
            env_config_path = cli_args.env_config if cli_args else "configs/hospital_rosnav_live.yaml"
            env_config = load_env_config(env_config_path)
            
            # Rewrite topics in env_config to use robot_name namespace!
            if "topics" in env_config:
                for k, v in env_config["topics"].items():
                    if k not in ["tf", "clock"]:
                        env_config["topics"][k] = v.replace("smb_arl", robot_name)
            
            env = create_environment(env_config)
            
            with active_robots_lock:
                active_robots[username]["env"] = env
            
            detector = None
            if cli_args and cli_args.detector == "yolo":
                from src.perception import YoloDetector
                detector = YoloDetector(cli_args.yolo_config)
            elif cli_args and cli_args.detector == "vlm":
                from src.perception import VlmDetector
                detector = VlmDetector(cli_args.vlm_config)

            safety_detector = None
            safety_detector_arg = cli_args.safety_detector if cli_args else "auto"
            if safety_detector_arg != "none":
                if detector is not None and hasattr(detector, "detect_all"):
                    safety_detector = detector
                elif safety_detector_arg in {"auto", "yolo"}:
                    try:
                        from src.perception import YoloDetector
                        safety_detector = YoloDetector(cli_args.yolo_config)
                    except Exception as exc:
                        print(
                            "⚠️ [Spawn] safety_detector unavailable; "
                            f"continuing without CV safety overlay: {exc}",
                            flush=True,
                        )
            print(
                f"🧪 [Spawn] detector_instance={type(detector).__name__ if detector else 'None'} "
                f"detector_arg={cli_args.detector if cli_args else None} "
                f"safety_detector={type(safety_detector).__name__ if safety_detector else 'None'} "
                f"safety_detector_arg={safety_detector_arg}",
                flush=True,
            )
                
            semantic_costs = env.semantic_costs() if hasattr(env, "semantic_costs") else None
            perception = GeometricSemanticPerception(
                detector=detector,
                semantic_costs=semantic_costs,
                safety_detector=safety_detector,
            )
            planner = SemanticGraphPlanner()
            cmd_topic = env.status().topics.get("cmd_vel", f"/{robot_name}/cmd/vel")
            controller = GroundPathController(cmd_topic=cmd_topic)
            
            runner = AutonomyWorkflowRunner(
                env=env,
                perception=perception,
                planner=planner,
                controller=controller,
                mission={
                    "target": None,
                    "mode": "stop",
                    "question": None,
                },
                max_steps=cli_args.max_steps if cli_args else 999999,
                output_dir=cli_args.output_dir if cli_args else "data/test_images"
            )
            
            # Set spawned to True in thread-local context
            state = get_active_robot_state()
            state.spawned = True
            
            runner.run()
        except Exception as e:
            print(f"Exception inside background runner for {robot_name}: {e}")
            import traceback
            traceback.print_exc()

    with active_robots_lock:
        active_robots[username] = {
            "robot_name": robot_name,
            "env": None
        }
        
    t = threading.Thread(target=runner_target, daemon=True)
    t.start()
    
    return {"success": True, "message": f"Kích hoạt thành công robot {robot_name}."}

def main():
    global cli_args
    parser = argparse.ArgumentParser(description="Chạy API gateway và quản lý tự hành UGV.")
    parser.add_argument(
        "--env-config", 
        type=str, 
        default="configs/hospital_rosnav_live.yaml",
        help="Đường dẫn đến file cấu hình môi trường."
    )
    parser.add_argument(
        "--yolo-config", 
        type=str, 
        default="configs/yolo_config.yaml",
        help="Đường dẫn đến file cấu hình YOLO."
    )
    parser.add_argument(
        "--vlm-config", 
        type=str, 
        default="configs/vlm_config.yaml",
        help="Đường dẫn đến file cấu hình VLM."
    )
    parser.add_argument(
        "--detector", 
        type=str, 
        default="none",
        choices=["yolo", "vlm", "none"],
        help="Chọn mô hình detector."
    )
    parser.add_argument(
        "--safety-detector",
        type=str,
        default="auto",
        choices=["auto", "yolo", "none"],
        help="Detector CV dùng cho bounding box an toàn WAD."
    )
    parser.add_argument(
        "--target", 
        type=str, 
        default=None,
    )
    parser.add_argument(
        "--mission-mode",
        type=str,
        default="stop",
    )
    parser.add_argument(
        "--question",
        type=str,
        default=None,
    )
    parser.add_argument(
        "--max-steps", 
        type=int, 
        default=999999,
    )
    parser.add_argument(
        "--output-dir", 
        type=str, 
        default="data/test_images",
    )
    args = parser.parse_args()
    cli_args = args
    print(
        f"🧪 [Startup] env_config={args.env_config} detector={args.detector} "
        f"safety_detector={args.safety_detector} "
        f"yolo_config={args.yolo_config} vlm_config={args.vlm_config} "
        f"mission_mode={args.mission_mode}",
        flush=True,
    )
    
    # Khởi chạy uvicorn trong luồng chính (chặn)
    import uvicorn
    from src.backend.api import app
    print("🚀 [Web Server] Bắt đầu khởi chạy Web Dashboard & API Gateway tại cổng 8080...")
    try:
        uvicorn.run(app, host="0.0.0.0", port=8080)
    finally:
        with active_robots_lock:
            for username, data in active_robots.items():
                if data["env"] is not None:
                    print(f"🔌 Đang tắt kết nối simulator cho {data['robot_name']}...")
                    try:
                        data["env"].close()
                    except Exception:
                        pass
            print("✅ Đã tắt các robot thành công.")

if __name__ == "__main__":
    sys.modules.setdefault("main", sys.modules[__name__])
    main()
