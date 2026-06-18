import os
import re
import json
import yaml
import numpy as np
import torch
from PIL import Image
from typing import Tuple, List, Optional
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
from .base_detector import BaseDetector

class VlmDetector(BaseDetector):
    """
    VLM-based detector that loads Qwen2-VL-2B-Instruct locally using PyTorch 
    and transformers to perform visual grounding (object localization).
    """
    def __init__(self, config_path: str = None, load_model: bool = True):
        # Default fallback configurations
        self.model_id = "Qwen/Qwen2-VL-2B-Instruct"
        self.default_confidence = 0.90
        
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

        if not load_model:
            self.model = None
            self.processor = None
            print("ℹ️ VlmDetector initialized in parser-only mode (model not loaded).")
            return

        # Determine target device (CUDA GPU if available, else CPU)
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"🖥️ Initializing local VLM Detector ({self.model_id}) on device: {self.device}")
        
        torch_dtype = torch.bfloat16 if self.device == "cuda" else torch.float32
        
        try:
            # Load model locally
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                self.model_id,
                torch_dtype=torch_dtype,
                device_map="auto"
            )
        except Exception as e:
            print(f"⚠️ device_map='auto' failed: {e}. Falling back to manual device assignment.")
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                self.model_id,
                torch_dtype=torch_dtype
            ).to(self.device)
            
        # Load processor
        self.processor = AutoProcessor.from_pretrained(self.model_id)
        print("✅ Local VLM model and processor successfully loaded!")

    def detect(self, image_array: np.ndarray, target_name: str) -> Tuple[Optional[List[float]], float]:
        """
        Detect a target object using local Qwen2-VL inference and parse its coordinates.
        
        Args:
            image_array (np.ndarray): The input RGB image frame.
            target_name (str): The name of the target object to locate.
            
        Returns:
            Tuple[Optional[List[float]], float]: Bounding box [x_min, y_min, x_max, y_max] (or None) and confidence score.
        """
        if image_array is None or target_name is None:
            return None, 0.0
            
        if self.model is None or self.processor is None:
            raise RuntimeError("VlmDetector model weights are not loaded (running in parser-only mode).")
            
        height, width = image_array.shape[:2]
        
        try:
            # 1. Convert numpy array to PIL Image
            image = Image.fromarray(image_array).convert("RGB")
            
            # 2. Build visual grounding prompt
            prompt = (
                f"Identify the object: '{target_name}' in the image.\n"
                f"The image dimensions are: width={width}, height={height}.\n\n"
                "You must respond in one of these formats:\n"
                f"1. A JSON object: {{\"box\": [x_min, y_min, x_max, y_max]}} where coordinates are in pixels (0 to {width} for x, 0 to {height} for y).\n"
                "2. Alternatively, use the Qwen-VL tag format: <box_2d>[ymin, xmin, ymax, xmax]</box_2d> where coordinates are normalized between 0 and 1000.\n"
                "3. If the object is not detected, return: {\"box\": null}\n\n"
                "Do not write any explanation or markdown other than the JSON or tag."
            )
            
            # 3. Construct chat message input
            messages = [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": image},
                        {"type": "text", "text": prompt}
                    ]
                }
            ]
            
            # 4. Prepare text and vision inputs using chat templates
            text = self.processor.apply_chat_template(
                messages, tokenize=False, add_generation_prompt=True
            )
            
            inputs = self.processor(
                text=[text],
                images=[image],
                padding=True,
                return_tensors="pt"
            ).to(self.model.device)
            
            # 5. Run inference locally (without network calls)
            with torch.no_grad():
                generated_ids = self.model.generate(**inputs, max_new_tokens=100)
            
            # Trim the inputs from generated ids
            generated_ids_trimmed = [
                out_ids[len(in_ids):] for in_ids, out_ids in zip(inputs.input_ids, generated_ids)
            ]
            
            # Decode the generated tokens to text
            response_text = self.processor.batch_decode(
                generated_ids_trimmed, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )[0]
            
            # 6. Parse response coordinates
            box, confidence = self.parse_vlm_response(response_text, width, height)
            return box, confidence
            
        except Exception as e:
            print(f"❌ Local VlmDetector inference or parsing error: {e}")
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
