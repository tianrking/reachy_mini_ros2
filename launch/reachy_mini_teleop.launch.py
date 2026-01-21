"""Launch file for Reachy Mini with teleoperation."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    """Generate launch description with bridge and teleop nodes."""

    # Include the main bridge launch file
    bridge_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('reachy_mini_ros2'),
                'launch',
                'reachy_mini.launch.py'
            ])
        ])
    )

    # Teleop node
    teleop_node = Node(
        package='reachy_mini_ros2',
        executable='reachy_mini_teleop.py',
        name='reachy_mini_teleop',
        output='screen',
    )

    return LaunchDescription([
        bridge_launch,
        teleop_node,
    ])
