# Reachy Mini ROS2 架构文档

## 概述

本文档详细说明了 Reachy Mini ROS2 Bridge 的完整架构，包括硬件设备映射、数据流向、Topic 映射关系以及当前开发状态。

---

## 1. 硬件设备映射

当 Reachy Mini Lite 通过 USB 连接到电脑时，系统会识别出以下设备：

### 1.1 USB 设备列表

| 设备类型 | 系统设备路径 | 硬件标识 | 原始接口 | 规格参数 |
|---------|-------------|---------|---------|---------|
| **摄像头** | `/dev/video3` | `Reachy Mini Camera` (usb-0000:00:14.0-4.4) | V4L2 | MJPEG: 3840x2592@30fps, YUYV: 1920x1080@5fps |
| **摄像头** | `/dev/video4` | 同上 (备用) | V4L2 | 同上 |
| **麦克风** | `hw:1,0` (ALSA) | `Reachy Mini Camera` USB Audio | ALSA | USB Audio Class |
| **扬声器** | `hw:3,0` (ALSA) | `Reachy Mini Audio` USB Audio | ALSA | USB Audio Class |

### 1.2 设备检测命令

```bash
# 查看视频设备
v4l2-ctl --list-devices

# 查看音频设备
aplay -l   # 播放设备
arecord -l # 录音设备

# 查看特定摄像头支持的格式
v4l2-ctl --device=/dev/video3 --list-formats-ext
```

---

## 2. 数据流向架构

### 2.1 整体架构图

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Reachy Mini 硬件层                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │   电机/     │    │   摄像头     │    │   麦克风/   │    │             │  │
│  │   传感器    │    │  /dev/video3│    │   扬声器    │    │             │  │
│  └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └────────────┘  │
└─────────┼──────────────────┼──────────────────┼────────────────────────────┘
          │                  │                  │
    ┌─────▼──────────┐ ┌────▼─────┐    ┌──────▼──────┐    ┌──────┐
    │ reachy-daemon  │ │ reachy-  │    │   V4L2      │    │ ALSA  │
    │ (Zenoh 服务器) │ │ daemon   │    │   驱动      │    │ 驱动  │
    └─────┬──────────┘ └────┬─────┘    └──────┬──────┘    └───┬───┘
          │                │                  │                │
    ┌─────┴────────────────┴──────────────────┴────────────────┴──────┐
    │                         ROS2 Bridge Layer                       │
    ├───────────────────────────────────────────────────────────────────────┤
    │                                                                       │
    │   ┌─────────────────────────────────────────────────────────────┐    │
    │   │                    reachy_mini_ros2                         │    │
    │   │                                                             │    │
    │   │  ┌──────────────────┐         ┌──────────────────┐         │    │
    │   │  │   SDK 转发       │         │  直接USB读取      │         │    │
    │   │  │  (通过 Zenoh)    │         │  (bypass SDK)    │         │    │
    │   │  │                  │         │                  │         │    │
    │   │  │ • 电机控制       │         │ • 摄像头 (/dev/video3)│      │    │
    │   │  │                  │         │ • 麦克风 (待开发) │         │    │
    │   │  │                  │         │ • 扬声器 (待开发)│         │    │
    │   │  └────────┬─────────┘         └────────┬─────────┘         │    │
    │   └───────────┼──────────────────────────────┼────────────────────┘    │
    └───────────────┼──────────────────────────────┼─────────────────────────┘
                    │                              │
                    ▼                              ▼
    ┌───────────────────────────────────────────────────────────────────────┐
    │                          ROS2 Topics                                  │
    └───────────────────────────────────────────────────────────────────────┘
