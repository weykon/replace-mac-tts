#!/bin/bash
# HuggingFace 登录脚本

set -e

echo "🔐 HuggingFace 登录"
echo "===================="
echo ""

source .venv/bin/activate

echo "步骤："
echo "1. 打开浏览器访问: https://huggingface.co/settings/tokens"
echo "2. 点击 'New token'"
echo "3. 选择 'Read' 权限"
echo "4. 复制生成的 token"
echo ""
echo "现在开始登录..."
echo ""

# 使用新的 huggingface-cli
huggingface-cli login

echo ""
echo "✓ 登录完成！"
echo ""
echo "现在可以使用 MLX 版本了:"
echo "  ./START_MLX.command"
echo ""
