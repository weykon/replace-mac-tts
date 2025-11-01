#!/bin/bash
# 启动超简单版本

cd "$(dirname "$0")"

echo "🎤 启动超简单版本"
echo ""

source .venv/bin/activate
python3 main_minimal.py
