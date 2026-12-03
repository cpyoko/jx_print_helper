#!/bin/bash
# 打印助手（桌面版）- 启动脚本 (macOS / Linux)
set -e
cd "$(dirname "$0")"

# 选择可用的 Python 命令
PYTHON=python3
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python

# 首次运行：创建虚拟环境
if [ ! -d ".venv" ]; then
    echo "==> 首次运行，创建虚拟环境..."
    "$PYTHON" -m venv .venv
fi

# 激活虚拟环境
source .venv/bin/activate

# 依赖缺失时安装
if ! python -c "import PySide6" >/dev/null 2>&1; then
    echo "==> 安装依赖..."
    pip install -r requirements.txt
fi

# 启动应用
echo "==> 启动应用..."
python main.py
