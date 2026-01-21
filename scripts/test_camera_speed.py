#!/usr/bin/env python3
"""Test camera frame rate without ROS2 overhead."""

import time
import sys

def test_with_ros2():
    """Test with ROS2 (current implementation)."""
    import numpy as np
    from sensor_msgs.msg import Image, CompressedImage
    import cv2

    print("=== Testing ROS2 Image Conversion ===")

    # Simulate getting a frame (640x480 BGR)
    frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    iterations = 50
    start = time.time()

    for i in range(iterations):
        # Convert BGR to RGB
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # Create Image message
        image_msg = Image()
        image_msg.height = 480
        image_msg.width = 640
        image_msg.encoding = 'rgb8'
        image_msg.step = 640 * 3
        image_msg.data = frame_rgb.tobytes()

        # Compress
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        _, compressed_data = cv2.imencode('.jpg', frame, encode_param)

    elapsed = time.time() - start
    fps = iterations / elapsed
    print(f"ROS2 conversion: {iterations} frames in {elapsed:.2f}s = {fps:.1f} FPS")
    print(f"Per frame: {1000/fps:.1f}ms")

    return fps

def test_direct():
    """Test without ROS2 (just frame read)."""
    import cv2

    print("\n=== Testing Direct Frame Access ===")

    # Try to open camera
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("No camera available, using synthetic test")
        return None

    iterations = 50
    count = 0
    start = time.time()

    for i in range(iterations):
        ret, frame = cap.read()
        if ret:
            count += 1

    elapsed = time.time() - start
    fps = count / elapsed
    print(f"Direct camera: {count} frames in {elapsed:.2f}s = {fps:.1f} FPS")
    print(f"Per frame: {1000/fps:.1f}ms")

    cap.release()
    return fps

def test_compression_only():
    """Test just JPEG compression speed."""
    import cv2
    import numpy as np

    print("\n=== Testing JPEG Compression Only ===")

    frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)

    iterations = 50
    start = time.time()

    for i in range(iterations):
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        _, compressed_data = cv2.imencode('.jpg', frame, encode_param)

    elapsed = time.time() - start
    fps = iterations / elapsed
    print(f"JPEG compression: {iterations} frames in {elapsed:.2f}s = {fps:.1f} FPS")
    print(f"Per frame: {1000/fps:.1f}ms")

    return fps

if __name__ == '__main__':
    print("Camera Performance Test\n")

    ros2_fps = test_with_ros2()
    comp_fps = test_compression_only()
    direct_fps = test_direct()

    print("\n=== Summary ===")
    print(f"ROS2 full pipeline: {ros2_fps:.1f} FPS")
    print(f"JPEG compression: {comp_fps:.1f} FPS")
    if direct_fps:
        print(f"Direct camera: {direct_fps:.1f} FPS")