```

### 2.2 数据路径说明

#### SDK 转发路径 (通过 Zenoh)
```
硬件 → reachy-daemon (Zenoh) → ReachyMini SDK → ROS2 Bridge → ROS2 Topics
```

#### 直接 USB 读取路径 (绕过 SDK)
```
硬件 → V4L2/ALSA 驱动 → ROS2 Bridge → ROS2 Topics
```

---

## 3. ROS2 Topic 完整映射表

### 3.1 SDK 转发 Topics (已实现 ✅)

| ROS2 Topic | 数据来源 | 发布频率 | 消息类型 | 说明 |
|-----------|---------|---------|---------|------|
| `~/joint_states` | reachy.daemon → SDK | 50Hz | sensor_msgs/JointState | 9个关节位置 [body_rotation, stewart_1~6, right_antenna, left_antenna] |
| `~/head_pose` | reachy.daemon → SDK | 50Hz | geometry_msgs/PoseStamped | 头部6D姿态 (位置 + 四元数) |

**说明**: 这些数据必须通过 SDK 获取，因为涉及硬件控制协议和传感器数据处理。

### 3.2 直接 USB 读取 Topics (已实现 ✅)

| ROS2 Topic | 数据来源 | 发布频率 | 消息类型 | 设备路径 | 状态 |
|-----------|---------|---------|---------|---------|------|
| `~/camera/image_raw/compressed` | `/dev/video3` | ~30fps | sensor_msgs/CompressedImage | JPEG 压缩图像 | ✅ 完成 |
| `~/camera/camera_info` | 固定参数 | 1Hz | sensor_msgs/CameraInfo | 相机标定信息 | ✅ 完成 |

**启动方式**: `ros2 launch reachy_mini_ros2 reachy_mini.launch.py enable_camera:=false`

### 3.3 控制指令 Topics (已实现 ✅)

| ROS2 Topic | 目标 | 消息类型 | 说明 | 状态 |
|-----------|------|---------|------|------|
| `~/cmd_head_pose` | SDK | geometry_msgs/PoseStamped | 立即执行头部姿态 | ✅ 完成 |
| `~/cmd_antennas` | SDK | std_msgs/Float64MultiArray | 天线位置 [右, 左] (弧度) | ✅ 完成 |
| `~/cmd_body_yaw` | SDK | std_msgs/Float64MultiArray | 身体偏航角 (弧度) | ✅ 完成 |
| `~/cmd_goto` | SDK | std_msgs/Float64MultiArray | 平滑运动 [duration, method_id, ...] | ✅ 完成 |
| `~/cmd_look_at_world` | SDK | geometry_msgs/PoseStamped | 看向世界坐标点 (x,y,z) | ✅ 完成 |

### 3.4 Services (已实现 ✅)

| Service | 类型 | 说明 | 状态 |
|---------|------|------|------|
| `~/wake_up` | std_srvs/Trigger | 唤醒机器人 (播放动画和声音) | ✅ 完成 |
| `~/goto_sleep` | std_srvs/Trigger | 睡眠 (移动到安全姿态) | ✅ 完成 |
| `~/enable_motors` | std_srvs/SetBool | 启用/禁用所有电机 | ✅ 完成 |
| `~/enable_gravity_compensation` | std_srvs/SetBool | 启用/禁用重力补偿 | ✅ 完成 |
| `~/start_recording` | std_srvs/Trigger | 开始录制动作 | ✅ 完成 |
| `~/stop_recording` | std_srvs/Trigger | 停止录制并返回数据 | ✅ 完成 |

---

## 4. 音频系统架构

### 4.1 音频设备

| 设备 | ALSA 设备号 | 用途 | 原始接口 |
|-----|------------|------|---------|
| 麦克风 | `hw:1,0` (card 1) | 音频输入 | `reachy.media.audio.start_recording()` |
| 扬声器 | `hw:3,0` (card 3) | 音频输出 | `reachy.media.play_sound()` |

### 4.2 音频处理方式

**当前实现**: 音频功能保持在 SDK 层面，**不通过 ROS2 topics**。

**原因**:
- 音频是事件驱动的，不需要持续流式传输
- 音频设备是独占资源，不适合多订阅者模式
- SDK 提供的 API 更简单直接，延迟更低

**使用方式**:

```python
from reachy_mini import ReachyMini

# 创建 Reachy 实例
reachy = ReachyMini(media_backend='default')

# 播放声音
reachy.media.play_sound('wake_up.wav')

