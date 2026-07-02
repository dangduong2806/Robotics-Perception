import os
import re
import json
import yaml
import numpy as np
from typing import Tuple, List, Optional
from openai import OpenAI
from .base_detector import BaseDetector
from src.utils.hf_client import load_env, numpy_to_base64

class VlmDetector(BaseDetector):
    """
    VLM-based detector that uses OpenAI GPT-4o-mini vision model
    to perform visual grounding (object localization).
    """
    def __init__(self, config_path: str = None, load_model: bool = True):
        load_env()

        # Default fallback configurations
        self.model_id = "gpt-4o-mini"
        self.default_confidence = 0.95
        
        # Load from config file if provided
        if config_path and os.path.exists(config_path):
            try:
                with open(config_path, "r", encoding="utf-8") as f:
                    config = yaml.safe_load(f)
                    if config:
                        self.model_id = config.get("model_id", self.model_id)
                        self.default_confidence = config.get("default_confidence", self.default_confidence)
            except Exception as e:
                print(f"⚠️ Error loading VLM config: {e}. Using defaults.")

        self.base_url = os.environ.get("OPENAI_BASE_URL", "").strip()
        self.api_key = self._resolve_api_key()
        client_kwargs = {"api_key": self.api_key}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url
        self.client = OpenAI(**client_kwargs)
        provider_label = self.base_url or "OpenAI"
        print(
            f"📡 Initialized VLM Detector using vision API "
            f"(Model: {self.model_id}, Provider: {provider_label})"
        )

    def _resolve_api_key(self) -> str:
        if self.base_url and "openrouter.ai" in self.base_url:
            return os.environ.get("OPENROUTER_API_KEY", "") or os.environ.get("OPENAI_API_KEY", "")
        return os.environ.get("OPENAI_API_KEY", "") or os.environ.get("OPENROUTER_API_KEY", "")

    def detect(self, image_array: np.ndarray, target_name: str) -> Tuple[Optional[List[float]], float]:
        """
        Detect a target object using the OpenAI Vision API and parse its coordinates.
        
        Args:
            image_array (np.ndarray): The input RGB image frame.
            target_name (str): The name of the target object to locate.
            
        Returns:
            Tuple[Optional[List[float]], float]: Bounding box [x_min, y_min, x_max, y_max] (or None) and confidence score.
        """
        if image_array is None or target_name is None:
            return None, 0.0
            
        height, width = image_array.shape[:2]
        
        try:
            # 1. Convert numpy array to Base64 compressed image
            image_base64 = numpy_to_base64(image_array)
            
            # 2. Build visual grounding prompt
            prompt = (
                f"Identify the object: '{target_name}' in the image.\n"
                f"The image dimensions are: width={width}, height={height}.\n\n"
                "You must respond in this JSON format:\n"
                f"{{\"box\": [x_min, y_min, x_max, y_max]}} where coordinates are in pixels (0 to {width} for x, 0 to {height} for y).\n"
                "If the object is not detected or not present, return: {\"box\": null}\n\n"
                "Do not write any explanation, markdown, or text other than the raw JSON."
            )
            
            # 3. Call OpenAI API
            response = self.client.chat.completions.create(
                model=self.model_id,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=150,
                response_format={"type": "json_object"}
            )
            response_text = response.choices[0].message.content
            
            # 3.5 Log the interaction
            try:
                os.makedirs("/tmp/c2_hospital_live", exist_ok=True)
                with open("/tmp/c2_hospital_live/vlm_interactions.log", "a", encoding="utf-8") as log_file:
                    import datetime
                    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    log_file.write(f"\n[{ts}] ===== VLM DETECTOR INTERACTION =====\n")
                    log_file.write(f"MODEL: {self.model_id}\n")
                    log_file.write(f"TARGET: {target_name}\n")
                    log_file.write(f"PROMPT:\n{prompt}\n")
                    log_file.write(f"----- VLM DETECTOR RESPONSE -----\n")
                    log_file.write(f"{response_text}\n")
                    log_file.write("======================================\n")
            except Exception as log_e:
                print(f"⚠️ Could not write VLM log: {log_e}")
            
            # 4. Parse response coordinates
            box, confidence = self.parse_vlm_response(response_text, width, height)
            return box, confidence
            
        except Exception as e:
            print(f"❌ VlmDetector API inference or parsing error: {e}")
            import traceback
            traceback.print_exc()
            return None, 0.0

    def parse_vlm_response(self, text: str, width: int, height: int) -> Tuple[Optional[List[float]], float]:
        """
        Parses coordinates from VLM response text supporting JSON, Qwen-VL tags, and raw lists.
        
        Args:
            text (str): Raw string response from VLM.
            width (int): Target width of image.
            height (int): Target height of image.
            
        Returns:
            Tuple[Optional[List[float]], float]: (bounding_box, confidence)
        """
        if not text:
            return None, 0.0
            
        clean_text = text.strip()
        
        # Scenario A: Check Qwen-VL tag format: <box_2d>[ymin, xmin, ymax, xmax]</box_2d>
        qwen_box_pattern = r"<box_2d>\s*[\(\[\s]*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*[\)\]\s]*</box_2d>"
        qwen_match = re.search(qwen_box_pattern, clean_text, re.IGNORECASE)
        if qwen_match:
            try:
                ymin, xmin, ymax, xmax = map(float, qwen_match.groups())
                # Scale from 1000 back to actual pixel dimensions
                x_min = (xmin / 1000.0) * width
                y_min = (ymin / 1000.0) * height
                x_max = (xmax / 1000.0) * width
                y_max = (ymax / 1000.0) * height
                
                # Enforce boundaries
                x_min = max(0.0, min(x_min, float(width)))
                y_min = max(0.0, min(y_min, float(height)))
                x_max = max(x_min, min(x_max, float(width)))
                y_max = max(y_min, min(y_max, float(height)))
                
                return [x_min, y_min, x_max, y_max], self.default_confidence
            except Exception as e:
                print(f"⚠️ Error parsing Qwen-VL tags: {e}")

        # Scenario B: Try JSON parsing
        json_clean = clean_text
        if "```" in json_clean:
            blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)\s*```", json_clean)
            if blocks:
                json_clean = blocks[0].strip()

        if not json_clean.startswith("{") and "{" in json_clean:
            start_idx = json_clean.find("{")
            end_idx = json_clean.rfind("}")
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_clean = json_clean[start_idx:end_idx + 1]

        try:
            data = json.loads(json_clean)
            box_data = data.get("box", None)
            confidence = data.get("confidence", data.get("score", self.default_confidence))
            
            if box_data is None:
                return None, 0.0
                
            if isinstance(box_data, list) and len(box_data) == 4:
                coords = [float(c) for c in box_data]
                
                # Check if coordinates are normalized between 0 and 1
                if all(0.0 <= c <= 1.0 for c in coords) and (width > 1 and height > 1):
                    coords = [
                        coords[0] * width,
                        coords[1] * height,
                        coords[2] * width,
                        coords[3] * height
                    ]
                
                # Boundaries validation
                coords[0] = max(0.0, min(coords[0], float(width)))
                coords[1] = max(0.0, min(coords[1], float(height)))
                coords[2] = max(coords[0], min(coords[2], float(width)))
                coords[3] = max(coords[1], min(coords[3], float(height)))
                
                return coords, float(confidence)
        except (json.JSONDecodeError, ValueError, TypeError):
            pass

        # Scenario C: Regex fallback for any array of 4 numbers [num, num, num, num]
        array_pattern = r"\[\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\]"
        array_match = re.search(array_pattern, clean_text)
        if array_match:
            try:
                coords = [float(v) for v in array_match.groups()]
                # Check if normalized 0-1
                if all(0.0 <= c <= 1.0 for c in coords) and (width > 1 and height > 1):
                    coords = [
                        coords[0] * width,
                        coords[1] * height,
                        coords[2] * width,
                        coords[3] * height
                    ]
                
                coords[0] = max(0.0, min(coords[0], float(width)))
                coords[1] = max(0.0, min(coords[1], float(height)))
                coords[2] = max(coords[0], min(coords[2], float(width)))
                coords[3] = max(coords[1], min(coords[3], float(height)))
                
                return coords, self.default_confidence
            except Exception:
                pass

        print(f"⚠️ Could not parse coordinates from VLM response: {text}")
        return None, 0.0
