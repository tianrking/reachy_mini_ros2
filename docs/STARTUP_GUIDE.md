# Reachy Mini ROS2 快速启动指南

## 🚀 完整启动流程

### 前提条件检查

```bash
# 1. 确认 ROS2 环境
echo $ROS_DISTRO  # 应该输出 humble/iron/rolling

# 2. 确认 Reachy Mini SDK 已安装
python3 -c "import reachy_mini; print('SDK OK')"

# 3. 确认 ROS2 包已编译
ls /home/w0x7ce/Downloads/reachymini_ros2/install  # 应该看到 reachy_mini_ros2
```

### 方法 1: 使用快速启动脚本 (推荐)

```bash
# 一键启动
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini_ros2
./scripts/start_bridge.sh

# 脚本会自动:
# ✓ 检查 ROS2 环境
# ✓ 检查 SDK 是否安装
# ✓ 检查是否已编译（未编译会自动编译）
# ✓ Source 环境
# ✓ 让你选择连接模式
# ✓ 启动 bridge
```

### 方法 2: 手动启动（完整步骤）

#### 步骤 1: 启动 Daemon

**在机器人端（或同一台机器）：**

```bash
# 方式 A: 使用 uv (推荐)
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini
uv run reachy-mini-daemon

# 方式 B: 如果 SDK 已安装到系统
reachy-mini-daemon

# 方式 C: 仿真模式
uv run reachy-mini-daemon --sim
```

**验证 daemon 已启动：**

```bash
# 应该看到类似输出：
# INFO:     Started server process
# INFO:     Waiting for application startup.
# INFO:     Application startup complete.
```

#### 步骤 2: 启动 ROS2 Bridge

**在 ROS2 环境（可以是同一台机器或远程）：**

```bash
# 2.1 确保 ROS2 环境已 source
source /opt/ros/${ROS_DISTRO}/setup.bash

# 2.2 编译 ROS2 包（首次或修改后）
cd /home/w0x7ce/Downloads/reachymini_ros2
colcon build --packages-select reachy_mini_ros2

# 2.3 Source 工作空间
source install/setup.bash

# 2.4 启动 bridge
ros2 launch reachy_mini_ros2 reachy_mini.launch.py
```

**不同连接模式：**

```bash
# 连接到本地 daemon
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    connection_mode:=localhost_only

# 连接到网络 daemon（自动发现）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    connection_mode:=network

# 仿真模式
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    use_sim:=true \
    connection_mode:=localhost_only

# 禁用摄像头（节省资源）
ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
    enable_camera:=false
```

#### 步骤 3: 验证连接

**新开一个终端：**

```bash
# Source 环境
source /home/w0x7ce/Downloads/reachymini_ros2/install/setup.bash

# 查看所有话题
ros2 topic list

# 应该看到:
# /reachy_mini_bridge/joint_states
# /reachy_mini_bridge/head_pose
# /reachy_mini_bridge/camera/image_raw
# /reachy_mini_bridge/imu
# ...

# 查看关节状态
ros2 topic echo /reachy_mini_bridge/joint_states

# 查看摄像头
ros2 run reachy_mini_ros2 camera_viewer.py
```

## 📦 依赖安装

### 必需依赖

```bash
# === 1. Reachy Mini SDK (ROS2 环境必须安装) ===
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini
pip install -e .

# === 2. ROS2 包依赖 ===
sudo apt install \
    ros-${ROS_DISTRO}-cv-bridge \
    ros-${ROS_DISTRO}-image-transport \
    python3-opencv

# === 3. 可选工具 ===
sudo apt install \
    ros-${ROS_DISTRO}-rqt-image-view \
    ros-${ROS_DISTRO}-image-view
```

### 验证安装

```bash
# 检查 SDK
python3 -c "from reachy_mini import ReachyMini; print('SDK OK')"

# 检查 cv_bridge
python3 -c "from cv_bridge import CvBridge; print('cv_bridge OK')"

# 检查 ROS2 包
ros2 pkg list | grep reachy_mini_ros2
```

## 🎯 常见启动场景

### 场景 1: 本地开发（同一台机器）

```bash
# 终端 1: Daemon
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini
uv run reachy-mini-daemon

# 终端 2: ROS2 Bridge
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini_ros2
./scripts/start_bridge.sh
# 选择: 1) 连接到本地 daemon

# 终端 3: 控制/查看
ros2 topic list
ros2 run reachy_mini_ros2 camera_viewer.py
```

### 场景 2: 机器人 + 远程控制

