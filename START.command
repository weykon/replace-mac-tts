#!/bin/bash
# 最简单的启动脚本 - 双击运行

cd "$(dirname "$0")"

echo "🎤 启动语音输入"
echo ""

# 激活虚拟环境
source .venv/bin/activate

# 设置环境变量
export CONFIG_FILE="config_simple.yaml"
export USE_SIMPLE="1"

# 启动
python3 main.py
