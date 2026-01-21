#!/usr/bin/env python3
"""Camera viewer node - displays camera stream from Reachy Mini.

This is a simple utility to view the camera stream published by the bridge.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
import cv2
import numpy as np

try:
    from cv_bridge import CvBridge
except ImportError:
    print("Error: cv_bridge not found. Install with: sudo apt install ros-${ROS_DISTRO}-cv-bridge")
    exit(1)


class CameraViewer(Node):
    """Simple camera viewer node."""

    def __init__(self):
        super().__init__('camera_viewer')

        self.bridge = CvBridge()

        # Subscribe to camera
        self.image_sub = self.create_subscription(
            Image,
            '/reachy_mini_bridge/camera/image_raw',
            self.image_callback,
            10
        )

        self.get_logger().info('Camera Viewer started. Press ESC to quit.')

        # Create window
        cv2.namedWindow('Reachy Mini Camera', cv2.WINDOW_NORMAL)

    def image_callback(self, msg):
        """Handle incoming image messages."""
        try:
            # Convert ROS Image to OpenCV
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

            # Display
            cv2.imshow('Reachy Mini Camera', cv_image)

            # Check for ESC key
            key = cv2.waitKey(1)
            if key == 27:  # ESC
                self.get_logger().info('ESC pressed, shutting down...')
                rclpy.shutdown()

        except Exception as e:
            self.get_logger().error(f'Error displaying image: {e}')


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    try:
        viewer = CameraViewer()
        rclpy.spin(viewer)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
