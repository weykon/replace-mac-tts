#!/bin/bash
# MLX 粵語優化版本啟動腳本
# 使用 language='yue' 嘗試輸出粵語原文

cd "$(dirname "$0")"

echo "⚡🇭🇰 啟動 MLX 粵語優化版本..."
echo ""

source .venv/bin/activate
python3 main_mlx_cantonese.py
