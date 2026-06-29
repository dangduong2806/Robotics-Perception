import os
import json
from openai import OpenAI
from src.core import shared_robot_state, shared_mission_manager
from src.utils.hf_client import numpy_to_base64, send_request

# Custom Manual env loader (from hf_client) to load keys from .env
def load_env(env_path="/workspace/src/C2-App-139/.env"):
    if not os.path.exists(env_path):
        env_path = ".env"
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'").strip('"')
                    os.environ[key] = val

load_env()

class EmbodiedAgent:
    """
    Reasoning Agent (LLM) powered by OpenAI Chat Completions with Tool Calling.
    High-level mission router and VQA context resolver.
    """
    def __init__(self):
        self.api_key = os.environ.get("OPENAI_API_KEY", "")
        self.model_name = os.environ.get("DEFAULT_MODEL", "gpt-4o-mini")
        if "claude" in self.model_name.lower() or not self.model_name:
            self.model_name = "gpt-4o-mini"
            
        if not self.api_key:
            print("⚠️ WARNING: OPENAI_API_KEY is not set in environment or .env file.")
        
        # Initialize OpenAI Client
        self.client = OpenAI(api_key=self.api_key)
        
        # Define available tools (functions)
        self.tools = [
            {
                "type": "function",
                "function": {
                    "name": "navigate_to_room",
                    "description": "Send the robot to a specific target room, object or area in the hospital (e.g. 'door', 'person', 'bed').",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "target": {
                                "type": "string",
                                "description": "The exact name of the room or object destination (e.g. 'door', 'person')."
                            }
                        },
                        "required": ["target"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "explore_corridor",
                    "description": "Set the robot to autonomous exploration mode, searching the corridors for frontiers.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "stop_robot",
                    "description": "Immediately stop the robot movement and set state to STOP.",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "ask_vision_vqa",
                    "description": "Perform Visual Question Answering (VQA) using the robot's front RGB camera to inspect surroundings or identify objects.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "question": {
                                "type": "string",
                                "description": "The visual question about the surroundings (e.g. 'what is blocking the path?', 'is there a person ahead?')."
                            }
                        },
                        "required": ["question"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_robot_telemetry",
                    "description": "Query the robot's real-time telemetry (pose coordinates x/y/yaw, speed, battery level, current goal/state).",
                    "parameters": {
                        "type": "object",
                        "properties": {}
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "set_robot_speed",
                    "description": "Set the maximum allowed linear and/or angular speeds of the robot.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "linear_speed": {
                                "type": "number",
                                "description": "The desired max linear speed in m/s (default is 1.5)."
                            },
                            "angular_speed": {
                                "type": "number",
                                "description": "The desired max angular speed in rad/s (default is 1.0)."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "get_object_distance",
                    "description": "Calculate the exact physical distance to a specific target object or person in front of the robot using camera bounding box and LiDAR point cloud sensor fusion.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "object_name": {
                                "type": "string",
                                "description": "The name of the object to measure distance to (e.g. 'person', 'chair', 'bed', 'door')."
                            }
                        },
                        "required": ["object_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "move_forward",
                    "description": "Move the robot straight ahead by a relative distance in meters. Use this when the user says 'tiến lên phía trước' or 'đi thẳng'.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "distance_m": {
                                "type": "number",
                                "description": "The distance to move forward in meters (default is 2.0)."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "rotate_robot",
                    "description": "Rotate the robot by a relative angle in degrees (positive is counter-clockwise/left, negative is clockwise/right).",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "angle_deg": {
                                "type": "number",
                                "description": "The angle to rotate in degrees (e.g. 90 for left, -90 for right)."
                            }
                        },
                        "required": ["angle_deg"]
                    }
                }
            }
        ]

    def execute_tool(self, name, arguments):
        """Execute a tool local function call based on LLM choice"""
        print(f"🛠️ [Agent Tool] Calling function: {name} with args: {arguments}")
        try:
            if name == "navigate_to_room":
                target = arguments.get("target")
                shared_mission_manager.push_mission({"mode": "navigate", "target": target})
                return f"SUCCESS: Queued navigation task to target '{target}'."
                
            elif name == "explore_corridor":
                shared_mission_manager.push_mission({"mode": "explore", "target": None})
                return "SUCCESS: Queued autonomous exploration task."
                
            elif name == "stop_robot":
                shared_mission_manager.push_mission({"mode": "stop", "target": None})
                return "SUCCESS: Queued stop command."
                
            elif name == "move_forward":
                dist = arguments.get("distance_m", 2.0)
                shared_mission_manager.push_mission({"mode": "move_forward", "target_distance": float(dist)})
                return f"SUCCESS: Queued move forward task by {dist} meters."
                
            elif name == "rotate_robot":
                angle = arguments.get("angle_deg")
                shared_mission_manager.push_mission({"mode": "rotate", "target_angle_deg": float(angle)})
                return f"SUCCESS: Queued rotation task by {angle} degrees."
                
            elif name == "ask_vision_vqa":
                question = arguments.get("question")
                frame = shared_robot_state.latest_rgb
                if frame is None:
                    return "ERROR: Front camera feed is currently offline or black."
                
                # Compress and encode
                img_b64 = numpy_to_base64(frame)
                
                # Ask OpenAI GPT-4o-mini (VLM) for VQA
                print(f"👁️ [Vision Tool] Querying GPT-4o-mini (OpenAI VLM) with question: '{question}'...")
                client = OpenAI(api_key=self.api_key)
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": question},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{img_b64}"
                                    }
                                }
                            ]
                        }
                    ],
                    max_tokens=300
                )
                return f"VLM Visual Perception Response: {response.choices[0].message.content}"
                
            elif name == "get_robot_telemetry":
                telemetry = {
                    "pose": shared_robot_state.pose,
                    "goal": shared_robot_state.goal,
                    "status": shared_robot_state.status,
                    "battery": shared_robot_state.battery,
                    "speed": shared_robot_state.speed
                }
                return f"Robot Telemetry: {json.dumps(telemetry)}"
                
            elif name == "set_robot_speed":
                linear = arguments.get("linear_speed")
                angular = arguments.get("angular_speed")
                
                msg_parts = []
                if linear is not None:
                    shared_robot_state.max_linear_speed = float(linear)
                    msg_parts.append(f"linear speed to {linear} m/s")
                if angular is not None:
                    shared_robot_state.max_angular_speed = float(angular)
                    msg_parts.append(f"angular speed to {angular} rad/s")
                
                if not msg_parts:
                    return "ERROR: No speed parameters provided."
                
                return f"SUCCESS: Configured max " + " and ".join(msg_parts) + "."
                
            elif name == "get_object_distance":
                object_name = arguments.get("object_name")
                
                rgb = shared_robot_state.latest_rgb
                depth = shared_robot_state.latest_depth
                pc = shared_robot_state.latest_point_cloud
                
                if rgb is None:
                    return "ERROR: Front camera feed is currently offline."
                    
                # 1. Run local VLM Detector
                from src.perception.vlm_detector import VlmDetector
                detector = VlmDetector()
                box, confidence = detector.detect(rgb, object_name)
                
                if box is None:
                    return f"Object '{object_name}' was not detected in the current camera view."
                    
                # 2. Calculate distance using GeometricSemanticPerception logic
                from src.perception.semantic_perception import GeometricSemanticPerception
                perception = GeometricSemanticPerception()
                
                class DummyObservation:
                    def __init__(self, rgb_val, depth_val, pc_val):
                        self.rgb = rgb_val
                        self.depth = depth_val
                        self.point_cloud = pc_val
                        
                obs = DummyObservation(rgb, depth, pc)
                dist = perception._median_depth(obs, box)
                
                if dist is None:
                    return f"Object '{object_name}' was detected, but its exact distance could not be measured by the sensors (no depth or LiDAR feedback in the region)."
                    
                return f"SUCCESS: The target '{object_name}' is located at {dist:.2f} meters from the robot."
                
            else:
                return f"ERROR: Unknown tool function '{name}'."
        except Exception as e:
            return f"ERROR executing tool: {str(e)}"

    def chat(self, user_message: str) -> str:
        """Process chat message, invoke LLM, handle tool calls, and return final answer"""
        if not self.api_key:
            return "VLM Gateway: OpenAI API Key is missing. Please add it to your .env file."

        messages = [
            {
                "role": "system", 
                "content": (
                    "You are the Embodied AI Agent (the digital mind) of the SMB-ARL hospital robot. You control the physical robot and perceive the world through its camera and sensors.\n"
                    "You MUST use tools to interact with the robot and see the environment. Never guess, hallucinate, or say you don't have access if a tool is available.\n"
                    "Specifically:\n"
                    "1. If the user asks about what the robot sees, what is in front, what is in the corridor, or asks you to describe the camera view, you MUST call the `ask_vision_vqa` tool with the user's question.\n"
                    "2. If the user asks to navigate to a specific room or object, call `navigate_to_room`.\n"
                    "3. If the user gives a relative directional command like 'tiến lên', 'đi thẳng', 'move forward', call `move_forward`.\n"
                    "4. If the user asks to turn or rotate, call `rotate_robot`.\n"
                    "5. If the user asks to stop, call `stop_robot`.\n"
                    "4. If the user asks to change speed, call `set_robot_speed`.\n"
                    "5. If the user asks about coordinates, pose, battery, or speed, call `get_robot_telemetry`.\n"
                    "6. If the user asks how far an object or person is from the robot, or asks to measure the distance to a specific item, you MUST call the `get_object_distance` tool with the object name.\n"
                    "Be direct, helpful, and concise. Do not talk about general medical advice unless asked. Always explain what tool you used."
                )
            },
            {"role": "user", "content": user_message}
        ]

        try:
            # 1. First Chat Completion call
            response = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                tools=self.tools,
                tool_choice="auto"
            )
            
            response_message = response.choices[0].message
            tool_calls = response_message.tool_calls

            # 2. If the LLM wants to call one or more tools
            if tool_calls:
                # Add assistant message containing the tool calls to the thread
                messages.append(response_message)
                
                for tool_call in tool_calls:
                    function_name = tool_call.function.name
                    function_args = json.loads(tool_call.function.arguments)
                    
                    # Run the tool function locally
                    tool_result = self.execute_tool(function_name, function_args)
                    
                    # Append tool response
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": function_name,
                        "content": tool_result
                    })
                
                # 3. Call Chat Completion again with the tool output
                second_response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages
                )
                return second_response.choices[0].message.content
            else:
                # If no tool was chosen, return the text directly
                return response_message.content

        except Exception as e:
            print(f"❌ EmbodiedAgent Error: {e}")
            return f"VLM Gateway error: {str(e)}"

# Shared singleton instance
shared_embodied_agent = EmbodiedAgent()
