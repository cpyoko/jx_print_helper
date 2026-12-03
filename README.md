# 打印助手（桌面版）

一个用于解析 PDF/Excel 订单、图片排版生成 PDF 并批量打印的桌面应用，基于 **PySide6**（Qt for Python）。

## 功能特性

- 📄 PDF 订单解析（GLM OCR 提取 SKU 汇总）
- 📊 Excel 订单解析（TikTok 格式，按货号汇总）
- 🖼️ 图片排版工具（正方形 / A6 / A7，实时 A4 预览，生成可打印 PDF）
- 🖨️ 批量打印（QPrinter 原生打印，跨平台）
- ⚙️ 配置面板（API Key / 路径 / 打印机）

## 环境要求

- Python 3.9 及以上

## 快速开始

### macOS / Linux

```bash
./start.sh
```

首次运行会自动创建虚拟环境并安装依赖。

### Windows

双击运行 `start.bat`，或在命令行执行：

```cmd
start.bat
```

### 手动启动

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate.bat
pip install -r requirements.txt
python main.py
```

## 打包发布

```bash
./build.sh          # macOS / Linux
build.bat           # Windows
```

采用 PyInstaller **onedir 目录模式**（运行时直接加载本地文件，不做自解压，启动快）：

- macOS 产物：`dist/打印助手.app`（双击即可运行）
- Windows 产物：`dist/print_helper/打印助手.exe`
- 已剔除未使用的 Qt 模块（WebEngine / Quick / 3D / Multimedia 等），并关闭 UPX 压缩（解压代价会拖慢启动）

打包配置见 `print_helper.spec`；用户数据（config.json、blank.pdf 等）不随程序打包，存放在系统应用数据目录。

## 首次配置

启动后点击右上角「设置」，填写：

| 配置项 | 说明 |
|--------|------|
| API Key | GLM API 密钥（用于 PDF 解析） |
| API URL | GLM 接口地址（默认已填） |
| SumatraPDF 路径 | 保留字段（当前打印用 QPrinter，无需配置） |
| blank.pdf 路径 | 分组打印空白页路径（自动生成） |
| 输出目录 | 生成的 PDF 输出目录 |

## 项目结构

```
mockup-desk-verion/
├── main.py                  # 应用入口
├── config.json              # 配置文件
├── requirements.txt         # 依赖
├── start.sh                 # macOS/Linux 启动脚本
├── start.bat                # Windows 启动脚本
├── core/                    # 纯 Python 业务逻辑（不依赖 Qt）
│   ├── config.py            # 配置管理
│   ├── ocr.py               # GLM OCR 解析
│   ├── summary.py           # SKU 汇总 / Excel 解析
│   └── layout.py            # 排版计算 / PDF 生成 / 空白页
├── ui/                      # Qt 界面层
│   ├── main_window.py       # 主窗口 + 页面路由
│   ├── app_context.py       # 共享状态 + 信号
│   ├── styles.py            # 全局样式
│   ├── pages/               # 页面（解析页 / 排版页）
│   ├── widgets/             # 可复用组件（上传框 / 表格 / 卡片 / 打印对话框）
│   └── settings_dialog.py   # 配置面板
└── static/                  # 生成的 PDF 输出目录
```

## 使用流程

1. **解析订单**：上传 PDF（GLM OCR）或 Excel（TikTok），得到 SKU 汇总表。
2. **排版**：点击某货号的「排版」进入排版工具，上传 PNG，设置规格后生成 PDF。
3. **打印**：回到解析页，该货号会显示 PDF 预览；点击「打印」，选择分组和打印机后开始打印。
