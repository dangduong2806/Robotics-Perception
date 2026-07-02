import os
import time
import base64
import random
import requests
import numpy as np
from huggingface_hub import InferenceClient

# Custom manual dotenv loader since python-dotenv might not be installed
def load_env(env_path=".env"):
    """
    Manually parse the .env file to load environment variables.
    """
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, val = line.split("=", 1)
                    # Clean up keys and values (strip whitespace and surrounding quotes)
                    key = key.strip()
                    val = val.strip().strip("'").strip('"')
                    os.environ[key] = val

# Load variables from .env
load_env()

# Retrieve API keys and configurations
HF_API_TOKEN = os.environ.get("HF_API_TOKEN", "")
# Default VLM model for image understanding
DEFAULT_MODEL = os.environ.get("HF_MODEL", "Qwen/Qwen2-VL-7B-Instruct")

def numpy_to_base64(image_np: np.ndarray, quality: int = 85) -> str:
    """
    Compresses a numpy RGB frame (commonly from AI2-THOR) to JPEG 
    and encodes it to a Base64 string.
    
    Args:
        image_np (np.ndarray): The input RGB image array.
        quality (int): JPEG quality from 0 to 100 (default: 85).
        
    Returns:
        str: Base64 encoded string of the compressed JPEG image.
    """
    if image_np is None:
        raise ValueError("Image array cannot be None")

    try:
        import cv2

        if len(image_np.shape) == 3 and image_np.shape[2] == 3:
            bgr_frame = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
        else:
            bgr_frame = image_np

        success, encoded_img = cv2.imencode(
            ".jpg", bgr_frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        )
        if not success:
            raise RuntimeError("Failed to compress numpy array to JPEG image.")
        return base64.b64encode(encoded_img.tobytes()).decode("utf-8")
    except ImportError:
        from io import BytesIO
        from PIL import Image

        image = Image.fromarray(image_np.astype("uint8"))
        buffer = BytesIO()
        image.save(buffer, format="JPEG", quality=quality)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

def send_request(image_base64: str, prompt: str, model_id: str = None, 
                 timeout: int = 30, max_retries: int = 3, 
                 backoff_factor: float = 2.0) -> str:
    """
    Sends an image and a text prompt to the Hugging Face Inference API.
    Handles networking timeouts and retries (including model loading 503 errors).
    
    Args:
        image_base64 (str): Base64 encoded string of the image.
        prompt (str): Text instructions/questions for the vision model.
        model_id (str): The HF model ID (default is DEFAULT_MODEL).
        timeout (int): Timeout for HTTP requests in seconds (default: 30).
        max_retries (int): Maximum number of retry attempts for transient errors (default: 3).
        backoff_factor (float): Multiplier for exponential backoff (default: 2.0).
        
    Returns:
        str: Response text from the model.
    """
    model = model_id or DEFAULT_MODEL
    token = HF_API_TOKEN
    
    if not token:
        raise ValueError("Hugging Face Token (HF_API_TOKEN) is not set in environment or .env file.")
        
    client = InferenceClient(
        api_key=token,
        timeout=timeout
    )
    
    attempt = 0
    while attempt <= max_retries:
        try:
            print(f"📡 Sending request to Hugging Face (Model: {model}) - Attempt {attempt + 1}/{max_retries + 1}...")
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text", 
                                "text": prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            if attempt == max_retries:
                raise
                
            # Check for HTTP response status codes
            status_code = None
            if hasattr(e, "response") and e.response is not None:
                status_code = getattr(e.response, "status_code", None)
            
            # Check for model loading error (HF standard status 503 for loading models)
            if status_code == 503:
                try:
                    error_json = e.response.json()
                    estimated_time = error_json.get("estimated_time", 20.0)
                    print(f"⚠️ Hugging Face model is loading. Estimated time: {estimated_time}s.")
                except Exception:
                    estimated_time = 20.0
                    print("⚠️ Hugging Face model is loading (503 Service Unavailable).")
                
                # Sleep and retry
                time.sleep(estimated_time)
                attempt += 1
                continue
                
            # If server error or rate limited or request exception, retry with exponential backoff
            if status_code in [429, 500, 502, 504] or isinstance(e, requests.exceptions.RequestException):
                wait_time = backoff_factor * (2 ** attempt) + random.uniform(0, 1)
                print(f"⚠️ Error occurred (status={status_code}): {e}. Retrying in {wait_time:.2f}s...")
                time.sleep(wait_time)
                attempt += 1
                continue
                
            # Catch all: if we reached max retries, raise the error
            if attempt == max_retries:
                raise
                
            wait_time = backoff_factor * (2 ** attempt) + random.uniform(0, 1)
            print(f"⏳ Retrying in {wait_time:.2f}s due to unexpected error: {e}...")
            time.sleep(wait_time)
            attempt += 1
            
    raise RuntimeError("Max retries reached. Failed to send request to Hugging Face.")
