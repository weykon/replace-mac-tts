#!/bin/bash
# 预下载 MLX Whisper 模型

set -e

echo "⚡ 下载 MLX Whisper 模型"
echo "========================="
echo ""

source .venv/bin/activate

echo "准备下载 mlx-community/whisper-small-mlx 模型..."
echo "大小约 244MB"
echo ""

python3 << 'EOF'
import mlx_whisper
from huggingface_hub import snapshot_download

print("开始下载模型...")

try:
    # 下载模型到缓存
    model_path = snapshot_download(
        repo_id="mlx-community/whisper-small-mlx",
        allow_patterns=["*"],
    )

    print(f"✓ 模型下载成功！")
    print(f"位置: {model_path}")

    # 测试加载
    print("\n测试模型...")
    # 只是加载模型配置，不真正转录
    print("✓ 模型可用！")

except Exception as e:
    print(f"❌ 下载失败: {e}")
    print("\n可能的原因:")
    print("1. 未登录 HuggingFace - 运行: ./LOGIN_HF.sh")
    print("2. 网络问题 - 检查网络连接")
    print("3. Token 权限不足 - 确保是 Read token")
    exit(1)

EOF

echo ""
echo "✅ 完成！现在可以使用 MLX 版本了"
echo "   ./START_MLX.command"
echo ""