# 录制音频
reachy.media.audio.start_recording()
audio_data = reachy.media.audio.get_audio_sample()
reachy.media.audio.stop_recording()
```

### 4.3 音频 ROS2 化 (开发中 🚧)

| Topic | 状态 | 说明 |
|-------|------|------|
| `~/microphone/audio_raw` | 🚧 待开发 | 原始音频流 (PCM) |
| `~/microphone/audio_compressed` | 🚧 待开发 | 压缩音频流 (Opus/Ogg) |
| `~/speaker/audio` | 🚧 待开发 | 扬声器音频输入 |

**待解决的问题**:
1. 音频流同步问题
2. 编解码格式选择
3. 延迟优化
4. 与现有 SDK API 的兼容性

---

## 5. 摄像头系统对比

### 5.1 两种模式对比

| 特性 | SDK 模式 | USB 直连模式 |
|-----|---------|-------------|
| **启动参数** | `enable_camera:=true` (默认) | `enable_camera:=false` |
| **数据路径** | SDK → Zenoh → ROS2 | /dev/video3 → ROS2 |
| **分辨率** | 1920x1080 | 640x480 (可配置更高) |
| **帧率** | ~1-2 FPS (卡顿) | ~30 FPS (流畅) |
| **延迟** | 低 | 低 |
| **推荐用途** | 实时视觉应用 |

---

## 6. 当前开发状态总览

### 6.1 功能矩阵

| 模块 | 功能 | 实现方式 | 状态 | 备注 |
|-----|------|---------|------|------|
| **电机控制** | 关节状态发布 | SDK 转发 | 🔧 未验证 | 50Hz |
| | 头部姿态控制 | SDK 转发 | 🔧 未验证 | 立即执行 |
| | 天线控制 | SDK 转发 | 🔧 未验证 | |
| | 身体偏航控制 | SDK 转发 | 🔧 未验证 | |
| | 平滑运动 (goto) | SDK 转发 | 🔧 未验证 | 4种插值方法 |
| | 电机启用/禁用 | SDK 转发 | 🔧 未验证 | |
| | 重力补偿 | SDK 转发 | 🔧 未验证 | |
| **摄像头** | JPEG 图像 (USB) | 直接 USB | 🔧 未验证 | /dev/video* |
| | 相机标定 | 直接 USB | 🔧 未验证 | 需测试 |
| | 摄像头参数控制 | 直接 USB | 🚧 待开发 | 曝光/白平衡 |
| **音频** | ALSA 直读写 | 直接 ALSA | 🚧 待开发 | 麦克风/扬声器 |
| **行为** | wake_up | SDK 转发 | 🔧 未验证 | |
| | goto_sleep | SDK 转发 | 🔧 未验证 | |
| | 录制/回放 | SDK 转发 | 🔧 未验证 | |

### 6.2 开发优先级

| 优先级 | 功能 | 预计工作量 | 说明 |
|-------|------|-----------|------|
| P0 | 验证基础功能 | 小 | 验证电机控制基础功能 |
| P1 | USB 摄像头 | 中 | 读取 /dev/video*，发布到 ROS2 |
| P2 | 摄像头参数控制 | 中 | 曝光、白平衡、增益等 |
| P3 | 麦克风音频流 | 中 | ALSA 读取，发布到 ROS2 |
| P4 | 扬声器音频流 | 中 | 从 ROS2 订阅，ALSA 播放 |

---

## 7. 使用指南

### 7.1 查找外设设备

```bash
# 查找摄像头
v4l2-ctl --list-devices
v4l2-ctl --device=/dev/video3 --list-formats-ext
ffplay /dev/video3

# 查找音频设备
aplay -l    # 播放
arecord -l  # 录音
speaker-test -D hw:3,0
```

### 7.2 启动

```bash
ros2 launch reachy_mini_ros2 reachy_mini.launch.py
```

### 7.3 查看 Topics

```bash
ros2 topic list
ros2 topic hz ~/camera/image_raw/compressed
ros2 topic echo ~/joint_states
```

---

## 8. 故障排除

### 8.1 摄像头问题

**问题**: 找不到摄像头
```bash
# 检查设备
ls -la /dev/video*

# 检查摄像头详细信息
v4l2-ctl --device=/dev/video3 --all
```

**问题**: 帧率低
- 确保使用 `enable_camera:=false` 启动 USB 直连模式

### 8.2 音频问题

**问题**: 无法播放声音
```bash
# 检查音频设备
aplay -l

# 测试播放
speaker-test -D hw:3,0 -c 1 -t wav
```

**问题**: 无法录音
```bash
# 检查录音设备
arecord -l

# 测试录音
arecord -D hw:1,0 -f cd -d 5 test.wav
```

---

## 9. 附录

### 9.1 相机参数

Reachy Mini 摄像头支持以下格式:

| 格式 | 分辨率 | 帧率 |
|-----|--------|------|
| MJPEG | 3840x2592 | 30 fps |
| MJPEG | 1920x1080 | 60 fps |
| MJPEG | 3840x2160 | 30 fps |
| MJPEG | 3264x2448 | 30 fps |
| YUYV | 3840x2592 | 1 fps |
| YUYV | 1920x1080 | 5 fps |

### 9.2 关节名称

```python
joint_names = [
    'body_rotation',    # 身体旋转
    'stewart_1',        # Stewart 平台关节 1-6
    'stewart_2',
    'stewart_3',
    'stewart_4',
    'stewart_5',
    'stewart_6',
    'right_antenna',    # 右天线
    'left_antenna',     # 左天线
]
```

### 9.3 TF 坐标系

```
base_link (根坐标系)
    └── camera_link
            └── camera_optical_frame
```
