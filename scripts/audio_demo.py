#!/usr/bin/env python3
"""Example: Using audio in a ROS2 node.

This demonstrates how to use Reachy Mini's audio features
alongside ROS2 control.
"""

import rclpy
from rclpy.node import Node
from std_srvs.srv import Trigger
from reachy_mini import ReachyMini


class AudioDemoNode(Node):
    """Demo node showing audio integration with ROS2."""

    def __init__(self):
        super().__init__('audio_demo_node')

        # Create Reachy instance with media backend
        self.reachy = ReachyMini(media_backend='default')

        # Create a service that plays a sound
        self.play_sound_srv = self.create_service(
            Trigger,
            '~/play_demo_sound',
            self.play_demo_sound_callback
        )

        self.get_logger().info('Audio Demo Node started')
        self.get_logger().info('Call ~/play_demo_sound to hear a sound')

    def play_demo_sound_callback(self, request, response):
        """Service callback that plays a sound."""
        try:
            # Play sound directly via SDK (not through ROS2 topics)
            self.reachy.media.play_sound('wake_up.wav')

            response.success = True
            response.message = 'Sound played successfully!'
            self.get_logger().info('🔊 Playing wake_up sound')

        except Exception as e:
            response.success = False
            response.message = f'Failed to play sound: {e}'
            self.get_logger().error(f'Audio error: {e}')

        return response

    def on_event(self, event_type: str):
        """Play different sounds for different events."""
        sound_map = {
            'success': 'wake_up.wav',
            'failure': 'go_sleep.wav',
            'warning': 'wake_up.wav',
        }

        sound_file = sound_map.get(event_type)
        if sound_file:
            self.reachy.media.play_sound(sound_file)
            self.get_logger().info(f'🔊 Playing {event_type} sound')


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    try:
        node = AudioDemoNode()

        # Example: trigger sound on startup
        node.on_event('success')

        rclpy.spin(node)

    except KeyboardInterrupt:
        pass
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
