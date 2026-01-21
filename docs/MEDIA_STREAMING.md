# 摄像头和音频流集成说明

## 概述

本文档说明 Reachy Mini ROS2 包中的视频和音频流集成。

## 视频流架构

### 发布的 Topics

1. **原始图像** (`~/camera/image_raw`)
   - 类型: `sensor_msgs/Image`
   - 编码: RGB8
   - 频率: ~30 FPS
   - 用途: 计算机视觉处理

2. **压缩图像** (`~/camera/image_raw/compressed`)
   - 类型: `sensor_msgs/CompressedImage`
   - 格式: JPEG (质量 80%)
   - 频率: ~30 FPS
   - 用途: 网络传输（减少带宽）

3. **相机标定** (`~/camera/camera_info`)
   - 类型: `sensor_msgs/CameraInfo`
   - 包含: K 矩阵、畸变参数
   - 频率: ~30 FPS

### 实现细节

- **线程安全**: 视频流在独立线程中运行，不影响主控制循环
- **按需发布**: 只有在有订阅者时才发布（节省 CPU）
- **帧率限制**: 限制在 30 FPS 以避免系统过载
- **自动转换**: BGR (OpenCV) → RGB (ROS2 标准)

### 支持的后端

- `default`: OpenCV (跨平台)
- `gstreamer`: GStreamer (高级功能)
- `webrtc`: WebRTC (远程流式传输)
- `no_media`: 禁用所有媒体

## 音频流

### 当前状态

- ✅ SDK 音频接口集成
- ✅ 播放声音功能
- ✅ 麦克风阵列支持
- ⏳ ROS2 音频消息发布（开发中）

### 未来计划

将添加以下 ROS2 topics：

- `~/audio/microphone` - 原始音频数据
- `~/audio/doa` - 声源方向
- `~/audio/play_sound` - 播放声音服务

## 使用示例

### 1. 启动带摄像头的节点

```bash
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    media_backend:=default \
    enable_camera:=true
```

### 2. 查看摄像头流

```bash
# 使用内置查看器
ros2 run reachy_mini_ros2 camera_viewer.py

# 或使用 ROS2 工具
ros2 run rqt_image_view rqt_image_view
```

### 3. 在代码中使用

```python
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge

class MyVisionNode(Node):
    def __init__(self):
        super().__init__('my_vision')
        self.bridge = CvBridge()
        self.sub = self.create_subscription(
            Image,
            '/reachy_mini_bridge/camera/image_raw',
            self.image_callback,
            10
        )

    def image_callback(self, msg):
        cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')
        # 处理图像...
```

### 4. 使用压缩流（远程操作）

```bash
# 在机器人端（发布压缩图像）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py enable_camera:=true

# 在远程端（订阅压缩图像）
ros2 run image_view image_view --ros-args \
    --remap image:=/reachy_mini_bridge/camera/image_raw/compressed
```

## 性能优化

### 减少 CPU 使用

1. 使用压缩图像而非原始图像
2. 降低发布频率
3. 只订阅需要的 topics
4. 使用 `BEST_EFFORT` QoS

### 减少网络带宽

1. 优先使用压缩图像
2. 调整 JPEG 质量参数
3. 降低分辨率（通过 SDK 配置）

## 依赖项

### 必需
- `cv_bridge`: ROS2 图像桥接
- `sensor_msgs`: 传感器消息定义
- `opencv-python`: OpenCV 库

### 可选
- `image_transport`: 高级图像传输
- `rqt_image_view`: 图像查看器
- `image_view`: 简单图像查看器

### 安装

```bash
# Ubuntu/Debian
sudo apt install \
    ros-${ROS_DISTRO}-cv-bridge \
    ros-${ROS_DISTRO}-image-transport \
    ros-${ROS_DISTRO}-rqt-image-view \
    ros-${ROS_DISTRO}-image-view

# Python 依赖
pip install opencv-python
```

## 故障排除

### 问题: 没有图像发布

**解决方案**:
1. 检查 media_backend 不是 `no_media`
2. 确认 enable_camera 为 true
3. 验证摄像头硬件连接
4. 查看日志: `ros2 node info /reachy_mini_bridge`

### 问题: 图像延迟高

**解决方案**:
1. 使用压缩图像
2. 检查网络连接
3. 使用 BEST_EFFORT QoS
4. 减少订阅者数量

### 问题: cv_bridge 错误

**解决方案**:
```bash
sudo apt install ros-${ROS_DISTRO}-cv-bridge
# 或
pip install cv-bridge
```

## 参考

- [sensor_msgs/Image](http://docs.ros.org/en/api/sensor_msgs/html/msg/Image.html)
- [sensor_msgs/CompressedImage](http://docs.ros.org/en/api/sensor_msgs/html/msg/CompressedImage.html)
- [sensor_msgs/CameraInfo](http://docs.ros.org/en/api/sensor_msgs/html/msg/CameraInfo.html)
- [cv_bridge](http://wiki.ros.org/cv_bridge)
