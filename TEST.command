#!/bin/bash
# 测试 rumps 是否工作

cd "$(dirname "$0")"

echo "测试 rumps..."
echo ""

source .venv/bin/activate
python3 test_simple.py
