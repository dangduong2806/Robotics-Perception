import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import cv2
import base64
import os
import requests
import numpy as np

class ROS2VLM(Node):
    def __init__(self):
        super().__init__('ros2_vlm')
        self.api_key = os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            self.get_logger().error("OPENAI_API_KEY is not set! Please export it before running.")
            return

        # Chỉ subscribe vào camera góc nhìn thứ nhất (front_camera)
        self.subscription = self.create_subscription(
            Image,
            '/front_camera/image_raw',
            self.image_callback,
            10
        )
        self.frame_count = 0
        self.get_logger().info("VLM Node đã khởi động! Đang chờ ảnh từ Camera...")

    def image_callback(self, msg):
        # Giới hạn tần suất gọi API (cứ 100 frame gọi 1 lần để tiết kiệm tiền)
        self.frame_count += 1
        if self.frame_count % 100 != 0:
            return

        self.get_logger().info("Đang phân tích hình ảnh bằng GPT-4o-mini...")
        
        # Convert ROS Image to OpenCV Image
        img_array = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, -1))
        
        # Chuyển BGR (OpenCV) sang RGB
        img_rgb = cv2.cvtColor(img_array, cv2.COLOR_BGR2RGB)
        
        # Encode sang Base64
        _, buffer = cv2.imencode('.jpg', img_rgb)
        base64_image = base64.b64encode(buffer).decode('utf-8')

        # Gọi OpenAI API
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {
            "model": "gpt-4o-mini",
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Bạn là một AI điều khiển robot. Hãy miêu tả những gì bạn thấy trước mắt. Có vật cản nào không? Hãy trả lời ngắn gọn."},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]
                }
            ],
            "max_tokens": 100
        }

        try:
            response = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            result = response.json()
            if "choices" in result:
                description = result["choices"][0]["message"]["content"]
                self.get_logger().info(f"VLM Phân tích: {description}")
            else:
                self.get_logger().error(f"Lỗi API: {result}")
        except Exception as e:
            self.get_logger().error(f"Không thể kết nối API: {e}")

def main(args=None):
    rclpy.init(args=args)
    vlm_node = ROS2VLM()
    rclpy.spin(vlm_node)
    vlm_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
