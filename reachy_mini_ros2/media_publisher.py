"""Media streaming bridge for Reachy Mini.

Publishes camera images and audio data to ROS2 topics.
"""

import numpy as np
from typing import Optional
import threading

import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSDurabilityPolicy

from sensor_msgs.msg import Image, CompressedImage, CameraInfo
from std_msgs.msg import Header

# Note: We use manual image conversion to avoid cv_bridge/NumPy compatibility issues
# No cv_bridge dependency needed!


class MediaStreamPublisher:
    """Publishes camera and audio streams to ROS2 topics.

    This class handles the media streaming from Reachy Mini SDK to ROS2,
    publishing camera frames and audio data at appropriate rates.
    """

    def __init__(self, node: Node, media_manager, enable_video: bool = True, enable_audio: bool = False):
        """Initialize media stream publisher.

        Args:
            node: ROS2 node instance
            media_manager: Reachy Mini MediaManager instance
            enable_video: Whether to publish video streams
            enable_audio: Whether to publish audio streams (kept for future extensibility)

        Note:
            Audio is intentionally kept in SDK layer by default. Use reachy.media.play_sound()
            directly in your code for simpler, event-driven audio playback.
        """
        self.node = node
        self.media = media_manager
        self.enable_video = enable_video
        self.enable_audio = enable_audio  # Reserved for future use
        self.running = False

        # CV Bridge (optional - using manual conversion as fallback)
        self.use_cv_bridge = False  # Disabled to avoid NumPy compatibility issues

        # QoS profiles - Use sensor_data profile for compatibility with rviz2
        sensor_qos = QoSProfile(
            reliability=QoSReliabilityPolicy.RELIABLE,
            durability=QoSDurabilityPolicy.VOLATILE,
            depth=5  # Keep a few frames for reliability
        )

        reliable_qos = QoSProfile(
            reliability=QoSReliabilityPolicy.RELIABLE,
            durability=QoSDurabilityPolicy.VOLATILE,
            depth=10
        )

        # Video publishers
        if enable_video and self.media.camera is not None:
            self.node.get_logger().info('Setting up video publishers...')

            # Raw image publisher
            self.image_pub = node.create_publisher(
                Image, '~/camera/image_raw', sensor_qos
            )

            # Compressed image publisher (more efficient for network transmission)
            self.compressed_image_pub = node.create_publisher(
                CompressedImage, '~/camera/image_raw/compressed', sensor_qos
            )

            # Camera info publisher
            self.camera_info_pub = node.create_publisher(
                CameraInfo, '~/camera/camera_info', reliable_qos
            )

            # Video thread
            self.video_thread = None

        else:
            self.node.get_logger().info('Video streaming disabled or camera not available')
            self.image_pub = None
            self.compressed_image_pub = None
            self.camera_info_pub = None

        # Audio note
        if self.media.audio is not None:
            self.node.get_logger().info(
                '🔊 Audio available via SDK: Use reachy.media.play_sound() in your code'
            )

    def start(self):
        """Start publishing media streams."""
        if self.running:
            self.node.get_logger().warning('Media streaming already running')
            return

        self.running = True

        # Start video streaming thread
        if self.enable_video and self.image_pub is not None:
            self.video_thread = threading.Thread(target=self._video_loop, daemon=True)
            self.video_thread.start()
            self.node.get_logger().info('Video streaming started')

    def stop(self):
        """Stop publishing media streams."""
        self.running = False

        if self.video_thread is not None:
            self.video_thread.join(timeout=2.0)
            self.node.get_logger().info('Video streaming stopped')

    def _video_loop(self):
        """Video streaming loop (runs in separate thread)."""
        import cv2

        rate_limit = 1.0 / 30.0  # 30 FPS max

        while self.running:
            try:
                # Get frame from camera
                frame = self.media.camera.read()

                if frame is None:
                    continue

                timestamp = self.node.get_clock().now().to_msg()

                # Only publish compressed image by default (much faster!)
                # Raw RGB image takes too much bandwidth and CPU
                compressed_msg = self._create_compressed_image_message(frame, timestamp)
                if compressed_msg is not None:
                    self.compressed_image_pub.publish(compressed_msg)

                # Rate limiting
                import time
                time.sleep(rate_limit)

            except Exception as e:
                self.node.get_logger().error(f'Error in video loop: {e}')
                import time
                time.sleep(0.1)

    def _create_image_message(self, frame: np.ndarray, timestamp) -> Optional[Image]:
        """Convert OpenCV frame to ROS Image message (manual conversion to avoid cv_bridge/NumPy issues)."""
        try:
            import cv2

            # Convert BGR to RGB (ROS standard)
            if len(frame.shape) == 3 and frame.shape[2] == 3:
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            else:
                frame_rgb = frame

            # Create Image message manually (no cv_bridge dependency)
            image_msg = Image()
            image_msg.header.stamp = timestamp
            image_msg.header.frame_id = 'camera_optical_frame'

            # Set image dimensions
            if len(frame_rgb.shape) == 2:
                height, width = frame_rgb.shape
                channels = 1
                encoding = 'mono8'
            else:
                height, width, channels = frame_rgb.shape
                encoding = 'rgb8' if channels == 3 else 'bgr8'

            image_msg.height = height
            image_msg.width = width
            image_msg.encoding = encoding
            image_msg.is_bigendian = 0
            image_msg.step = width * channels

            # Convert frame to bytes
            if frame_rgb.dtype != np.uint8:
                frame_rgb = frame_rgb.astype(np.uint8)

            image_msg.data = frame_rgb.tobytes()

            return image_msg
        except Exception as e:
            self.node.get_logger().error(f'Error converting image: {e}')
            return None

    def _create_compressed_image_message(self, frame: np.ndarray, timestamp) -> Optional[CompressedImage]:
        """Convert OpenCV frame to ROS CompressedImage message."""
        import cv2

        try:
            # Compress image as JPEG (lower quality for higher FPS)
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]  # Reduced from 80 to 60
            _, compressed_data = cv2.imencode('.jpg', frame, encode_param)

            compressed_msg = CompressedImage()
            compressed_msg.header.stamp = timestamp
            compressed_msg.header.frame_id = 'camera_optical_frame'
            compressed_msg.format = 'jpeg'
            compressed_msg.data = compressed_data.tobytes()

            return compressed_msg
        except Exception as e:
            self.node.get_logger().error(f'Error compressing image: {e}')
            return None

    def _create_camera_info_message(self, timestamp) -> Optional[CameraInfo]:
        """Create CameraInfo message with calibration data."""
        if self.media.camera is None or self.media.camera.camera_specs is None:
            return None

        try:
            camera_info = CameraInfo()
            camera_info.header.stamp = timestamp
            camera_info.header.frame_id = 'camera_optical_frame'

            # Image dimensions
            width, height = self.media.camera.resolution
            camera_info.width = width
            camera_info.height = height

            # Distortion model
            camera_info.distortion_model = 'plumb_bob'

            # Get calibration parameters from camera specs
            if hasattr(self.media.camera, 'D') and self.media.camera.D is not None:
                camera_info.d = self.media.camera.D.flatten().tolist()
            else:
                camera_info.d = [0.0, 0.0, 0.0, 0.0, 0.0]

            # Camera matrix K
            if hasattr(self.media.camera, 'K') and self.media.camera.K is not None:
                K = self.media.camera.K
                camera_info.k = K.flatten().tolist()
            else:
                # Default camera matrix
                camera_info.k = [
                    width, 0.0, width/2.0,
                    0.0, height, height/2.0,
                    0.0, 0.0, 1.0
                ]

            # Rectification matrix (identity for monocular camera)
            camera_info.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]

            # Projection matrix
            if hasattr(self.media.camera, 'K') and self.media.camera.K is not None:
                K = self.media.camera.K
                camera_info.p = [
                    K[0, 0], 0.0, K[0, 2], 0.0,
                    0.0, K[1, 1], K[1, 2], 0.0,
                    0.0, 0.0, 1.0, 0.0
                ]
            else:
                camera_info.p = [
                    width, 0.0, width/2.0, 0.0,
                    0.0, height, height/2.0, 0.0,
                    0.0, 0.0, 1.0, 0.0
                ]

            return camera_info
        except Exception as e:
            self.node.get_logger().error(f'Error creating camera info: {e}')
            return None
