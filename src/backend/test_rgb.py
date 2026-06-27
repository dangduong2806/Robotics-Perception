import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from rclpy.qos import qos_profile_sensor_data

class MinimalSubscriber(Node):
    def __init__(self):
        super().__init__('rgb_test_subscriber')
        self.subscription = self.create_subscription(
            Image,
            '/smb_arl/cam/rgb',
            self.listener_callback,
            qos_profile_sensor_data)
        self.subscription  # prevent unused variable warning
        self.get_logger().info("Đang chờ nhận ảnh từ /smb_arl/cam/rgb ...")

    def listener_callback(self, msg):
        self.get_logger().info(f"✅ ĐÃ NHẬN ẢNH! Kích thước: {msg.width}x{msg.height}, Encoding: {msg.encoding}")

def main(args=None):
    rclpy.init(args=args)
    minimal_subscriber = MinimalSubscriber()
    try:
        rclpy.spin(minimal_subscriber)
    except KeyboardInterrupt:
        pass
    minimal_subscriber.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
