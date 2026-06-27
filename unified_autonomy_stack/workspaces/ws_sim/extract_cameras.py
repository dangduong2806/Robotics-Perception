#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2

class CameraExtractor(Node):
    def __init__(self):
        super().__init__('camera_extractor')
        self.bridge = CvBridge()
        
        # Subscribe to Robot First-Person Camera
        self.robot_sub = self.create_subscription(
            Image,
            '/smb_arl/cam/rgb',
            self.robot_callback,
            10
        )
        
        # Subscribe to Global Overhead Camera
        self.global_sub = self.create_subscription(
            Image,
            '/global_camera/image',
            self.global_callback,
            10
        )

        self.get_logger().info('Camera Extractor Node Started. Waiting for images...')

    def robot_callback(self, msg):
        try:
            # Convert ROS Image to OpenCV Image
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            
            # Show image on screen
            cv2.imshow("Robot First-Person View (VLM Input)", cv_image)
            cv2.waitKey(1)
            
            # NOTE: For your VLM, you would take `cv_image` here and send it to your model.
        except Exception as e:
            self.get_logger().error(f"Error converting robot image: {e}")

    def global_callback(self, msg):
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, "bgr8")
            
            # Resize global view if it's too large for the screen
            cv_image_resized = cv2.resize(cv_image, (1280, 720))
            
            cv2.imshow("Global Overhead View (Monitor)", cv_image_resized)
            cv2.waitKey(1)
        except Exception as e:
            self.get_logger().error(f"Error converting global image: {e}")

def main(args=None):
    rclpy.init(args=args)
    node = CameraExtractor()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
