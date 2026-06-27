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
        
        # Nhận diện API Key
        self.hf_token = os.environ.get("HF_API_TOKEN")
        self.openai_key = os.environ.get("OPENAI_API_KEY")
        
        if not self.hf_token and not self.openai_key:
            self.get_logger().error("Chưa có API Key! Hãy export HF_API_TOKEN hoặc OPENAI_API_KEY.")
            return

        if self.hf_token:
            self.get_logger().info("Đã nhận diện HF_API_TOKEN! Sẽ dùng HuggingFace (Qwen2-VL-7B).")
            # Cần cài huggingface_hub
            try:
                from huggingface_hub import InferenceClient
                self.hf_client = InferenceClient(api_key=self.hf_token, timeout=30)
            except ImportError:
                self.get_logger().error("Thiếu thư viện huggingface_hub. Vui lòng chạy: pip install huggingface_hub")
                return
        else:
            self.get_logger().info("Đã nhận diện OPENAI_API_KEY! Sẽ dùng OpenAI (GPT-4o-mini).")

        # SỬA LỖI TOPIC: Topic thật của Camera trong dự án này
        self.subscription = self.create_subscription(
            Image,
            '/smb_arl/sensors/camera/front_camera/image_raw',
            self.image_callback,
            10
        )
        self.frame_count = 0
        self.get_logger().info("VLM Node đã khởi động thành công! Đang chờ ảnh từ Camera...")

    def image_callback(self, msg):
        self.frame_count += 1
        # Gửi ảnh sau mỗi 100 khung hình (~5 giây)
        if self.frame_count % 100 != 0:
            return

        self.get_logger().info("Đã nhận được ảnh! Đang gửi lên AI để phân tích vật cản...")
        
        img_array = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, -1))
        img_rgb = cv2.cvtColor(img_array, cv2.COLOR_BGR2RGB)
        
        _, buffer = cv2.imencode('.jpg', img_rgb)
        base64_image = base64.b64encode(buffer).decode('utf-8')

        prompt = "Bạn là một AI điều khiển robot. Hãy miêu tả những gì bạn thấy trước mắt. Có vật cản nào không? Hãy trả lời ngắn gọn."

        try:
            if self.hf_token:
                # Gọi HuggingFace (Qwen2-VL-7B)
                response = self.hf_client.chat.completions.create(
                    model="Qwen/Qwen2-VL-7B-Instruct",
                    messages=[{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                        ]
                    }],
                    max_tokens=100
                )
                description = response.choices[0].message.content
                self.get_logger().info(f"HuggingFace VLM Trả lời: {description}")
            else:
                # Gọi OpenAI (GPT-4o-mini)
                headers = {
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {self.openai_key}"
                }
                payload = {
                    "model": "gpt-4o-mini",
                    "messages": [{
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                        ]
                    }],
                    "max_tokens": 100
                }
                res = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
                result = res.json()
                if "choices" in result:
                    description = result["choices"][0]["message"]["content"]
                    self.get_logger().info(f"OpenAI VLM Trả lời: {description}")
                else:
                    self.get_logger().error(f"Lỗi OpenAI: {result}")
        except Exception as e:
            self.get_logger().error(f"Lỗi kết nối API: {e}")

def main(args=None):
    rclpy.init(args=args)
    vlm_node = ROS2VLM()
    rclpy.spin(vlm_node)
    vlm_node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