```bash
# === 在 Reachy Mini 机器人上 ===
reachy-mini-daemon
# 记下机器人的 IP 地址: 192.168.1.100

# === 在远程控制电脑上 ===
# 确保能 ping 通机器人
ping 192.168.1.100

# 启动 bridge
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini_ros2
./scripts/start_bridge.sh
# 选择: 2) 连接到网络 daemon
```

### 场景 3: 纯仿真（无硬件）

```bash
# 终端 1: 仿真 Daemon
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini
uv run reachy-mini-daemon --sim

# 终端 2: ROS2 Bridge
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini_ros2
./scripts/start_bridge.sh
# 选择: 3) 启动仿真模式
```

## 🔧 故障排除

### 问题 1: "未检测到 ROS2 环境"

```bash
# 解决方法
source /opt/ros/${ROS_DISTRO}/setup.bash

# 添加到 ~/.bashrc (永久生效)
echo "source /opt/ros/humble/setup.bash" >> ~/.bashrc
```

### 问题 2: "Reachy Mini SDK 未安装"

```bash
# 在 ROS2 环境中安装 SDK
cd /home/w0x7ce/Downloads/reachymini_ros2/reachy_mini
pip install -e .

# 验证
python3 -c "import reachy_mini"
```

### 问题 3: "Failed to connect to Reachy Mini"

```bash
# 1. 检查 daemon 是否运行
ps aux | grep reachy-mini-daemon

# 2. 检查网络连接（如果是远程）
ping <机器人IP>

# 3. 尝试手动连接测试
python3 << EOF
from reachy_mini import ReachyMini
r = ReachyMini(connection_mode='localhost_only')
print("Connected!")
EOF
```

### 问题 4: "No module named 'cv_bridge'"

```bash
# 安装 cv_bridge
sudo apt install ros-${ROS_DISTRO}-cv-bridge

# 或
pip install cv-bridge
```

## 📊 启动流程图

```
┌──────────────────────────────────────────────────────────┐
│ 1. 准备环境                                               │
├──────────────────────────────────────────────────────────┤
│ • source ROS2 环境                                        │
│ • 安装 Reachy Mini SDK                                    │
│ • 编译 reachy_mini_ros2                                   │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│ 2. 启动 Daemon (机器人端或本地)                           │
├──────────────────────────────────────────────────────────┤
│ $ uv run reachy-mini-daemon [--sim]                      │
│                                                           │
│ 监听: localhost:8000 (默认)                               │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│ 3. 启动 ROS2 Bridge                                       │
├──────────────────────────────────────────────────────────┤
│ $ ./scripts/start_bridge.sh                              │
│ 或                                                        │
│ $ ros2 launch reachy_mini_ros2 reachy_mini.launch.py    │
│                                                           │
│ 连接到 daemon ──► 发布 ROS2 topics                       │
└──────────────────┬───────────────────────────────────────┘
                   │
                   ▼
┌──────────────────────────────────────────────────────────┐
│ 4. 控制和监控                                             │
├──────────────────────────────────────────────────────────┤
│ • ros2 topic list                                         │
│ • ros2 run reachy_mini_ros2 camera_viewer.py             │
│ • ros2 service call /reachy_mini_bridge/wake_up ...     │
│ • 编写自己的 ROS2 节点                                     │
└──────────────────────────────────────────────────────────┘
```

## ✅ 快速检查清单

启动前检查：

- [ ] ROS2 环境已 source (`echo $ROS_DISTRO`)
- [ ] Reachy Mini SDK 已安装 (`python3 -c "import reachy_mini"`)
- [ ] reachy_mini_ros2 已编译 (`ls install/reachy_mini_ros2`)
- [ ] daemon 已启动 (`ps aux | grep daemon`)

启动后检查：

- [ ] ROS2 topics 可见 (`ros2 topic list | grep reachy`)
- [ ] 关节状态正常 (`ros2 topic hz /reachy_mini_bridge/joint_states`)
- [ ] 摄像头有画面 (`ros2 run reachy_mini_ros2 camera_viewer.py`)
- [ ] 服务可调用 (`ros2 service list | grep reachy`)

## 🎉 成功标志

当你看到以下输出，说明一切正常：

```bash
$ ros2 topic list
/reachy_mini_bridge/camera/camera_info
/reachy_mini_bridge/camera/image_raw
/reachy_mini_bridge/camera/image_raw/compressed
/reachy_mini_bridge/head_pose
/reachy_mini_bridge/imu
/reachy_mini_bridge/joint_states
...

$ ros2 topic hz /reachy_mini_bridge/joint_states
average rate: 50.023
        min: 0.019s max: 0.021s std dev: 0.00042s window: 100
```

恭喜！你现在可以通过 ROS2 控制 Reachy Mini 了！🚀
