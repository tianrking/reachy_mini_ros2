#!/bin/bash
# Reachy Mini ROS2 快速启动脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  Reachy Mini ROS2 启动向导${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

# 检查是否在 ROS2 环境中
if [ -z "$ROS_DISTRO" ]; then
    echo -e "${RED}错误: 未检测到 ROS2 环境${NC}"
    echo -e "${YELLOW}请先 source ROS2 环境:${NC}"
    echo -e "  source /opt/ros/<distro>/setup.bash"
    exit 1
fi

echo -e "${GREEN}✓ ROS2 环境: $ROS_DISTRO${NC}"

# 检查 Reachy Mini SDK 是否安装
if ! python3 -c "import reachy_mini" 2>/dev/null; then
    echo -e "${RED}错误: Reachy Mini SDK 未安装${NC}"
    echo -e "${YELLOW}请先安装 SDK:${NC}"
    echo -e "  ${YELLOW}方法 1: 从 PyPI 安装（推荐）${NC}"
    echo -e "  pip install reachy-mini"
    echo -e ""
    echo -e "  ${YELLOW}方法 2: 从源码安装${NC}"
    echo -e "  cd reachy_mini"
    echo -e "  pip install ."
    exit 1
fi

echo -e "${GREEN}✓ Reachy Mini SDK 已安装${NC}"

# 工作空间根目录总是父目录（colcon 工作空间结构）
WORKSPACE_ROOT="$PROJECT_ROOT/.."

# 检查是否已编译
if [ ! -d "$WORKSPACE_ROOT/install" ]; then
    echo -e "${YELLOW}⚠ ROS2 包未编译，正在编译...${NC}"
    cd "$WORKSPACE_ROOT"
    colcon build --packages-select reachy_mini_ros2
    if [ $? -ne 0 ]; then
        echo -e "${RED}编译失败！${NC}"
        exit 1
    fi
    echo -e "${GREEN}✓ 编译成功${NC}"
else
    echo -e "${GREEN}✓ ROS2 包已编译${NC}"
fi

# Source 环境
source "$WORKSPACE_ROOT/install/setup.bash"
echo -e "${GREEN}✓ 已 source ROS2 工作空间${NC}"
echo -e "${GREEN}  路径: $WORKSPACE_ROOT/install${NC}"
echo ""
echo -e "${YELLOW}提示: 在新终端中使用以下命令:${NC}"
echo -e "  source $WORKSPACE_ROOT/install/setup.bash"
echo ""

# 选择启动模式
echo -e "${BLUE}请选择启动模式:${NC}"
echo "  1) 连接到本地 daemon (localhost)"
echo "  2) 连接到网络 daemon (自动发现)"
echo "  3) 启动仿真模式 (需要先启动 daemon --sim)"
echo "  4) 仅启动 bridge (使用默认配置)"
echo ""
read -p "选择 [1-4]: " mode

case $mode in
    1)
        echo -e "${GREEN}启动模式: 本地连接${NC}"
        CONNECTION_MODE="localhost_only"
        ;;
    2)
        echo -e "${GREEN}启动模式: 网络连接${NC}"
        CONNECTION_MODE="network"
        ;;
    3)
        echo -e "${GREEN}启动模式: 仿真${NC}"
        CONNECTION_MODE="localhost_only"
        USE_SIM="true"
        ;;
    4)
        echo -e "${GREEN}启动模式: 默认${NC}"
        CONNECTION_MODE="auto"
        ;;
    *)
        echo -e "${RED}无效选择，使用默认模式${NC}"
        CONNECTION_MODE="auto"
        ;;
esac

echo ""
echo -e "${BLUE}----------------------------------------${NC}"
echo -e "${BLUE}启动配置:${NC}"
echo -e "  连接模式: ${YELLOW}$CONNECTION_MODE${NC}"
[ -n "$USE_SIM" ] && echo -e "  仿真模式: ${YELLOW}是${NC}"
echo -e "${BLUE}----------------------------------------${NC}"
echo ""

# 启动 ROS2 bridge
echo -e "${GREEN}正在启动 Reachy Mini ROS2 Bridge...${NC}"
echo ""

if [ -n "$USE_SIM" ]; then
    ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
        connection_mode:=$CONNECTION_MODE \
        use_sim:=true
else
    ros2 launch reachy_mini_ros2 reachy_mini.launch.py \
        connection_mode:=$CONNECTION_MODE
fi
