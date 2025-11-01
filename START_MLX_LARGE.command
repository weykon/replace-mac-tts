#!/bin/bash
# MLX Large-v3 版本啟動腳本
# 最高準確度，速度較慢（10-15秒）

cd "$(dirname "$0")"

echo "🎯 啟動 MLX Large-v3 版本..."
echo ""

source .venv/bin/activate
python3 main_mlx_large.py
