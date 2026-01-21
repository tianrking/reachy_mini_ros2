# Reachy Mini ROS2 Bridge

完整的 ROS2 封装包，将 Reachy Mini Python SDK 转换为标准的 ROS2 topics、services 和 actions。

[![ROS2](https://img.shields.io/badge/ROS2-Humble%20%7C%20Iron%20%7C%20Rolling-blue)](https://docs.ros.org/)
[![Python](https://img.shields.io/badge/Python-3.8+-green)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-yellow)](LICENSE)

---

## 📖 目录

- [功能特性](#功能特性)
- [系统架构](#系统架构)
- [快速开始](#快速开始)
- [详细安装](#详细安装)
- [启动流程](#启动流程)
- [ROS2 接口](#ros2-接口)
- [使用示例](#使用示例)
- [配置参数](#配置参数)
- [视频和音频](#视频和音频)
- [故障排除](#故障排除)
- [开发与扩展](#开发与扩展)

---

## 🎯 功能特性

### ✅ 完整的机器人控制
- **运动控制**: 头部姿态、天线位置、身体偏航
- **传感器数据**: 关节状态、IMU 数据、头部位姿
- **行为控制**: wake_up, goto_sleep, 重力补偿
- **电机管理**: 启用/禁用电机、录制/回放动作

### 📹 媒体流集成
- **摄像头视频流**:
  - 原始图像 (sensor_msgs/Image, RGB8, ~30Hz)
  - 压缩图像 (sensor_msgs/CompressedImage, JPEG, ~30Hz)
  - 相机标定 (sensor_msgs/CameraInfo, K矩阵 + 畸变参数)
- **音频**: 保持在 SDK 层面，通过 `reachy.media.play_sound()` 直接调用

### 🛠️ 开发工具
- **键盘遥控**: 实时控制机器人（头部、天线、身体）
- **摄像头查看器**: 查看实时视频流
- **快速启动脚本**: 自动化检查和配置
- **完整文档**: 启动指南、API 文档、示例代码

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│                    机器人端 / 本地机器                         │
│                                                               │
│  ┌──────────────┐         ┌─────────────────┐                │
│  │   硬件/仿真   │ ◄─────► │ reachy-daemon   │                │
│  │  (电机/传感器) │         │ (Zenoh 服务器)   │                │
│  └──────────────┘         └────────┬────────┘                │
│                                    │                          │
│                   启动命令: uv run reachy-mini-daemon          │
│                                    │                          │
└────────────────────────────────────┼──────────────────────────┘
                                     │
                          Zenoh Protocol (本地 / 网络)
                                     │
┌────────────────────────────────────┼──────────────────────────┐
│              ROS2 环境 (同一台机器 或 远程机器)                   │
│                                    │                          │
│  ┌─────────────────────────────────▼──────────────────┐       │
│  │         reachy_mini_ros2 bridge                    │       │
│  │                                                     │       │
│  │  ┌──────────────────┐                              │       │
│  │  │ Reachy Mini SDK  │ ← 必须安装！                 │       │
│  │  │ (通过 Zenoh 连接) │                              │       │
│  │  └────────┬─────────┘                              │       │
│  │           │                                         │       │
│  │  ┌────────▼─────────────────────────┐              │       │
│  │  │  ROS2 Bridge Node                │              │       │
│  │  │  • 状态发布 (50Hz)                │              │       │
│  │  │  • 摄像头流 (30Hz)                │              │       │
│  │  │  • 命令订阅                       │              │       │
│  │  │  • 服务提供                       │              │       │
│  │  └────────┬─────────────────────────┘              │       │
│  └───────────┼──────────────────────────────────────────┘       │
│              │                                                 │
│     ┌────────▼─────────────────────────────┐                  │
│     │      ROS2 Topics & Services           │                  │
│     ├───────────────────────────────────────┤                  │
│     │  📊 状态: /joint_states, /head_pose   │                  │
│     │  📹 视频: /camera/image_raw           │                  │
│     │  🎮 控制: /cmd_head_pose, /cmd_*      │                  │
│     │  🔧 服务: /wake_up, /goto_sleep       │                  │
│     └──────────┬────────────────────────────┘                  │
│                │                                                │
│     ┌──────────▼──────────┐  ┌────────────────┐               │
│     │   你的 ROS2 节点     │  │  ROS2 工具     │               │
│     │  • 视觉处理         │  │  • rviz2       │               │
│     │  • 运动规划         │  │  • rqt         │               │
│     │  • 行为控制         │  │  • rosbag      │               │
│     └─────────────────────┘  └────────────────┘               │
└────────────────────────────────────────────────────────────────┘
```

### 关键设计决策

| 组件 | 实现方式 | 原因 |
|------|---------|------|
| 📹 **摄像头** | ROS2 Topics | 持续数据流、多订阅者、标准生态 |
| 🔊 **音频** | SDK 直接调用 | 事件驱动、独占资源、即时响应 |
| 🤖 **控制** | ROS2 Topics/Services | 分布式控制、标准化接口 |
| 📊 **传感器** | ROS2 Topics | 持续数据、多节点共享 |

---

## 🚀 快速开始

### 前提条件

- Ubuntu 22.04 (推荐) 或 Ubuntu 20.04
- ROS2 Humble / Iron / Rolling
- Python 3.8+
- 网络连接到 Reachy Mini 机器人（或本地仿真）

### 3 步启动

#### 步骤 1: 安装依赖

```bash
# 1.1 克隆并安装 Reachy Mini SDK（ROS2 环境必须安装！）
# 克隆 SDK
git clone https://github.com/pollen-robotics/reachy_mini.git
cd reachy_mini

# 先 source ROS2 环境！
source /opt/ros/${ROS_DISTRO}/setup.bash

# 在 ROS2 环境中安装 SDK
pip install -e .

# 验证 SDK 安装
python3 -c "import reachy_mini; print('✓ SDK installed in ROS2 environment')"

# 1.2 安装 ROS2 依赖
sudo apt update
sudo apt install \
    ros-${ROS_DISTRO}-cv-bridge \
    ros-${ROS_DISTRO}-image-transport \
    ros-${ROS_DISTRO}-rqt-image-view \
    python3-opencv

# 1.3 克隆并编译 ROS2 包
# 返回上层目录
cd ..

# 克隆本项目（或使用你已有的）
# git clone https://github.com/your/reachy_mini_ros2.git
cd reachy_mini_ros2

# 编译 ROS2 包
colcon build --packages-select reachy_mini_ros2
source install/setup.bash
```

#### 步骤 2: 启动 Daemon

```bash
# 在新终端中启动 daemon
cd reachy_mini

# 真实机器人（使用 uv，推荐）
uv run reachy-mini-daemon

# 或仿真模式
uv run reachy-mini-daemon --sim

# 如果 SDK 已安装到系统（不推荐，但也可以）
# reachy-mini-daemon
```

**成功标志**: 看到 `INFO: Application startup complete.`

#### 步骤 3: 启动 ROS2 Bridge

```bash
# 在新终端中
cd reachy_mini_ros2

# 方法 A: 使用快速启动脚本（推荐）
./scripts/start_bridge.sh
# 根据提示选择连接模式

# 方法 B: 手动启动
source /opt/ros/${ROS_DISTRO}/setup.bash
source install/setup.bash
ros2 launch reachy_mini_ros2 reachy_mini.launch.py
```

### 验证安装

```bash
# 新终端：查看 ROS2 topics
source /opt/ros/${ROS_DISTRO}/setup.bash
source install/setup.bash

# 列出所有话题
ros2 topic list
# 应该看到:
# /reachy_mini_bridge/joint_states
# /reachy_mini_bridge/camera/image_raw
# /reachy_mini_bridge/head_pose
# ...

# 检查发布频率
ros2 topic hz /reachy_mini_bridge/joint_states
# 应该显示: average rate: 50.XXX

# 查看摄像头
ros2 run reachy_mini_ros2 camera_viewer.py
```

**🎉 恭喜！如果看到以上输出，安装成功！**

---

## 📦 详细安装

### 系统要求

| 组件 | 版本要求 | 备注 |
|------|---------|------|
| OS | Ubuntu 22.04 / 20.04 | 推荐 22.04 |
| ROS2 | Humble / Iron / Rolling | Humble 最稳定 |
| Python | 3.8+ | 系统自带即可 |
| Reachy Mini SDK | 最新版 | 必须在 ROS2 环境安装 |

### 依赖安装

#### 1. ROS2 环境准备

```bash
# 如果还没安装 ROS2
# Ubuntu 22.04 - ROS2 Humble
sudo apt update
sudo apt install software-properties-common
sudo add-apt-repository universe
sudo apt install curl -y
sudo curl -sSL https://raw.githubusercontent.com/ros/rosdistro/master/ros.key -o /usr/share/keyrings/ros-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/ros-archive-keyring.gpg] http://packages.ros.org/ros2/ubuntu $(. /etc/os-release && echo $UBUNTU_CODENAME) main" | sudo tee /etc/apt/sources.list.d/ros2.list > /dev/null
sudo apt update
sudo apt install ros-humble-desktop

# Source ROS2 环境（添加到 ~/.bashrc）
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

#### 2. Reachy Mini SDK

**重要**: SDK 需要在两个地方安装：
- **机器人端/Daemon 运行机器**：使用 `uv`（推荐）
- **ROS2 环境**：使用 `pip`（必须先 source ROS2）

```bash
# === 步骤 2.1: 克隆 Reachy Mini SDK ===
git clone https://github.com/pollen-robotics/reachy_mini.git
cd reachy_mini

# === 步骤 2.2: 机器人端安装（使用 uv，推荐）===
# 如果还没安装 uv
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env

# 使用 uv 安装 SDK
uv pip install -e .

# 验证（非 ROS 环境）
python3 -c "import reachy_mini; print('✓ SDK installed for daemon')"

# === 步骤 2.3: ROS2 环境安装（必须！）===
# 先 source ROS2 环境
source /opt/ros/${ROS_DISTRO}/setup.bash

# 然后用 pip 安装（不要用 uv）
pip install -e .

# 验证（ROS2 环境）
python3 << EOF
import reachy_mini
print(f"✓ Reachy Mini SDK version: {reachy_mini.__version__}")
print("✓ SDK installed in ROS2 environment")
EOF
```

**为什么需要两次安装？**
- **机器人端**：运行 daemon，使用 `uv` 管理独立环境
- **ROS2 环境**：bridge 需要导入 SDK，必须在 ROS2 Python 环境中

#### 3. ROS2 包依赖

```bash
# 必需的 ROS2 包
sudo apt install \
    ros-${ROS_DISTRO}-cv-bridge \
    ros-${ROS_DISTRO}-image-transport \
    ros-${ROS_DISTRO}-sensor-msgs \
    ros-${ROS_DISTRO}-geometry-msgs \
    ros-${ROS_DISTRO}-std-msgs \
    ros-${ROS_DISTRO}-std-srvs

# Python 依赖
sudo apt install \
    python3-opencv \
    python3-numpy \
    python3-scipy

# 可选工具（推荐）
sudo apt install \
    ros-${ROS_DISTRO}-rqt-image-view \
    ros-${ROS_DISTRO}-image-view \
    ros-${ROS_DISTRO}-rviz2
```

#### 4. 编译本包

```bash
# 进入 ROS2 工作空间
cd reachy_mini_ros2

# 编译
colcon build --packages-select reachy_mini_ros2

# Source 环境
source install/setup.bash

# 添加到 ~/.bashrc（可选，方便使用）
# 替换为你的实际路径
echo "source ~/reachy_mini_ros2/install/setup.bash" >> ~/.bashrc
```

### 验证安装

运行完整检查：

```bash
# 检查 ROS2
echo $ROS_DISTRO  # 应输出: humble/iron/rolling

# 检查 SDK
python3 -c "import reachy_mini; print('✓ SDK OK')"

# 检查 cv_bridge
python3 -c "from cv_bridge import CvBridge; print('✓ cv_bridge OK')"

# 检查 ROS2 包
ros2 pkg list | grep reachy_mini_ros2
# 应输出: reachy_mini_ros2

# 检查可执行文件
ros2 pkg executables reachy_mini_ros2
# 应列出: camera_viewer.py, reachy_mini_node.py 等
```

---

## 🎬 启动流程

### 完整启动顺序

```
1. 启动 Daemon (机器人端或本地)
   └─→ uv run reachy-mini-daemon

2. 启动 ROS2 Bridge (ROS2 环境)
   └─→ ros2 launch reachy_mini_ros2 reachy_mini.launch.py

3. 使用 ROS2 控制
   └─→ ros2 topic pub / ros2 service call / 你的节点
```

### 场景 1: 本地开发（同一台机器）

最简单的场景，daemon 和 ROS2 在同一台机器。

```bash
# === 终端 1: Daemon ===
cd reachy_mini
uv run reachy-mini-daemon          # 真实硬件
# 或
uv run reachy-mini-daemon --sim    # 仿真模式

# === 终端 2: ROS2 Bridge ===
cd reachy_mini_ros2
./scripts/start_bridge.sh
# 选择: "1) 连接到本地 daemon"

# === 终端 3: 控制和测试 ===
# 查看话题
ros2 topic list

# 遥控
ros2 run reachy_mini_ros2 reachy_mini_teleop.py

# 查看摄像头
ros2 run reachy_mini_ros2 camera_viewer.py
```

### 场景 2: 机器人 + 远程控制

Daemon 在机器人上，ROS2 在你的电脑上。

```bash
# === 在 Reachy Mini 机器人上 (192.168.1.100) ===
reachy-mini-daemon
# 确保防火墙允许 Zenoh 端口

# === 在你的远程电脑上 ===
# 1. 确保网络连通
ping 192.168.1.100

# 2. 启动 ROS2 bridge
cd reachy_mini_ros2
./scripts/start_bridge.sh
# 选择: "2) 连接到网络 daemon"

# ROS2 会自动通过 Zenoh 发现并连接
```

### 场景 3: 纯仿真开发

无需硬件，完全仿真。

```bash
# === 终端 1: 仿真 Daemon ===
cd reachy_mini
uv run reachy-mini-daemon --sim

# === 终端 2: ROS2 Bridge ===
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    use_sim:=true \
    connection_mode:=localhost_only

# === 终端 3: 开发和测试 ===
ros2 run reachy_mini_ros2 reachy_mini_teleop.py
```

### 启动参数说明

| 参数 | 默认值 | 说明 | 示例 |
|------|--------|------|------|
| `connection_mode` | `auto` | 连接模式 | `localhost_only`, `network`, `auto` |
| `use_sim` | `false` | 是否使用仿真 | `true`, `false` |
| `enable_camera` | `true` | 启用摄像头流 | `true`, `false` |
| `media_backend` | `default` | 媒体后端 | `no_media`, `default`, `gstreamer` |
| `publish_rate` | `50.0` | 状态发布频率 | `30.0`, `50.0`, `100.0` |

**示例**:

```bash
# 禁用摄像头以节省资源
ros2 launch reachy_mini_ros2 reachy_mini.launch.py enable_camera:=false

# 使用网络连接
ros2 launch reachy_mini_ros2 reachy_mini.launch.py connection_mode:=network

# 高频率发布（100Hz）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py publish_rate:=100.0
```

---

## 🔌 ROS2 接口

### 发布的 Topics

| Topic | 类型 | 频率 | 描述 |
|-------|------|------|------|
| `~/joint_states` | `sensor_msgs/JointState` | 50Hz | 关节位置（9 个关节） |
| `~/head_pose` | `geometry_msgs/PoseStamped` | 50Hz | 头部 6D 姿态 |
| `~/imu` | `sensor_msgs/Imu` | 50Hz | IMU 数据（加速度、陀螺仪、四元数） |
| `~/status` | `std_msgs/String` | 按需 | 机器人状态信息 |
| `~/camera/image_raw` | `sensor_msgs/Image` | ~30Hz | 原始 RGB 图像 |
| `~/camera/image_raw/compressed` | `sensor_msgs/CompressedImage` | ~30Hz | JPEG 压缩图像 |
| `~/camera/camera_info` | `sensor_msgs/CameraInfo` | ~30Hz | 相机标定信息 |

### 订阅的 Topics

| Topic | 类型 | 描述 |
|-------|------|------|
| `~/cmd_head_pose` | `geometry_msgs/PoseStamped` | 命令头部姿态（立即执行） |
| `~/cmd_antennas` | `std_msgs/Float64MultiArray` | 命令天线位置 [右, 左] (弧度) |
| `~/cmd_body_yaw` | `std_msgs/Float64MultiArray` | 命令身体偏航角 (弧度) |
| `~/cmd_goto` | `std_msgs/Float64MultiArray` | 执行平滑运动（带插值） |
| `~/cmd_look_at_world` | `geometry_msgs/PoseStamped` | 看向世界坐标点 |

### 提供的 Services

| Service | 类型 | 描述 |
|---------|------|------|
| `~/wake_up` | `std_srvs/Trigger` | 唤醒机器人（播放动画和声音） |
| `~/goto_sleep` | `std_srvs/Trigger` | 睡眠（移动到安全姿态） |
| `~/enable_motors` | `std_srvs/SetBool` | 启用/禁用所有电机 |
| `~/enable_gravity_compensation` | `std_srvs/SetBool` | 启用/禁用重力补偿 |
| `~/start_recording` | `std_srvs/Trigger` | 开始录制动作 |
| `~/stop_recording` | `std_srvs/Trigger` | 停止录制并返回数据 |

---

## 💡 使用示例

### 1. 查看机器人状态

```bash
# 查看关节状态
ros2 topic echo /reachy_mini_bridge/joint_states

# 查看头部姿态
ros2 topic echo /reachy_mini_bridge/head_pose

# 查看 IMU 数据
ros2 topic echo /reachy_mini_bridge/imu

# 检查发布频率
ros2 topic hz /reachy_mini_bridge/joint_states
```

### 2. 控制机器人

```bash
# 控制天线（单位：弧度）
ros2 topic pub --once /reachy_mini_bridge/cmd_antennas \
    std_msgs/msg/Float64MultiArray "{data: [0.5, 0.5]}"

# 控制身体偏航
ros2 topic pub --once /reachy_mini_bridge/cmd_body_yaw \
    std_msgs/msg/Float64MultiArray "{data: [0.3]}"

# 唤醒机器人
ros2 service call /reachy_mini_bridge/wake_up std_srvs/srv/Trigger

# 睡眠
ros2 service call /reachy_mini_bridge/goto_sleep std_srvs/srv/Trigger

# 启用电机
ros2 service call /reachy_mini_bridge/enable_motors \
    std_srvs/srv/SetBool "{data: true}"

# 禁用电机
ros2 service call /reachy_mini_bridge/enable_motors \
    std_srvs/srv/SetBool "{data: false}"
```

### 3. 查看摄像头

```bash
# 方法 1: 使用内置查看器
ros2 run reachy_mini_ros2 camera_viewer.py

# 方法 2: 使用 rqt
ros2 run rqt_image_view rqt_image_view

# 方法 3: 使用 image_view
ros2 run image_view image_view --ros-args \
    --remap image:=/reachy_mini_bridge/camera/image_raw

# 查看压缩图像（节省带宽）
ros2 run image_view image_view --ros-args \
    --remap image:=/reachy_mini_bridge/camera/image_raw/compressed

# 检查视频流频率
ros2 topic hz /reachy_mini_bridge/camera/image_raw
```

### 4. 键盘遥控

```bash
# 启动遥控节点
ros2 run reachy_mini_ros2 reachy_mini_teleop.py

# 按键控制:
# w/s/a/d/q/e - 头部控制
# r/f/t/g/y/h - 天线控制
# z/c - 身体旋转
# 1/2/3/4 - 行为（唤醒/睡眠/电机）
# 0 - 重置姿态
```

### 5. Python 代码示例

#### 简单控制节点

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float64MultiArray
from std_srvs.srv import Trigger
import numpy as np

class ReachyController(Node):
    def __init__(self):
        super().__init__('reachy_controller')

        # 创建发布者
        self.antennas_pub = self.create_publisher(
            Float64MultiArray,
            '/reachy_mini_bridge/cmd_antennas',
            10
        )

        # 创建服务客户端
        self.wake_up_client = self.create_client(
            Trigger,
            '/reachy_mini_bridge/wake_up'
        )

        self.get_logger().info('Reachy Controller initialized')

    def wake_up(self):
        """唤醒机器人"""
        request = Trigger.Request()
        future = self.wake_up_client.call_async(request)
        rclpy.spin_until_future_complete(self, future)
        return future.result()

    def wave_antennas(self):
        """摆动天线"""
        msg = Float64MultiArray()

        for i in range(100):
            angle = np.sin(i * 0.1) * 0.5
            msg.data = [angle, angle]
            self.antennas_pub.publish(msg)
            rclpy.spin_once(self, timeout_sec=0.01)

def main():
    rclpy.init()
    controller = ReachyController()

    # 唤醒机器人
    result = controller.wake_up()
    controller.get_logger().info(f'Wake up: {result.message}')

    # 摆动天线
    controller.wave_antennas()

    controller.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

#### 视觉处理节点

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import numpy as np

class VisionProcessor(Node):
    def __init__(self):
        super().__init__('vision_processor')
        self.bridge = CvBridge()

        self.subscription = self.create_subscription(
            Image,
            '/reachy_mini_bridge/camera/image_raw',
            self.image_callback,
            10
        )

        self.get_logger().info('Vision Processor started')

    def image_callback(self, msg):
        # 转换为 OpenCV 格式
        cv_image = self.bridge.imgmsg_to_cv2(msg, 'bgr8')

        # 图像处理
        gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)

        # 显示结果
        cv2.imshow('Original', cv_image)
        cv2.imshow('Edges', edges)
        cv2.waitKey(1)

def main():
    rclpy.init()
    node = VisionProcessor()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        cv2.destroyAllWindows()
        node.destroy_node()
        rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### 6. 录制和回放

```bash
# 录制 rosbag
ros2 bag record -a  # 录制所有话题

# 或录制特定话题
ros2 bag record \
    /reachy_mini_bridge/joint_states \
    /reachy_mini_bridge/camera/image_raw/compressed

# 回放
ros2 bag play <bag_file>

# 查看 bag 信息
ros2 bag info <bag_file>
```

---

## ⚙️ 配置参数

### 完整参数列表

| 参数 | 默认值 | 类型 | 描述 |
|------|--------|------|------|
| `robot_name` | `reachy_mini` | string | 机器人名称 |
| `connection_mode` | `auto` | string | 连接模式: `auto`, `localhost_only`, `network` |
| `spawn_daemon` | `false` | bool | 是否生成 daemon（通常为 false） |
| `use_sim` | `false` | bool | 是否使用仿真 |
| `timeout` | `5.0` | float | 连接超时（秒） |
| `automatic_body_yaw` | `true` | bool | 自动身体偏航补偿 |
| `log_level` | `INFO` | string | 日志级别: DEBUG, INFO, WARNING, ERROR |
| `media_backend` | `default` | string | 媒体后端: no_media, default, gstreamer, webrtc |
| `enable_camera` | `true` | bool | 启用摄像头流到 ROS2 |
| `publish_rate` | `50.0` | float | 状态发布频率（Hz） |

### 使用配置文件

```bash
# 1. 编辑配置文件
nano config/reachy_mini.yaml

# 2. 使用配置文件启动
ros2 run reachy_mini_ros2 reachy_mini_node.py \
    --ros-args --params-file config/reachy_mini.yaml
```

### 配置文件示例

```yaml
# config/reachy_mini.yaml
reachy_mini_bridge:
  ros__parameters:
    robot_name: "reachy_mini"
    connection_mode: "localhost_only"
    use_sim: false
    timeout: 5.0
    automatic_body_yaw: true
    log_level: "INFO"
    media_backend: "default"
    enable_camera: true
    publish_rate: 50.0
```

---

## 🎥 视频和音频

### 摄像头视频流

摄像头自动发布 3 个 topics：

#### 1. 原始图像 (`~/camera/image_raw`)

- **类型**: `sensor_msgs/Image`
- **格式**: RGB8
- **频率**: ~30 FPS
- **用途**: 图像处理、计算机视觉算法

```bash
# 查看原始图像
ros2 run image_view image_view --ros-args \
    --remap image:=/reachy_mini_bridge/camera/image_raw
```

#### 2. 压缩图像 (`~/camera/image_raw/compressed`)

- **类型**: `sensor_msgs/CompressedImage`
- **格式**: JPEG (质量 80%)
- **频率**: ~30 FPS
- **用途**: 网络传输、远程查看（节省 70-90% 带宽）

```bash
# 远程查看时使用压缩图像
ros2 run image_view image_view --ros-args \
    --remap image:=/reachy_mini_bridge/camera/image_raw/compressed
```

#### 3. 相机标定 (`~/camera/camera_info`)

- **类型**: `sensor_msgs/CameraInfo`
- **内容**: 内参矩阵 K、畸变参数 D、投影矩阵 P
- **用途**: 3D 重建、目标定位、AR 应用

```bash
# 查看相机标定信息
ros2 topic echo /reachy_mini_bridge/camera/camera_info
```

### 音频播放和录制

**设计决策**: 音频功能保持在 SDK 层面，不通过 ROS2 topics。

#### 为什么音频不在 ROS2 中？

| 特性 | 视频流 | 音频 |
|------|--------|------|
| **数据特性** | 持续采集 | 事件驱动 |
| **使用模式** | 多订阅者 | 独占资源 |
| **时效性** | 可接受延迟 | 需即时响应 |
| **复杂度** | ROS2 标准化 | SDK 更简单 |

#### 使用音频（在 ROS2 节点中）

```python
#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from reachy_mini import ReachyMini

class AudioNode(Node):
    def __init__(self):
        super().__init__('audio_node')

        # 创建 Reachy 实例（带音频支持）
        self.reachy = ReachyMini(media_backend='default')

    def play_success_sound(self):
        # 直接播放声音 - 简单直接！
        self.reachy.media.play_sound('wake_up.wav')
        self.get_logger().info('🔊 Played success sound')

    def record_audio(self):
        # 录制音频
        self.reachy.media.audio.start_recording()
        audio_data = self.reachy.media.audio.get_audio_sample()
        return audio_data

def main():
    rclpy.init()
    node = AudioNode()

    # 播放声音
    node.play_success_sound()

    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()
```

**参见**: [docs/AUDIO_GUIDE.md](docs/AUDIO_GUIDE.md) 了解更多音频使用方法。

### 禁用媒体流

```bash
# 完全禁用媒体（无摄像头）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    media_backend:=no_media

# 仅禁用摄像头（保留音频 SDK 功能）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    enable_camera:=false
```

---

## 🔧 故障排除

### 常见问题

#### 1. "未检测到 ROS2 环境"

```bash
# 检查
echo $ROS_DISTRO
# 如果为空，则

# 解决
source /opt/ros/humble/setup.bash

# 永久生效
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
```

#### 2. "Reachy Mini SDK 未安装"

```bash
# 检查
python3 -c "import reachy_mini"

# 如果报错，安装（在 ROS2 环境中）
source /opt/ros/${ROS_DISTRO}/setup.bash
cd reachy_mini
pip install -e .
```

#### 3. "Failed to connect to Reachy Mini"

```bash
# 1. 检查 daemon 是否运行
ps aux | grep reachy-mini-daemon

# 2. 检查网络连接（远程模式）
ping <机器人IP>

# 3. 测试 SDK 连接
python3 << EOF
from reachy_mini import ReachyMini
try:
    r = ReachyMini(connection_mode='localhost_only', timeout=10.0)
    print("✓ Connected!")
except Exception as e:
    print(f"✗ Error: {e}")
EOF
```

#### 4. "No module named 'cv_bridge'"

```bash
# 安装 cv_bridge
sudo apt install ros-${ROS_DISTRO}-cv-bridge

# 验证
python3 -c "from cv_bridge import CvBridge; print('OK')"
```

#### 5. 摄像头没有画面

```bash
# 检查摄像头话题是否发布
ros2 topic list | grep camera

# 检查发布频率
ros2 topic hz /reachy_mini_bridge/camera/image_raw

# 查看日志
ros2 node info /reachy_mini_bridge

# 确认 enable_camera 为 true
ros2 param get /reachy_mini_bridge enable_camera
```

#### 6. 延迟过高

```bash
# 1. 使用压缩图像
# 压缩图像比原始图像节省 70-90% 带宽

# 2. 降低发布频率
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    publish_rate:=30.0

# 3. 使用 BEST_EFFORT QoS（已默认用于视频）

# 4. 检查网络
ping <机器人IP>
iperf3 -c <机器人IP>  # 测试带宽
```

### 调试工具

```bash
# 查看所有节点
ros2 node list

# 查看节点信息
ros2 node info /reachy_mini_bridge

# 查看所有话题
ros2 topic list

# 查看话题信息
ros2 topic info /reachy_mini_bridge/joint_states

# 查看话题类型
ros2 topic type /reachy_mini_bridge/camera/image_raw

# 实时查看话题数据
ros2 topic echo /reachy_mini_bridge/joint_states --no-arr

# 查看服务
ros2 service list

# 查看参数
ros2 param list
ros2 param get /reachy_mini_bridge publish_rate

# 查看 TF 树（如果启用）
ros2 run tf2_tools view_frames
```

### 日志级别

```bash
# DEBUG 级别（详细日志）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    log_level:=DEBUG

# 查看 ROS2 日志
ros2 run rqt_console rqt_console
```

---

## 🛠️ 开发与扩展

### 添加自定义节点

```python
#!/usr/bin/env python3
"""自定义 Reachy Mini 控制节点"""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_srvs.srv import Trigger

class MyReachyNode(Node):
    def __init__(self):
        super().__init__('my_reachy_node')

        # 订阅关节状态
        self.joint_sub = self.create_subscription(
            JointState,
            '/reachy_mini_bridge/joint_states',
            self.joint_callback,
            10
        )

        # 创建自己的服务
        self.custom_srv = self.create_service(
            Trigger,
            '~/my_custom_action',
            self.custom_action_callback
        )

    def joint_callback(self, msg):
        # 处理关节数据
        self.get_logger().info(f'Joints: {msg.position}')

    def custom_action_callback(self, request, response):
        # 自定义行为
        self.get_logger().info('Executing custom action')
        response.success = True
        response.message = 'Custom action completed'
        return response

def main():
    rclpy.init()
    node = MyReachyNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()
```

### 添加自定义消息

```bash
# 1. 创建消息包
ros2 pkg create --build-type ament_cmake reachy_mini_msgs

# 2. 定义消息
# reachy_mini_msgs/msg/CustomCommand.msg
float64[] target_positions
float64 duration
uint8 interpolation_method

# 3. 更新 CMakeLists.txt 和 package.xml

# 4. 编译
colcon build --packages-select reachy_mini_msgs

# 5. 在节点中使用
from reachy_mini_msgs.msg import CustomCommand
```

### 性能优化

```python
# 使用 MultiThreadedExecutor 提高并发性能
from rclpy.executors import MultiThreadedExecutor

def main():
    rclpy.init()

    node1 = VisionNode()
    node2 = ControlNode()

    executor = MultiThreadedExecutor()
    executor.add_node(node1)
    executor.add_node(node2)

    try:
        executor.spin()
    finally:
        executor.shutdown()
        node1.destroy_node()
        node2.destroy_node()
        rclpy.shutdown()
```

---

## 📚 文档资源

- **[docs/STARTUP_GUIDE.md](docs/STARTUP_GUIDE.md)** - 详细启动指南和故障排除
- **[docs/AUDIO_GUIDE.md](docs/AUDIO_GUIDE.md)** - 音频使用完整指南
- **[docs/MEDIA_STREAMING.md](docs/MEDIA_STREAMING.md)** - 视频流技术文档
- **[scripts/](scripts/)** - 示例脚本和工具

---

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

### 开发设置

```bash
# 克隆仓库
git clone <your_repo>
cd reachy_mini_ros2

# 安装开发依赖
pip install -e ".[dev]"

# 运行测试
colcon test --packages-select reachy_mini_ros2
```

---

## 📄 许可证

Apache-2.0 License - 详见 [LICENSE](LICENSE) 文件

---

## 🙏 致谢

- [Pollen Robotics](https://pollen-robotics.com/) - Reachy Mini 机器人
- [ROS2](https://docs.ros.org/) - 机器人操作系统
- 社区贡献者

---

## 📞 支持

- **问题追踪**: [GitHub Issues](https://github.com/your/repo/issues)
- **讨论**: [GitHub Discussions](https://github.com/your/repo/discussions)
- **文档**: [docs/](docs/)

---

**Happy Coding! 🚀**

让 Reachy Mini 在 ROS2 中动起来吧！
