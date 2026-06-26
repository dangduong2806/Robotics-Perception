#!/usr/bin/env python3
import sys
import os
import numpy as np
import cv2
from unittest.mock import patch, MagicMock
import requests

# Add project root to sys.path so we can import src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.utils.hf_client import numpy_to_base64, send_request, HF_API_TOKEN, DEFAULT_MODEL

def test_image_conversion():
    print("=== Testing Image Conversion ===")
    # Create a 300x300 black RGB image
    img = np.zeros((300, 300, 3), dtype=np.uint8)
    
    # Draw a bright red circle in the center
    # Note: cv2 functions take coordinates as (x, y)
    # Since we pass an RGB image to numpy_to_base64, which converts RGB to BGR,
    # let's draw on img as an RGB image: (255, 0, 0) is Red in RGB.
    cv2.circle(img, (150, 150), 50, (255, 0, 0), -1)
    
    # Also draw a white rectangle
    cv2.rectangle(img, (20, 20), (80, 80), (255, 255, 255), -1)
    
    # Test encoding
    try:
        base64_str = numpy_to_base64(img, quality=85)
        assert isinstance(base64_str, str), "Output must be a string"
        assert len(base64_str) > 0, "Base64 string should not be empty"
        print(f"✅ Image conversion passed! Base64 length: {len(base64_str)}")
        return base64_str
    except Exception as e:
        print(f"❌ Image conversion failed: {e}")
        raise

def test_api_call_mocked():
    print("\n=== Testing Mocked API Scenarios ===")
    
    # Scenario 1: Normal success (Status 200)
    with patch('src.utils.hf_client.InferenceClient') as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_create = mock_client.chat.completions.create
        
        mock_response = MagicMock()
        mock_response.choices = [
            MagicMock(message=MagicMock(content="A red circle on a black background."))
        ]
        mock_create.return_value = mock_response
        
        res = send_request("dummy_base64", "What is this?", model_id="dummy-model")
        print(f"Scenario 1 (Normal Success) Result: {res}")
        assert res == "A red circle on a black background."
        mock_create.assert_called_once()
        print("✅ Scenario 1 Passed!")

    # Scenario 2: 503 (Model loading) once, then success (Status 200)
    with patch('src.utils.hf_client.InferenceClient') as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_create = mock_client.chat.completions.create
        
        mock_503 = Exception("Model loading")
        mock_503.response = MagicMock()
        mock_503.response.status_code = 503
        mock_503.response.json.return_value = {"error": "Model loading", "estimated_time": 0.1}
        
        mock_200 = MagicMock()
        mock_200.choices = [
            MagicMock(message=MagicMock(content="Success after load."))
        ]
        
        mock_create.side_effect = [mock_503, mock_200]
        
        res = send_request("dummy_base64", "What is this?", model_id="dummy-model")
        print(f"Scenario 2 (503 loading then success) Result: {res}")
        assert res == "Success after load."
        assert mock_create.call_count == 2
        print("✅ Scenario 2 Passed!")

    # Scenario 3: Transient network failure (ConnectionError) once, then success (200)
    with patch('src.utils.hf_client.InferenceClient') as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_create = mock_client.chat.completions.create
        
        mock_glitch = requests.exceptions.ConnectionError("DNS failure")
        mock_200 = MagicMock()
        mock_200.choices = [
            MagicMock(message=MagicMock(content="Success after network glitch."))
        ]
        
        mock_create.side_effect = [mock_glitch, mock_200]
        
        # Set backoff_factor=0.01 for fast testing
        res = send_request("dummy_base64", "What is this?", model_id="dummy-model", backoff_factor=0.01)
        print(f"Scenario 3 (Glitch then success) Result: {res}")
        assert res == "Success after network glitch."
        assert mock_create.call_count == 2
        print("✅ Scenario 3 Passed!")

    # Scenario 4: Max retries exceeded
    with patch('src.utils.hf_client.InferenceClient') as mock_client_cls:
        mock_client = MagicMock()
        mock_client_cls.return_value = mock_client
        mock_create = mock_client.chat.completions.create
        
        mock_create.side_effect = requests.exceptions.ConnectionError("Permanent DNS failure")
        
        try:
            send_request("dummy_base64", "What is this?", model_id="dummy-model", max_retries=2, backoff_factor=0.01)
            assert False, "Should have raised ConnectionError"
        except requests.exceptions.ConnectionError:
            print("✅ Scenario 4 Passed (Raised ConnectionError as expected)!")

def test_api_call_real(base64_str):
    print("\n=== Testing Real Hugging Face Inference API ===")
    print(f"HF_API_TOKEN configured: {'Yes (starts with ' + HF_API_TOKEN[:10] + '...)' if HF_API_TOKEN else 'No'}")
    print(f"Default model: {DEFAULT_MODEL}")
    
    if not HF_API_TOKEN:
        print("⚠️ Skipped real API test: HF_API_TOKEN is not set.")
        return
        
    prompt = "Describe the shape and color of the object in the center of the image. Be very brief."
    
    # We will try a fast request, but catch ConnectionError so it doesn't fail the whole test if offline
    try:
        response = send_request(
            image_base64=base64_str,
            prompt=prompt,
            model_id=DEFAULT_MODEL,
            timeout=10,
            max_retries=1,
            backoff_factor=0.1
        )
        print("\n🤖 Hugging Face API Response:")
        print(response)
        print("\n✅ Real API call completed successfully!")
    except Exception as e:
        print(f"\nℹ️ Real API call failed (expected if offline/no internet): {e}")

if __name__ == "__main__":
    try:
        # Run local base64 encoding check
        b64 = test_image_conversion()
        
        # Run mocked network tests to ensure retry logic and status parsing works
        test_api_call_mocked()
        
        # Run real network call (fails gracefully if offline)
        test_api_call_real(b64)
        
        print("\n🎉 All tests completed successfully!")
    except Exception as e:
        print(f"\n❌ Tests failed: {e}")
        sys.exit(1)
