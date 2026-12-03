#!/bin/bash
# 打印助手（桌面版）- 打包脚本 (macOS / Linux)
# 产物：macOS 为 dist/打印助手.app；Linux 为 dist/print_helper/打印助手
set -e
cd "$(dirname "$0")"

# 选择可用的 Python 命令
PYTHON=python3
command -v "$PYTHON" >/dev/null 2>&1 || PYTHON=python

# 复用/创建虚拟环境
if [ ! -d ".venv" ]; then
    echo "==> 创建虚拟环境..."
    "$PYTHON" -m venv .venv
fi
source .venv/bin/activate

# 依赖缺失时安装（运行依赖 + PyInstaller）
if ! python -c "import PySide6, PyInstaller" >/dev/null 2>&1; then
    echo "==> 安装依赖..."
    pip install -r requirements.txt pyinstaller
fi

# 打包（onedir 模式：不做自解压，启动快）
echo "==> 开始打包（首次约需几分钟）..."
pyinstaller print_helper.spec --noconfirm --clean

# 结果提示
echo
if [ "$(uname)" = "Darwin" ]; then
    APP="dist/打印助手.app"
    echo "==> 打包完成: $APP  ($(du -sh "$APP" | cut -f1))"
    echo "    双击运行，或执行: open \"$APP\""
else
    echo "==> 打包完成: dist/print_helper/  ($(du -sh dist/print_helper | cut -f1))"
    echo "    运行: ./dist/print_helper/打印助手"
fi
