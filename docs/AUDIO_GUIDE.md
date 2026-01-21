# 音频使用指南

## 设计理念

在 Reachy Mini ROS2 包中，**音频功能保持在 SDK 层面**，不通过 ROS2 topics 发布。

### 为什么这样设计？

#### ✅ 视频流 → ROS2
- **持续采集**: 摄像头一直在产生数据
- **多订阅者**: 多个节点可能同时需要（目标检测、导航、录制等）
- **标准处理**: ROS2 生态有完整的图像处理工具链
- **被动传感器**: 只观察，不影响环境

#### ❌ 音频流 → SDK 直接调用
- **事件驱动**: 播放声音是即时响应，不是持续流
- **独占资源**: 喇叭同时只能播一个声音
- **即时性要求**: 不需要经过 ROS2 消息队列的延迟
- **简单直接**: `reachy.media.play_sound()` 比发布消息更清晰

## 使用方法

### 方法 1: 在独立节点中使用

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from reachy_mini import ReachyMini

class MyNode(Node):
    def __init__(self):
        super().__init__('my_node')

        # 创建 Reachy 实例
        self.reachy = ReachyMini(media_backend='default')

    def on_success(self):
        # 直接播放声音
        self.reachy.media.play_sound('wake_up.wav')
        self.get_logger().info('✅ Task completed!')
```

### 方法 2: 通过服务触发

```python
# 创建服务让其他节点触发声音
self.play_sound_srv = self.create_service(
    Trigger,
    '~/play_sound',
    self.play_sound_callback
)

def play_sound_callback(self, request, response):
    self.reachy.media.play_sound('wake_up.wav')
    response.success = True
    return response
```

```bash
# 从命令行调用
ros2 service call /my_node/play_sound std_srvs/srv/Trigger
```

### 方法 3: 与 ROS2 控制结合

```python
class RobotController(Node):
    def __init__(self):
        super().__init__('controller')
        self.reachy = ReachyMini()

        # 订阅控制命令
        self.cmd_sub = self.create_subscription(
            String,
            '/robot/command',
            self.command_callback,
            10
        )

    def command_callback(self, msg):
        if msg.data == 'wake_up':
            # ROS2 控制
            self.reachy.wake_up()
            # SDK 音频
            self.reachy.media.play_sound('wake_up.wav')
```

## 可用的音频功能

### 播放声音

```python
# 播放内置声音
reachy.media.play_sound('wake_up.wav')
reachy.media.play_sound('go_sleep.wav')

# 播放自定义声音
reachy.media.play_sound('/path/to/your/sound.wav')
```

### 录制音频（按需）

```python
# 开始录制
reachy.media.audio.start_recording()

# 获取音频样本
audio_data = reachy.media.audio.get_audio_sample()

# 处理音频数据...
```

### 麦克风阵列（ReSpeaker）

```python
# 如果有 ReSpeaker 麦克风阵列
if reachy.media.audio._respeaker:
    # 访问麦克风阵列功能
    # 例如：声源定位 (Direction of Arrival)
    pass
```

## 高级场景

### 如果你需要 ROS2 音频流

对于特殊应用（持续音频分析、多节点协作、音视频同步），可以自行扩展：

```python
# 创建自定义音频发布器
from std_msgs.msg import Float32MultiArray

class AudioStreamNode(Node):
    def __init__(self):
        super().__init__('audio_stream')
        self.reachy = ReachyMini()

        # 发布音频数据
        self.audio_pub = self.create_publisher(
            Float32MultiArray,
            '/audio/stream',
            10
        )

        # 定时采集
        self.create_timer(0.1, self.publish_audio)

    def publish_audio(self):
        audio_data = self.reachy.media.audio.get_audio_sample()
        if audio_data is not None:
            msg = Float32MultiArray()
            msg.data = audio_data.tolist()
            self.audio_pub.publish(msg)
```

但对于 99% 的用户，直接使用 SDK 更简单！

## 示例代码

### 完整示例：带音频反馈的控制器

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_srvs.srv import Trigger
from reachy_mini import ReachyMini

class AudioController(Node):
    def __init__(self):
        super().__init__('audio_controller')
        self.reachy = ReachyMini(media_backend='default')

        # 唤醒服务
        self.wake_srv = self.create_service(
            Trigger, '~/wake_up', self.wake_up_callback
        )

        # 睡眠服务
        self.sleep_srv = self.create_service(
            Trigger, '~/goto_sleep', self.goto_sleep_callback
        )

    def wake_up_callback(self, request, response):
        try:
            self.reachy.wake_up()  # ROS2 动作
            self.reachy.media.play_sound('wake_up.wav')  # 音频反馈

            response.success = True
            response.message = 'Woke up with sound!'
        except Exception as e:
            response.success = False
            response.message = str(e)

        return response

    def goto_sleep_callback(self, request, response):
        try:
            self.reachy.media.play_sound('go_sleep.wav')  # 先播放
            self.reachy.goto_sleep()  # 然后睡眠

            response.success = True
            response.message = 'Went to sleep with sound!'
        except Exception as e:
            response.success = False
            response.message = str(e)

        return response

def main():
    rclpy.init()
    node = AudioController()
    rclpy.spin(node)
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### 运行示例

```bash
# 启动节点
ros2 run reachy_mini_ros2 audio_demo.py

# 调用服务（会播放声音）
ros2 service call /audio_demo_node/play_demo_sound std_srvs/srv/Trigger
```

## 总结

| 功能 | 实现方式 | 原因 |
|------|---------|------|
| 📹 摄像头 | ROS2 topics | 持续流、多订阅者、标准生态 |
| 🔊 音频播放 | SDK 直接调用 | 事件驱动、独占资源、即时性 |
| 🎤 音频录制 | SDK 按需调用 | 按需使用、不需要持续流 |
| 🤖 运动控制 | ROS2 topics/services | 分布式控制、标准化 |
| 📊 传感器 | ROS2 topics | 持续数据、多节点需要 |

**核心原则**: 用对的工具做对的事。ROS2 适合持续数据流和分布式控制，SDK 适合事件驱动和独占资源。
