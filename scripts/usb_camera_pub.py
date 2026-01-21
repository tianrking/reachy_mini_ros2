#!/usr/bin/env python3
"""Direct USB camera publisher for Reachy Mini.

Bypasses SDK and reads directly from /dev/video device for maximum performance.
"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CompressedImage, CameraInfo
from rclpy.qos import QoSProfile, QoSReliabilityPolicy, QoSDurabilityPolicy
import cv2
import threading
import time


class DirectCameraPublisher(Node):
    """Publish camera frames directly from USB device."""

    def __init__(self, device_index=3, fps=30):
        super().__init__('reachy_mini_usb_camera')

        self.fps = fps
        self.running = False
        self._start_time = None

        # Try to open the camera
        self.cap = cv2.VideoCapture(device_index)
        if not self.cap.isOpened():
            self.get_logger().error(f'Failed to open camera /dev/video{device_index}')
            raise RuntimeError(f'Cannot open camera /dev/video{device_index}')

        # Set camera properties - request MJPEG for better performance
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc('M', 'J', 'P', 'G'))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        self.cap.set(cv2.CAP_PROP_FPS, fps)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce latency

        # Get actual camera properties
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

        self.get_logger().info(f'Opened camera: /dev/video{device_index}')
        self.get_logger().info(f'Resolution: {self.width}x{self.height}')
        self.get_logger().info(f'Target FPS: {fps}')

        # QoS profile - BEST_EFFORT for video streaming
        qos = QoSProfile(
            reliability=QoSReliabilityPolicy.BEST_EFFORT,
            durability=QoSDurabilityPolicy.VOLATILE,
            depth=1
        )

        # Publishers - use namespace for consistency with main bridge
        self.image_pub = self.create_publisher(CompressedImage, '~/camera/image_raw/compressed', 10)
        self.camera_info_pub = self.create_publisher(CameraInfo, '~/camera/camera_info', qos)

        self.get_logger().info('Direct camera publisher ready')

    def publish_camera_info(self, timestamp):
        """Publish camera info."""
        msg = CameraInfo()
        msg.header.stamp = timestamp
        msg.header.frame_id = 'camera_optical_frame'
        msg.width = self.width
        msg.height = self.height
        msg.distortion_model = 'plumb_bob'
        msg.d = [0.0, 0.0, 0.0, 0.0, 0.0]
        msg.k = [
            500.0, 0.0, self.width / 2.0,
            0.0, 500.0, self.height / 2.0,
            0.0, 0.0, 1.0
        ]
        msg.r = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0]
        msg.p = [
            500.0, 0.0, self.width / 2.0, 0.0,
            0.0, 500.0, self.height / 2.0, 0.0,
            0.0, 0.0, 1.0, 0.0
        ]

        self.camera_info_pub.publish(msg)

    def publish_frame(self, frame, timestamp):
        """Publish a single frame."""
        # Compressed image (JPEG) - much faster!
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 80]
        success, compressed_data = cv2.imencode('.jpg', frame, encode_param)

        if success:
            msg = CompressedImage()
            msg.header.stamp = timestamp
            msg.header.frame_id = 'camera_optical_frame'
            msg.format = 'jpeg'
            msg.data = compressed_data.tobytes()
            self.image_pub.publish(msg)

    def start(self):
        """Start publishing camera frames."""
        if self.running:
            return

        self.running = True
        self.thread = threading.Thread(target=self._capture_loop, daemon=True)
        self.thread.start()
        self.get_logger().info(f'Started camera capture at {self.fps} FPS')

    def stop(self):
        """Stop publishing."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2.0)
        self.cap.release()

    def _capture_loop(self):
        """Capture loop (runs in separate thread)."""
        frame_time = 1.0 / self.fps
        frame_count = 0
        last_info_time = time.time()
        self._start_time = time.time()

        while self.running:
            start_time = time.time()

            ret, frame = self.cap.read()
            if not ret:
                self.get_logger().warning('Failed to read frame')
                time.sleep(0.1)
                continue

            timestamp = self.get_clock().now().to_msg()
            self.publish_frame(frame, timestamp)

            # Publish camera info every 1 second
            if time.time() - last_info_time > 1.0:
                self.publish_camera_info(timestamp)
                last_info_time = time.time()

            frame_count += 1
            if frame_count >= 30:
                elapsed = time.time() - self._start_time
                actual_fps = frame_count / elapsed
                self.get_logger().info(f'Actual FPS: {actual_fps:.1f}')
                frame_count = 0
                self._start_time = time.time()

            # Maintain frame rate
            elapsed = time.time() - start_time
            sleep_time = max(0, frame_time - elapsed)
            if sleep_time > 0:
                time.sleep(sleep_time)


def find_reachy_mini_camera():
    """Find the Reachy Mini camera device.

    Reachy Mini camera is typically at /dev/video3 with USB ID.
    We check by trying to read a frame from each device.
    """
    print("Searching for Reachy Mini camera...")

    # Try common indices first (video3 is usually Reachy Mini)
    for i in [3, 1, 2, 4, 0]:
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            # Try to read a frame to verify it works
            ret, frame = cap.read()
            cap.release()

            if ret and frame is not None:
                h, w = frame.shape[:2]
                print(f"Found working camera: /dev/video{i} ({w}x{h})")
                # Prefer video3 (Reachy Mini's typical location)
                if i == 3:
                    print("Using /dev/video3 (Reachy Mini Camera)")
                return i

    print("No working camera found!")
    return None


def main(args=None):
    """Main entry point."""
    rclpy.init(args=args)

    # Find Reachy Mini camera
    device_index = find_reachy_mini_camera()

    if device_index is None:
        print("ERROR: No camera found. Exiting.")
        return 1

    # Create publisher
    try:
        pub = DirectCameraPublisher(device_index=device_index, fps=30)

        pub.start()
        rclpy.spin(pub)
    except KeyboardInterrupt:
        print("\nShutting down...")
    except RuntimeError as e:
        print(f"ERROR: {e}")
        return 1
    finally:
        if 'pub' in locals():
            pub.stop()
            pub.destroy_node()
        rclpy.shutdown()

    return 0


if __name__ == '__main__':
    main()
