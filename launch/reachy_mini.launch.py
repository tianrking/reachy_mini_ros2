"""Launch file for Reachy Mini ROS2 bridge."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import UnlessCondition
import os


def generate_launch_description():
    """Generate launch description for Reachy Mini bridge."""

    # Declare launch arguments
    robot_name_arg = DeclareLaunchArgument(
        'robot_name',
        default_value='reachy_mini',
        description='Name of the robot'
    )

    connection_mode_arg = DeclareLaunchArgument(
        'connection_mode',
        default_value='auto',
        description='Connection mode: auto, localhost_only, or network'
    )

    spawn_daemon_arg = DeclareLaunchArgument(
        'spawn_daemon',
        default_value='false',
        description='Whether to spawn daemon'
    )

    use_sim_arg = DeclareLaunchArgument(
        'use_sim',
        default_value='false',
        description='Whether to use simulation'
    )

    timeout_arg = DeclareLaunchArgument(
        'timeout',
        default_value='5.0',
        description='Connection timeout in seconds'
    )

    automatic_body_yaw_arg = DeclareLaunchArgument(
        'automatic_body_yaw',
        default_value='true',
        description='Enable automatic body yaw'
    )

    log_level_arg = DeclareLaunchArgument(
        'log_level',
        default_value='INFO',
        description='Logging level (DEBUG, INFO, WARNING, ERROR)'
    )

    media_backend_arg = DeclareLaunchArgument(
        'media_backend',
        default_value='default',
        description='Media backend to use (no_media, default, gstreamer, webrtc)'
    )

    publish_rate_arg = DeclareLaunchArgument(
        'publish_rate',
        default_value='50.0',
        description='Publishing rate in Hz'
    )

    enable_camera_arg = DeclareLaunchArgument(
        'enable_camera',
        default_value='true',  # Enabled by default (uses direct USB access)
        description='Enable camera streaming (direct USB for best performance)'
    )

    enable_audio_arg = DeclareLaunchArgument(
        'enable_audio',
        default_value='false',
        description='Enable audio streaming'
)

    # USB camera publisher (direct from /dev/video, bypasses SDK for better performance)
    # Only use when SDK camera is disabled
    usb_camera_node = Node(
        package='reachy_mini_ros2',
        executable='usb_camera_pub.py',
        name='reachy_mini_usb_camera',
        output='screen',
        condition=UnlessCondition(LaunchConfiguration('enable_camera'))
    )

    # TF broadcaster for rviz2 compatibility (static transform)
    tf_broadcaster = Node(
        package='reachy_mini_ros2',
        executable='reachy_mini_tf.py',
        name='reachy_mini_tf_broadcaster',
        output='screen',
    )

    # Create the node
    reachy_mini_node = Node(
        package='reachy_mini_ros2',
        executable='reachy_mini_node.py',
        name='reachy_mini_bridge',
        output='screen',
        parameters=[{
            'robot_name': LaunchConfiguration('robot_name'),
            'connection_mode': LaunchConfiguration('connection_mode'),
            'spawn_daemon': LaunchConfiguration('spawn_daemon'),
            'use_sim': LaunchConfiguration('use_sim'),
            'timeout': LaunchConfiguration('timeout'),
            'automatic_body_yaw': LaunchConfiguration('automatic_body_yaw'),
            'log_level': LaunchConfiguration('log_level'),
            'media_backend': LaunchConfiguration('media_backend'),
            'publish_rate': LaunchConfiguration('publish_rate'),
            'enable_camera': LaunchConfiguration('enable_camera'),
            'enable_audio': LaunchConfiguration('enable_audio'),
        }]
    )

    return LaunchDescription([
        robot_name_arg,
        connection_mode_arg,
        spawn_daemon_arg,
        use_sim_arg,
        timeout_arg,
        automatic_body_yaw_arg,
        log_level_arg,
        media_backend_arg,
        publish_rate_arg,
        enable_camera_arg,
        enable_audio_arg,
        usb_camera_node,
        tf_broadcaster,
        reachy_mini_node,
    ])
