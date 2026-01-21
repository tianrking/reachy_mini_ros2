#!/usr/bin/env python3
"""Static TF broadcaster for Reachy Mini camera frame.

This node publishes static transforms for the camera frame so rviz2 can display images.
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import TransformStamped
from tf2_ros import StaticTransformBroadcaster
import math


class ReachyMiniTFBroadcaster(Node):
    """Static TF broadcaster for Reachy Mini."""

    def __init__(self):
        super().__init__('reachy_mini_tf_broadcaster')

        self.broadcaster = StaticTransformBroadcaster(self)

        # Publish static transforms
        self.publish_static_transforms()

        self.get_logger().info('Reachy Mini TF Broadcaster started')

    def publish_static_transforms(self):
        """Publish static transforms for the robot."""

        # Base link to camera link
        t = TransformStamped()
        t.header.stamp = self.get_clock().now().to_msg()
        t.header.frame_id = 'base_link'
        t.child_frame_id = 'camera_link'

        t.transform.translation.x = 0.0
        t.transform.translation.y = 0.0
        t.transform.translation.z = 0.05  # 5cm above base

        t.transform.rotation.x = 0.0
        t.transform.rotation.y = 0.0
        t.transform.rotation.z = 0.0
        t.transform.rotation.w = 1.0

        self.broadcaster.sendTransform(t)

        # Camera link to camera optical frame
        t2 = TransformStamped()
        t2.header.stamp = self.get_clock().now().to_msg()
        t2.header.frame_id = 'camera_link'
        t2.child_frame_id = 'camera_optical_frame'

        t2.transform.translation.x = 0.0
        t2.transform.translation.y = 0.0
        t2.transform.translation.z = 0.0

        # Optical frame rotation: -90deg around X, -90deg around Z
        # Quaternion for rotation: roll=-pi/2, pitch=0, yaw=-pi/2
        # Using Euler to quaternion conversion manually
        cy = math.cos(-math.pi / 4)  # cos(yaw/2) = cos(-pi/4)
        sy = math.sin(-math.pi / 4)  # sin(yaw/2) = sin(-pi/4)
        cp = math.cos(0.0)           # cos(pitch/2) = cos(0)
        sp = math.sin(0.0)           # sin(pitch/2) = sin(0)
        cr = math.cos(-math.pi / 4)  # cos(roll/2) = cos(-pi/4)
        sr = math.sin(-math.pi / 4)  # sin(roll/2) = sin(-pi/4)

        # Quaternion multiplication result for Rz(-pi/2) * Rx(-pi/2)
        # Simplified: the optical frame rotation is commonly (0.5, -0.5, 0.5, -0.5)
        t2.transform.rotation.w = 0.5
        t2.transform.rotation.x = -0.5
        t2.transform.rotation.y = 0.5
        t2.transform.rotation.z = -0.5

        self.broadcaster.sendTransform(t2)

        self.get_logger().info('Published static transforms:')
        self.get_logger().info('  base_link -> camera_link')
        self.get_logger().info('  camera_link -> camera_optical_frame')


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    node = ReachyMiniTFBroadcaster()

    try:
        # Keep alive to maintain static transforms
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
