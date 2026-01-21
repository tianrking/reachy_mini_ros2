"""ROS2 Bridge for Reachy Mini SDK.

This module provides a ROS2 node that bridges the Reachy Mini Python SDK
to standard ROS2 topics and services.
"""

import sys
import numpy as np
from typing import Optional, List
import json

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSDurabilityPolicy

from std_msgs.msg import Float64MultiArray, Bool, String
from geometry_msgs.msg import PoseStamped, Twist
from sensor_msgs.msg import JointState, Imu
from std_srvs.srv import Trigger, SetBool

# Import Reachy Mini SDK
try:
    from reachy_mini import ReachyMini
    from reachy_mini.utils.interpolation import InterpolationTechnique
except ImportError as e:
    print(f"Error importing Reachy Mini SDK: {e}")
    print("Please install reachy_mini package first.")
    sys.exit(1)


class ReachyMiniROS2Bridge(Node):
    """ROS2 Bridge Node for Reachy Mini Robot.

    This node wraps the Reachy Mini SDK and exposes all functionality
    through standard ROS2 topics and services.

    Published Topics:
        ~/joint_states (sensor_msgs/JointState): Current joint positions
        ~/head_pose (geometry_msgs/PoseStamped): Current head pose
        ~/imu (sensor_msgs/Imu): IMU data (if available)
        ~/status (std_msgs/String): Robot status information
        ~/camera/image_raw (sensor_msgs/Image): Raw camera image (if enabled)
        ~/camera/image_raw/compressed (sensor_msgs/CompressedImage): Compressed image (if enabled)
        ~/camera/camera_info (sensor_msgs/CameraInfo): Camera calibration (if enabled)

    Note:
        Audio (play_sound, recording) remains in SDK layer - use reachy.media directly

    Subscribed Topics:
        ~/cmd_head_pose (geometry_msgs/PoseStamped): Command head pose
        ~/cmd_antennas (std_msgs/Float64MultiArray): Command antenna positions [right, left]
        ~/cmd_body_yaw (std_msgs/Float64MultiArray): Command body yaw angle
        ~/cmd_goto (std_msgs/Float64MultiArray): Goto command [duration, method_id, ...]
        ~/cmd_look_at_world (geometry_msgs/PoseStamped): Look at world coordinates

    Services:
        ~/wake_up (std_srvs/Trigger): Wake up the robot
        ~/goto_sleep (std_srvs/Trigger): Put robot to sleep
        ~/enable_motors (std_srvs/SetBool): Enable/disable motors
        ~/enable_gravity_compensation (std_srvs/SetBool): Enable/disable gravity compensation
        ~/start_recording (std_srvs/Trigger): Start recording movements
        ~/stop_recording (std_srvs/Trigger): Stop recording and get data
    """

    def __init__(self):
        """Initialize the ROS2 bridge node."""
        super().__init__('reachy_mini_bridge')

        # Declare parameters
        self.declare_parameter('robot_name', 'reachy_mini')
        self.declare_parameter('connection_mode', 'auto')
        self.declare_parameter('spawn_daemon', False)
        self.declare_parameter('use_sim', False)
        self.declare_parameter('timeout', 5.0)
        self.declare_parameter('automatic_body_yaw', True)
        self.declare_parameter('log_level', 'INFO')
        self.declare_parameter('media_backend', 'default')
        self.declare_parameter('publish_rate', 50.0)  # Hz
        self.declare_parameter('enable_camera', True)

        # Get parameters
        robot_name = self.get_parameter('robot_name').value
        connection_mode = self.get_parameter('connection_mode').value
        spawn_daemon = self.get_parameter('spawn_daemon').value
        use_sim = self.get_parameter('use_sim').value
        timeout = self.get_parameter('timeout').value
        automatic_body_yaw = self.get_parameter('automatic_body_yaw').value
        log_level = self.get_parameter('log_level').value
        media_backend = self.get_parameter('media_backend').value
        publish_rate = self.get_parameter('publish_rate').value
        enable_camera = self.get_parameter('enable_camera').value

        self.get_logger().info('Initializing Reachy Mini ROS2 Bridge...')

        # Initialize Reachy Mini SDK
        try:
            self.reachy = ReachyMini(
                robot_name=robot_name,
                connection_mode=connection_mode,
                spawn_daemon=spawn_daemon,
                use_sim=use_sim,
                timeout=timeout,
                automatic_body_yaw=automatic_body_yaw,
                log_level=log_level,
                media_backend=media_backend
            )
            self.get_logger().info('Successfully connected to Reachy Mini!')
        except Exception as e:
            self.get_logger().error(f'Failed to connect to Reachy Mini: {e}')
            raise

        # QoS profiles
        sensor_qos = QoSProfile(
            reliability=QoSReliabilityPolicy.RELIABLE,
            durability=QoSDurabilityPolicy.VOLATILE,
            depth=10
        )

        # Publishers
        self.joint_state_pub = self.create_publisher(
            JointState, '~/joint_states', sensor_qos
        )
        self.head_pose_pub = self.create_publisher(
            PoseStamped, '~/head_pose', sensor_qos
        )
        self.imu_pub = self.create_publisher(
            Imu, '~/imu', sensor_qos
        )
        self.status_pub = self.create_publisher(
            String, '~/status', QoSProfile(depth=10)
        )

        # Subscribers
        self.cmd_head_pose_sub = self.create_subscription(
            PoseStamped, '~/cmd_head_pose', self.cmd_head_pose_callback, 10
        )
        self.cmd_antennas_sub = self.create_subscription(
            Float64MultiArray, '~/cmd_antennas', self.cmd_antennas_callback, 10
        )
        self.cmd_body_yaw_sub = self.create_subscription(
            Float64MultiArray, '~/cmd_body_yaw', self.cmd_body_yaw_callback, 10
        )
        self.cmd_goto_sub = self.create_subscription(
            Float64MultiArray, '~/cmd_goto', self.cmd_goto_callback, 10
        )
        self.cmd_look_at_world_sub = self.create_subscription(
            PoseStamped, '~/cmd_look_at_world', self.cmd_look_at_world_callback, 10
        )

        # Services
        self.wake_up_srv = self.create_service(
            Trigger, '~/wake_up', self.wake_up_callback
        )
        self.goto_sleep_srv = self.create_service(
            Trigger, '~/goto_sleep', self.goto_sleep_callback
        )
        self.enable_motors_srv = self.create_service(
            SetBool, '~/enable_motors', self.enable_motors_callback
        )
        self.enable_gravity_comp_srv = self.create_service(
            SetBool, '~/enable_gravity_compensation', self.enable_gravity_compensation_callback
        )
        self.start_recording_srv = self.create_service(
            Trigger, '~/start_recording', self.start_recording_callback
        )
        self.stop_recording_srv = self.create_service(
            Trigger, '~/stop_recording', self.stop_recording_callback
        )

        # Publisher timer
        self.timer = self.create_timer(
            1.0 / publish_rate, self.publish_state_callback
        )

        # Media stream publisher (camera only)
        self.media_publisher = None
        if enable_camera and media_backend != 'no_media':
            try:
                from reachy_mini_ros2.media_publisher import MediaStreamPublisher
                self.media_publisher = MediaStreamPublisher(
                    self,
                    self.reachy.media,
                    enable_video=True,
                    enable_audio=False  # Audio stays in SDK layer
                )
                self.media_publisher.start()
                self.get_logger().info('Camera streaming enabled')
            except Exception as e:
                self.get_logger().warning(f'Failed to initialize camera streaming: {e}')
                self.get_logger().info('Continuing without camera (use SDK for audio)')
        else:
            self.get_logger().info('Camera streaming disabled')

        self.get_logger().info('Reachy Mini ROS2 Bridge initialized successfully!')
        self.get_logger().info(f'Publishing state at {publish_rate} Hz')
        self.get_logger().info('💡 Tip: Use reachy.media.play_sound() for audio in your code')

    def publish_state_callback(self):
        """Publish current robot state to ROS2 topics."""
        try:
            # Publish joint states
            head_joints, antenna_joints = self.reachy.get_current_joint_positions()

            joint_state = JointState()
            joint_state.header.stamp = self.get_clock().now().to_msg()
            joint_state.header.frame_id = 'base_link'

            # Joint names matching Reachy Mini configuration
            joint_state.name = [
                'body_rotation',
                'stewart_1', 'stewart_2', 'stewart_3',
                'stewart_4', 'stewart_5', 'stewart_6',
                'right_antenna', 'left_antenna'
            ]
            joint_state.position = head_joints + antenna_joints

            self.joint_state_pub.publish(joint_state)

            # Publish head pose
            head_pose_matrix = self.reachy.get_current_head_pose()
            head_pose_msg = self.matrix_to_pose_stamped(head_pose_matrix)
            self.head_pose_pub.publish(head_pose_msg)

            # Publish IMU data if available
            imu_data = self.reachy.imu
            if imu_data is not None:
                imu_msg = Imu()
                imu_msg.header.stamp = self.get_clock().now().to_msg()
                imu_msg.header.frame_id = 'imu_link'

                # Linear acceleration
                accel = imu_data.get('accelerometer', [0.0, 0.0, 0.0])
                imu_msg.linear_acceleration.x = accel[0]
                imu_msg.linear_acceleration.y = accel[1]
                imu_msg.linear_acceleration.z = accel[2]

                # Angular velocity
                gyro = imu_data.get('gyroscope', [0.0, 0.0, 0.0])
                imu_msg.angular_velocity.x = gyro[0]
                imu_msg.angular_velocity.y = gyro[1]
                imu_msg.angular_velocity.z = gyro[2]

                # Orientation quaternion [w, x, y, z]
                quat = imu_data.get('quaternion', [1.0, 0.0, 0.0, 0.0])
                imu_msg.orientation.w = quat[0]
                imu_msg.orientation.x = quat[1]
                imu_msg.orientation.y = quat[2]
                imu_msg.orientation.z = quat[3]

                self.imu_pub.publish(imu_msg)

        except Exception as e:
            self.get_logger().error(f'Error publishing state: {e}')

    def matrix_to_pose_stamped(self, matrix: np.ndarray) -> PoseStamped:
        """Convert 4x4 transformation matrix to PoseStamped message."""
        from scipy.spatial.transform import Rotation as R

        pose = PoseStamped()
        pose.header.stamp = self.get_clock().now().to_msg()
        pose.header.frame_id = 'base_link'

        # Position
        pose.pose.position.x = matrix[0, 3]
        pose.pose.position.y = matrix[1, 3]
        pose.pose.position.z = matrix[2, 3]

        # Orientation (convert rotation matrix to quaternion)
        rotation = R.from_matrix(matrix[:3, :3])
        quat = rotation.as_quat()  # Returns [x, y, z, w]

        pose.pose.orientation.x = quat[0]
        pose.pose.orientation.y = quat[1]
        pose.pose.orientation.z = quat[2]
        pose.pose.orientation.w = quat[3]

        return pose

    def pose_stamped_to_matrix(self, pose: PoseStamped) -> np.ndarray:
        """Convert PoseStamped message to 4x4 transformation matrix."""
        from scipy.spatial.transform import Rotation as R

        matrix = np.eye(4)

        # Position
        matrix[0, 3] = pose.pose.position.x
        matrix[1, 3] = pose.pose.position.y
        matrix[2, 3] = pose.pose.position.z

        # Orientation
        quat = [
            pose.pose.orientation.x,
            pose.pose.orientation.y,
            pose.pose.orientation.z,
            pose.pose.orientation.w
        ]
        rotation = R.from_quat(quat)
        matrix[:3, :3] = rotation.as_matrix()

        return matrix

    # Command callbacks
    def cmd_head_pose_callback(self, msg: PoseStamped):
        """Handle head pose commands."""
        try:
            head_pose = self.pose_stamped_to_matrix(msg)
            self.reachy.set_target(head=head_pose)
            self.get_logger().debug('Set head pose command')
        except Exception as e:
            self.get_logger().error(f'Error setting head pose: {e}')

    def cmd_antennas_callback(self, msg: Float64MultiArray):
        """Handle antenna position commands."""
        try:
            if len(msg.data) != 2:
                self.get_logger().error('Antenna command must have 2 values [right, left]')
                return
            self.reachy.set_target(antennas=list(msg.data))
            self.get_logger().debug(f'Set antenna positions: {msg.data}')
        except Exception as e:
            self.get_logger().error(f'Error setting antenna positions: {e}')

    def cmd_body_yaw_callback(self, msg: Float64MultiArray):
        """Handle body yaw commands."""
        try:
            if len(msg.data) != 1:
                self.get_logger().error('Body yaw command must have 1 value')
                return
            self.reachy.set_target(body_yaw=float(msg.data[0]))
            self.get_logger().debug(f'Set body yaw: {msg.data[0]}')
        except Exception as e:
            self.get_logger().error(f'Error setting body yaw: {e}')

    def cmd_goto_callback(self, msg: Float64MultiArray):
        """Handle goto commands with duration and interpolation method.

        Expected format: [duration, method_id, head_pose(16), antennas(2), body_yaw(1)]
        - duration: movement duration in seconds
        - method_id: 0=LINEAR, 1=MIN_JERK, 2=EASE, 3=CARTOON
        - head_pose: flattened 4x4 matrix (16 values) or empty
        - antennas: 2 values [right, left] or empty
        - body_yaw: 1 value or empty
        """
        try:
            data = list(msg.data)
            if len(data) < 2:
                self.get_logger().error('Goto command needs at least duration and method_id')
                return

            duration = data[0]
            method_id = int(data[1])

            # Map method ID to InterpolationTechnique
            methods = [
                InterpolationTechnique.LINEAR,
                InterpolationTechnique.MIN_JERK,
                InterpolationTechnique.EASE,
                InterpolationTechnique.CARTOON
            ]
            method = methods[method_id] if 0 <= method_id < len(methods) else InterpolationTechnique.MIN_JERK

            idx = 2
            head_pose = None
            antennas = None
            body_yaw = None

            # Parse head pose (16 values)
            if len(data) >= idx + 16:
                head_pose = np.array(data[idx:idx+16]).reshape(4, 4)
                idx += 16

            # Parse antennas (2 values)
            if len(data) >= idx + 2:
                antennas = data[idx:idx+2]
                idx += 2

            # Parse body yaw (1 value)
            if len(data) >= idx + 1:
                body_yaw = data[idx]

            self.reachy.goto_target(
                head=head_pose,
                antennas=antennas,
                duration=duration,
                method=method,
                body_yaw=body_yaw
            )
            self.get_logger().info(f'Executing goto command: duration={duration}s, method={method}')
        except Exception as e:
            self.get_logger().error(f'Error executing goto command: {e}')

    def cmd_look_at_world_callback(self, msg: PoseStamped):
        """Handle look at world coordinate commands."""
        try:
            x = msg.pose.position.x
            y = msg.pose.position.y
            z = msg.pose.position.z

            self.reachy.look_at_world(x, y, z, duration=1.0, perform_movement=True)
            self.get_logger().info(f'Looking at world position: ({x}, {y}, {z})')
        except Exception as e:
            self.get_logger().error(f'Error executing look_at_world: {e}')

    # Service callbacks
    def wake_up_callback(self, request, response):
        """Handle wake up service request."""
        try:
            self.reachy.wake_up()
            response.success = True
            response.message = 'Robot woke up successfully'
            self.get_logger().info('Robot woke up')
        except Exception as e:
            response.success = False
            response.message = f'Failed to wake up: {e}'
            self.get_logger().error(f'Wake up failed: {e}')
        return response

    def goto_sleep_callback(self, request, response):
        """Handle goto sleep service request."""
        try:
            self.reachy.goto_sleep()
            response.success = True
            response.message = 'Robot went to sleep successfully'
            self.get_logger().info('Robot went to sleep')
        except Exception as e:
            response.success = False
            response.message = f'Failed to go to sleep: {e}'
            self.get_logger().error(f'Goto sleep failed: {e}')
        return response

    def enable_motors_callback(self, request, response):
        """Handle enable/disable motors service request."""
        try:
            if request.data:
                self.reachy.enable_motors()
                response.success = True
                response.message = 'Motors enabled'
                self.get_logger().info('Motors enabled')
            else:
                self.reachy.disable_motors()
                response.success = True
                response.message = 'Motors disabled'
                self.get_logger().info('Motors disabled')
        except Exception as e:
            response.success = False
            response.message = f'Failed to change motor state: {e}'
            self.get_logger().error(f'Motor state change failed: {e}')
        return response

    def enable_gravity_compensation_callback(self, request, response):
        """Handle enable/disable gravity compensation service request."""
        try:
            if request.data:
                self.reachy.enable_gravity_compensation()
                response.success = True
                response.message = 'Gravity compensation enabled'
                self.get_logger().info('Gravity compensation enabled')
            else:
                self.reachy.disable_gravity_compensation()
                response.success = True
                response.message = 'Gravity compensation disabled'
                self.get_logger().info('Gravity compensation disabled')
        except Exception as e:
            response.success = False
            response.message = f'Failed to change gravity compensation state: {e}'
            self.get_logger().error(f'Gravity compensation state change failed: {e}')
        return response

    def start_recording_callback(self, request, response):
        """Handle start recording service request."""
        try:
            self.reachy.start_recording()
            response.success = True
            response.message = 'Recording started'
            self.get_logger().info('Started recording')
        except Exception as e:
            response.success = False
            response.message = f'Failed to start recording: {e}'
            self.get_logger().error(f'Start recording failed: {e}')
        return response

    def stop_recording_callback(self, request, response):
        """Handle stop recording service request."""
        try:
            recorded_data = self.reachy.stop_recording()
            response.success = True
            response.message = f'Recording stopped. Data points: {len(recorded_data) if recorded_data else 0}'
            self.get_logger().info(f'Stopped recording: {len(recorded_data) if recorded_data else 0} data points')

            # Publish recorded data as a String message (JSON format)
            if recorded_data:
                data_str = String()
                data_str.data = json.dumps(recorded_data)
                # You might want to add a separate publisher for this
                self.get_logger().info('Recorded data available (check logs)')
        except Exception as e:
            response.success = False
            response.message = f'Failed to stop recording: {e}'
            self.get_logger().error(f'Stop recording failed: {e}')
        return response

    def destroy_node(self):
        """Clean shutdown of the node."""
        self.get_logger().info('Shutting down Reachy Mini ROS2 Bridge...')
        if hasattr(self, 'reachy'):
            # Cleanup Reachy Mini connection
            del self.reachy
        super().destroy_node()


def main(args=None):
    """Main entry point for the ROS2 bridge node."""
    rclpy.init(args=args)

    try:
        node = ReachyMiniROS2Bridge()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f'Error in main: {e}')
    finally:
        if rclpy.ok():
            node.destroy_node()
            rclpy.shutdown()


if __name__ == '__main__':
    main()
