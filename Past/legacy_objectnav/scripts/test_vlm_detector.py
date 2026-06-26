#!/usr/bin/env python3
import sys
import os
import numpy as np

# Add project root to sys.path so we can import src
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.perception.vlm_detector import VlmDetector

def run_parser_tests():
    print("=== Testing VlmDetector Coordinate Parsing ===")
    
    detector = VlmDetector(load_model=False)
    
    # Test case 1: Qwen-VL tag format (ymin, xmin, ymax, xmax out of 1000)
    # Image dimensions: width=600, height=400
    # Input: ymin=100, xmin=200, ymax=800, xmax=900
    # Expected: x_min = 200/1000 * 600 = 120.0
    #           y_min = 100/1000 * 400 = 40.0
    #           x_max = 900/1000 * 600 = 540.0
    #           y_max = 800/1000 * 400 = 320.0
    text_qwen = "<box_2d>[100, 200, 800, 900]</box_2d>"
    box, conf = detector.parse_vlm_response(text_qwen, width=600, height=400)
    print(f"Case 1 (Qwen-VL tag): {box}, confidence={conf}")
    assert box == [120.0, 40.0, 540.0, 320.0], f"Failed Qwen tag. Got {box}"
    
    # Test case 1b: Qwen-VL tag format without brackets or with spaces
    text_qwen_space = "Based on the image, the coordinates are <box_2d> (100, 200, 800, 900) </box_2d>."
    box, conf = detector.parse_vlm_response(text_qwen_space, width=600, height=400)
    print(f"Case 1b (Qwen-VL spaced): {box}, confidence={conf}")
    assert box == [120.0, 40.0, 540.0, 320.0], f"Failed Qwen spaced tag. Got {box}"

    # Test case 2: Standard JSON format with absolute coordinates
    text_json_abs = '{"box": [100.5, 200.5, 300.5, 399.5]}'
    box, conf = detector.parse_vlm_response(text_json_abs, width=600, height=400)
    print(f"Case 2 (JSON absolute): {box}, confidence={conf}")
    assert box == [100.5, 200.5, 300.5, 399.5], f"Failed JSON absolute. Got {box}"

    # Test case 3: JSON format with normalized float coordinates [0.0 - 1.0]
    # Image dimensions: width=500, height=300
    # Input: [0.1, 0.2, 0.9, 0.8]
    # Expected: [50.0, 60.0, 450.0, 240.0]
    text_json_norm = '{"box": [0.1, 0.2, 0.9, 0.8], "confidence": 0.95}'
    box, conf = detector.parse_vlm_response(text_json_norm, width=500, height=300)
    print(f"Case 3 (JSON normalized): {box}, confidence={conf}")
    assert box == [50.0, 60.0, 450.0, 240.0], f"Failed JSON normalized. Got {box}"
    assert conf == 0.95, f"Expected confidence 0.95, got {conf}"

    # Test case 4: Markdown wrapped JSON
    text_markdown = "Here is the result:\n```json\n{\n  \"box\": [50, 60, 150, 160]\n}\n```"
    box, conf = detector.parse_vlm_response(text_markdown, width=500, height=300)
    print(f"Case 4 (Markdown JSON): {box}, confidence={conf}")
    assert box == [50.0, 60.0, 150.0, 160.0], f"Failed Markdown JSON. Got {box}"

    # Test case 5: Regex fallback for raw coordinates in text
    text_raw = "I detected the target object at bounding box coordinates [40, 50, 140, 150] in pixel units."
    box, conf = detector.parse_vlm_response(text_raw, width=500, height=300)
    print(f"Case 5 (Regex fallback): {box}, confidence={conf}")
    assert box == [40.0, 50.0, 140.0, 150.0], f"Failed Regex fallback. Got {box}"

    # Test case 6: Not detected / null box
    text_null = '{"box": null}'
    box, conf = detector.parse_vlm_response(text_null, width=500, height=300)
    print(f"Case 6 (Null detection): {box}, confidence={conf}")
    assert box is None, f"Expected None, got {box}"
    assert conf == 0.0, f"Expected confidence 0.0, got {conf}"

    # Test case 7: Invalid coordinate boundaries enforcement
    # Input coordinates extend outside [0, width] / [0, height]
    text_oob = '{"box": [-10, -20, 700, 500]}'
    box, conf = detector.parse_vlm_response(text_oob, width=500, height=300)
    print(f"Case 7 (Boundary enforcement): {box}, confidence={conf}")
    assert box == [0.0, 0.0, 500.0, 300.0], f"Failed boundary enforcement. Got {box}"

    print("✅ All coordinate parser tests passed!")

if __name__ == "__main__":
    try:
        run_parser_tests()
        print("\n🎉 VLM detector verification script succeeded!")
    except Exception as e:
        print(f"\n❌ Verification failed: {e}")
        sys.exit(1)
