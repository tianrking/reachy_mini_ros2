# 安装和环境配置说明

## 🔧 SDK 安装的两种方式

### 为什么需要两次安装？

Reachy Mini 项目采用了**两层架构**：

```
┌─────────────────────────────┐
│  机器人端 (Daemon)           │  ← 使用 uv（独立 Python 环境）
│  - reachy-mini-daemon       │
│  - 硬件控制                  │
└──────────┬──────────────────┘
           │ Zenoh
┌──────────▼──────────────────┐
│  ROS2 环境 (Bridge)          │  ← 使用 pip（ROS2 Python 环境）
│  - reachy_mini_ros2         │
│  - 导入 SDK 连接 daemon      │
└─────────────────────────────┘
```

### 方案 1: 机器人端安装（使用 uv）

**适用场景**: 运行 daemon 的机器（通常是机器人本身）

```bash
# 1. 安装 uv（如果还没装）
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env

# 2. 克隆 SDK（用于开发或本地运行）
git clone https://github.com/pollen-robotics/reachy_mini.git
cd reachy_mini

# 3. 使用 uv 安装（不要用 -e）
uv pip install .

# 4. 运行 daemon
uv run reachy-mini-daemon
```

**优点**:
- ✅ 独立的 Python 环境，不污染系统
- ✅ 官方推荐的方式
- ✅ 依赖管理更清晰

**注意**: 不要使用 `uv pip install -e .`，因为项目使用 `pyproject.toml`，不支持编辑模式

### 方案 2: ROS2 环境安装（使用 pip）

**适用场景**: 运行 ROS2 bridge 的机器（必须！）

```bash
# 1. 先 source ROS2 环境（关键！）
source /opt/ros/${ROS_DISTRO}/setup.bash

# 2. 从 PyPI 安装（推荐，最简单）
pip install reachy-mini

# 或从源码安装（如果需要最新代码）
# git clone https://github.com/pollen-robotics/reachy_mini.git
# cd reachy_mini
# pip install .

# 3. 验证
python3 -c "import reachy_mini; print('SDK in ROS2 environment: OK')"
```

**为什么必须用 pip？**
- ROS2 使用系统 Python 环境
- `reachy_mini_ros2` 需要导入 `reachy_mini` SDK
- uv 创建的是隔离环境，ROS2 访问不到

**为什么不用 `-e` 编辑模式？**
- 项目使用 `pyproject.toml` + `hatchling` 构建系统
- 不支持 PEP 660 的 `build_editable` hook
- 应该用 `pip install .` 或 `pip install reachy-mini`

## 📋 完整安装检查清单

### 机器人端/Daemon 机器

- [ ] 安装 uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`
- [ ] 克隆 SDK: `git clone https://github.com/pollen-robotics/reachy_mini.git`
- [ ] 安装 SDK: `uv pip install -e .`
- [ ] 测试 daemon: `uv run reachy-mini-daemon --sim`

### ROS2 环境机器

- [ ] 安装 ROS2: `sudo apt install ros-${ROS_DISTRO}-desktop`
- [ ] Source ROS2: `source /opt/ros/${ROS_DISTRO}/setup.bash`
- [ ] 克隆 SDK: `git clone https://github.com/pollen-robotics/reachy_mini.git`
- [ ] 安装 SDK: `pip install -e .`（在 source ROS2 后）
- [ ] 克隆本项目: `git clone https://github.com/your/reachy_mini_ros2.git`
- [ ] 安装 ROS2 依赖: `sudo apt install ros-${ROS_DISTRO}-cv-bridge ...`
- [ ] 编译: `colcon build --packages-select reachy_mini_ros2`
- [ ] Source 工作空间: `source install/setup.bash`

## ⚠️ 常见错误

### 错误 1: "ModuleNotFoundError: No module named 'reachy_mini'"

**原因**: SDK 未安装到 ROS2 环境

**解决**:
```bash
# 确保先 source ROS2
source /opt/ros/${ROS_DISTRO}/setup.bash

# 然后安装 SDK
cd reachy_mini
pip install -e .
```

### 错误 2: 使用 uv 安装后 ROS2 找不到 SDK

