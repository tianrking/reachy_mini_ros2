#!/usr/bin/env python3
"""Simple teleoperation node for Reachy Mini via ROS2 topics.

This node provides keyboard teleoperation for testing the ROS2 bridge.
"""

import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from geometry_msgs.msg import PoseStamped
from std_srvs.srv import Trigger, SetBool
import sys
import termios
import tty
import select
import numpy as np
from scipy.spatial.transform import Rotation as R


class ReachyMiniTeleop(Node):
    """Teleoperation node for Reachy Mini."""

    def __init__(self):
        super().__init__('reachy_mini_teleop')

        # Publishers
        self.head_pose_pub = self.create_publisher(
            PoseStamped, '/reachy_mini_bridge/cmd_head_pose', 10
        )
        self.antennas_pub = self.create_publisher(
            Float64MultiArray, '/reachy_mini_bridge/cmd_antennas', 10
        )
        self.body_yaw_pub = self.create_publisher(
            Float64MultiArray, '/reachy_mini_bridge/cmd_body_yaw', 10
        )

        # Service clients
        self.wake_up_client = self.create_client(Trigger, '/reachy_mini_bridge/wake_up')
        self.goto_sleep_client = self.create_client(Trigger, '/reachy_mini_bridge/goto_sleep')
        self.enable_motors_client = self.create_client(SetBool, '/reachy_mini_bridge/enable_motors')

        # Current state
        self.current_pitch = 0.0
        self.current_yaw = 0.0
        self.current_roll = 0.0
        self.current_antennas = [0.0, 0.0]
        self.current_body_yaw = 0.0

        self.step_size = 0.1  # radians
        self.antenna_step = 0.2  # radians

        self.get_logger().info('Reachy Mini Teleop Node Started')
        self.print_instructions()

    def print_instructions(self):
        """Print teleoperation instructions."""
        print("\n" + "="*60)
        print("Reachy Mini Teleoperation Controls")
        print("="*60)
        print("\nHead Control:")
        print("  w/s : Pitch up/down")
        print("  a/d : Yaw left/right")
        print("  q/e : Roll left/right")
        print("\nAntennas Control:")
        print("  r/f : Both antennas up/down")
        print("  t/g : Right antenna up/down")
        print("  y/h : Left antenna up/down")
        print("\nBody Control:")
        print("  z/c : Body yaw left/right")
        print("\nBehaviors:")
        print("  1 : Wake up")
        print("  2 : Go to sleep")
        print("  3 : Enable motors")
        print("  4 : Disable motors")
        print("  0 : Reset to neutral pose")
        print("\nOther:")
        print("  ESC/Ctrl+C : Quit")
        print("="*60 + "\n")

    def get_key(self, timeout=0.1):
        """Get keyboard input with timeout."""
        settings = termios.tcgetattr(sys.stdin)
        try:
            tty.setraw(sys.stdin.fileno())
            rlist, _, _ = select.select([sys.stdin], [], [], timeout)
            if rlist:
                key = sys.stdin.read(1)
                if key == '\x1b':  # ESC
                    return 'esc'
                return key
            return None
        finally:
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, settings)

    def matrix_to_pose_stamped(self, matrix: np.ndarray) -> PoseStamped:
        """Convert 4x4 matrix to PoseStamped."""
        pose = PoseStamped()
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.header.frame_id = 'base_link'

        pose.pose.position.x = matrix[0, 3]
        pose.pose.position.y = matrix[1, 3]
        pose.pose.position.z = matrix[2, 3]

        rotation = R.from_matrix(matrix[:3, :3])
        quat = rotation.as_quat()

        pose.pose.orientation.x = quat[0]
        pose.pose.orientation.y = quat[1]
        pose.pose.orientation.z = quat[2]
        pose.pose.orientation.w = quat[3]

        return pose

    def create_head_pose_matrix(self, roll, pitch, yaw):
        """Create 4x4 transformation matrix from RPY angles."""
        matrix = np.eye(4)
        rotation = R.from_euler('xyz', [roll, pitch, yaw])
        matrix[:3, :3] = rotation.as_matrix()
        return matrix

    def send_head_pose(self):
        """Send current head pose."""
        matrix = self.create_head_pose_matrix(
            self.current_roll, self.current_pitch, self.current_yaw
        )
        pose_msg = self.matrix_to_pose_stamped(matrix)
        self.head_pose_pub.publish(pose_msg)
        self.get_logger().info(
            f'Head: roll={np.rad2deg(self.current_roll):.1f}° '
            f'pitch={np.rad2deg(self.current_pitch):.1f}° '
            f'yaw={np.rad2deg(self.current_yaw):.1f}°'
        )

    def send_antennas(self):
        """Send current antenna positions."""
        msg = Float64MultiArray()
        msg.data = self.current_antennas
        self.antennas_pub.publish(msg)
        self.get_logger().info(
            f'Antennas: right={np.rad2deg(self.current_antennas[0]):.1f}° '
            f'left={np.rad2deg(self.current_antennas[1]):.1f}°'
        )

    def send_body_yaw(self):
        """Send current body yaw."""
        msg = Float64MultiArray()
        msg.data = [self.current_body_yaw]
        self.body_yaw_pub.publish(msg)
        self.get_logger().info(f'Body yaw: {np.rad2deg(self.current_body_yaw):.1f}°')

    def reset_pose(self):
        """Reset to neutral pose."""
        self.current_pitch = 0.0
        self.current_yaw = 0.0
        self.current_roll = 0.0
        self.current_antennas = [0.0, 0.0]
        self.current_body_yaw = 0.0

        self.send_head_pose()
        self.send_antennas()
        self.send_body_yaw()
        self.get_logger().info('Reset to neutral pose')

    def call_service(self, client, request):
        """Call a service and wait for response."""
        if not client.wait_for_service(timeout_sec=1.0):
            self.get_logger().error(f'Service {client.srv_name} not available')
            return None

        future = client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=10.0)

        if future.result() is not None:
            return future.result()
        else:
            self.get_logger().error(f'Service call failed: {client.srv_name}')
            return None

    def run(self):
        """Main teleoperation loop."""
        self.get_logger().info('Teleop ready. Use keyboard to control the robot.')

        try:
            while rclpy.ok():
                key = self.get_key(timeout=0.05)

                if key is None:
                    rclpy.spin_once(self, timeout_sec=0.01)
                    continue

                if key == 'esc' or key == '\x03':  # ESC or Ctrl+C
                    break

                # Head pitch
                elif key == 'w':
                    self.current_pitch += self.step_size
                    self.send_head_pose()
                elif key == 's':
                    self.current_pitch -= self.step_size
                    self.send_head_pose()

                # Head yaw
                elif key == 'a':
                    self.current_yaw += self.step_size
                    self.send_head_pose()
                elif key == 'd':
                    self.current_yaw -= self.step_size
                    self.send_head_pose()

                # Head roll
                elif key == 'q':
                    self.current_roll += self.step_size
                    self.send_head_pose()
                elif key == 'e':
                    self.current_roll -= self.step_size
                    self.send_head_pose()

                # Antennas both
                elif key == 'r':
                    self.current_antennas[0] += self.antenna_step
                    self.current_antennas[1] += self.antenna_step
                    self.send_antennas()
                elif key == 'f':
                    self.current_antennas[0] -= self.antenna_step
                    self.current_antennas[1] -= self.antenna_step
                    self.send_antennas()

                # Right antenna
                elif key == 't':
                    self.current_antennas[0] += self.antenna_step
                    self.send_antennas()
                elif key == 'g':
                    self.current_antennas[0] -= self.antenna_step
                    self.send_antennas()

                # Left antenna
                elif key == 'y':
                    self.current_antennas[1] += self.antenna_step
                    self.send_antennas()
                elif key == 'h':
                    self.current_antennas[1] -= self.antenna_step
                    self.send_antennas()

                # Body yaw
                elif key == 'z':
                    self.current_body_yaw += self.step_size
                    self.send_body_yaw()
                elif key == 'c':
                    self.current_body_yaw -= self.step_size
                    self.send_body_yaw()

                # Behaviors
                elif key == '1':
                    self.get_logger().info('Calling wake_up service...')
                    result = self.call_service(self.wake_up_client, Trigger.Request())
                    if result:
                        self.get_logger().info(f'Wake up: {result.message}')

                elif key == '2':
                    self.get_logger().info('Calling goto_sleep service...')
                    result = self.call_service(self.goto_sleep_client, Trigger.Request())
                    if result:
                        self.get_logger().info(f'Goto sleep: {result.message}')

                elif key == '3':
                    self.get_logger().info('Enabling motors...')
                    req = SetBool.Request()
                    req.data = True
                    result = self.call_service(self.enable_motors_client, req)
                    if result:
                        self.get_logger().info(f'Enable motors: {result.message}')

                elif key == '4':
                    self.get_logger().info('Disabling motors...')
                    req = SetBool.Request()
                    req.data = False
                    result = self.call_service(self.enable_motors_client, req)
                    if result:
                        self.get_logger().info(f'Disable motors: {result.message}')

                elif key == '0':
                    self.reset_pose()

        except KeyboardInterrupt:
            pass
        finally:
            self.get_logger().info('Teleop shutting down...')


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    try:
        node = ReachyMiniTeleop()
        node.run()
    except Exception as e:
        print(f'Error: {e}')
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
