#!/bin/bash
# 清理所有多余文件，只保留核心功能

echo "🧹 清理多余文件"
echo "================"
echo ""

echo "将删除以下文件和目录："
echo ""
echo "📦 打包相关："
echo "  - setup.py, *.spec"
echo "  - build_*.sh"
echo "  - pyinstaller_hooks/"
echo "  - build/, dist/"
echo ""
echo "🧪 测试文件："
echo "  - test_*.py"
echo "  - debug_*.py"
echo ""
echo "📚 多余文档："
echo "  - 除了 README.txt 外的所有 .md 文件"
echo "  - 多余的 .txt 文件"
echo ""
echo "🔧 多余脚本："
echo "  - 除了 START.command 和 install_uv.sh 外的所有脚本"
echo ""
echo "📝 日志文件："
echo "  - *.log"
echo ""

read -p "确认删除? (y/N) " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    echo "取消"
    exit 0
fi

echo ""
echo "开始清理..."

# 删除打包相关
rm -f setup.py *.spec
rm -f build_*.sh fix_permissions.sh diagnose.sh
rm -rf pyinstaller_hooks/ build/ dist/

# 删除测试文件
rm -f test_*.py debug_*.py test_*.spec

# 删除旧的启动脚本
rm -f run.sh start.sh simple_start.sh install.sh install_simple.sh install_py314.sh
rm -f debug_main.sh 启动语音输入.command

# 删除多余文档（保留核心的）
rm -f README.md QUICKSTART.md FEATURES.md CHANGELOG.md AGENTS.md TEST.md
rm -f START_HERE.md START_HERE_UV.md README_SIMPLE.md
rm -f QUICKSTART_SIMPLE.txt QUICKSTART_UV.txt
rm -f "Python版本问题.md" "调试启动问题.md" "使用UV开始.md" "解决方案.txt"

# 删除多余依赖文件
rm -f requirements.txt requirements_py314.txt

# 删除日志
rm -f *.log

# 删除 .venv_py311（如果存在，因为我们用 .venv）
if [ -d ".venv_py311" ] && [ -d ".venv" ]; then
    echo "删除旧的 .venv_py311（已有 .venv）"
    rm -rf .venv_py311
fi

# 删除 docs 目录（如果存在）
rm -rf docs/

echo ""
echo "✅ 清理完成！"
echo ""
echo "保留的文件："
echo "  核心代码: main.py, stt_engine_simple.py, audio_recorder.py"
echo "           clipboard_manager.py, hotkey_manager.py"
echo "           floating_window.py, model_manager.py"
echo "  配置文件: config_simple.yaml"
echo "  启动脚本: START.command"
echo "  安装脚本: install_uv.sh"
echo "  依赖列表: requirements_simple.txt"
echo "  虚拟环境: .venv/"
echo "  说明文档: README.txt"
echo ""
