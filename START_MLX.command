#!/bin/bash
# 启动 MLX 超快版本（Apple Silicon GPU 加速）

cd "$(dirname "$0")"

echo "⚡ 启动 MLX 超快版本"
echo "Apple Silicon GPU 加速"
echo ""

source .venv/bin/activate
python3 main_mlx.py