**原因**: uv 创建的是隔离环境，ROS2 访问不到

**解决**: 在 ROS2 环境中用 pip 安装
```bash
source /opt/ros/${ROS_DISTRO}/setup.bash
pip install reachy-mini
```

### 错误 3: pip install -e . 报错 "missing 'build_editable' hook"

**原因**: 项目使用 `pyproject.toml`，不支持编辑模式安装

**解决**: 不要用 `-e`，直接安装
```bash
# 错误
pip install -e .

# 正确
pip install .
# 或
pip install reachy-mini
```

### 错误 3: daemon 找不到 reachy_mini 模块

**原因**: 用 pip 安装了，但没用 uv

**解决**: 用 uv 安装或直接用 uv run
```bash
uv pip install -e .
uv run reachy-mini-daemon
```

## 🎯 推荐的项目结构

```
~/projects/
├── reachy_mini/              # Reachy Mini SDK
│   ├── src/
│   ├── pyproject.toml
│   └── ...
│
└── reachy_mini_ros2/         # 本 ROS2 项目
    ├── reachy_mini_ros2/
    ├── scripts/
    ├── launch/
    ├── README.md
    └── ...
```

## 📝 快速安装脚本

### 一键安装（机器人端 + ROS2 环境，同一台机器）

```bash
#!/bin/bash
set -e

echo "=== 安装 Reachy Mini 完整环境 ==="

# 1. 安装 uv
echo "安装 uv..."
curl -LsSf https://astral.sh/uv/install.sh | sh
source $HOME/.cargo/env

# 2. 克隆 SDK
echo "克隆 Reachy Mini SDK..."
git clone https://github.com/pollen-robotics/reachy_mini.git
cd reachy_mini

# 3. uv 安装（用于 daemon）
echo "为 daemon 安装 SDK (uv)..."
uv pip install -e .

# 4. ROS2 环境安装
echo "为 ROS2 安装 SDK (pip)..."
source /opt/ros/${ROS_DISTRO}/setup.bash
pip install -e .

# 5. 克隆 ROS2 项目
echo "克隆 ROS2 包..."
cd ..
git clone https://github.com/your/reachy_mini_ros2.git
cd reachy_mini_ros2

# 6. 安装 ROS2 依赖
echo "安装 ROS2 依赖..."
sudo apt update
sudo apt install -y \
    ros-${ROS_DISTRO}-cv-bridge \
    ros-${ROS_DISTRO}-image-transport \
    python3-opencv

# 7. 编译
echo "编译 ROS2 包..."
colcon build --packages-select reachy_mini_ros2

echo "✅ 安装完成！"
echo ""
echo "启动方法:"
echo "  终端 1: cd reachy_mini && uv run reachy-mini-daemon"
echo "  终端 2: cd reachy_mini_ros2 && source install/setup.bash && ros2 launch ..."
```

## 🔍 验证安装

### 验证 daemon 环境

```bash
cd reachy_mini
uv run python -c "import reachy_mini; print('Daemon environment: OK')"
```

### 验证 ROS2 环境

```bash
source /opt/ros/${ROS_DISTRO}/setup.bash
python3 -c "import reachy_mini; print('ROS2 environment: OK')"
python3 -c "import rclpy; print('ROS2 Python: OK')"
```

### 完整系统测试

```bash
# 终端 1
cd reachy_mini
uv run reachy-mini-daemon --sim

# 终端 2
cd reachy_mini_ros2
source /opt/ros/${ROS_DISTRO}/setup.bash
source install/setup.bash
ros2 launch reachy_mini_ros2 reachy_mini.launch.py

# 终端 3
ros2 topic list
# 应该看到 /reachy_mini_bridge/* 话题
```

## 💡 总结

| 环境 | 安装方式 | 命令 | 用途 |
|------|---------|------|------|
| **机器人端** | uv | `uv pip install -e .` | 运行 daemon |
| **ROS2 环境** | pip | `pip install -e .` | bridge 导入 SDK |

**记住**:
- ✅ Daemon 用 `uv`
- ✅ ROS2 用 `pip`（在 source ROS2 后）
- ✅ 两个可以在同一台机器，只需分别安装
