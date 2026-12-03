# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置（onedir 目录模式，启动快）。

使用方式：
    ./build.sh     # macOS / Linux
    build.bat      # Windows

启动快的关键：
- onedir 模式：运行时直接加载本地文件，不做自解压（onefile 每次启动要先
  解包到临时目录，PySide6 应用会慢数秒）
- 按需收集 Qt 子模块：项目只用 QtCore/QtGui/QtWidgets/QtPdf/QtPrintSupport，
  剔除 WebEngine、Quick、3D、Multimedia 等无用大模块
- 关闭 UPX：压缩省的体积会在每次启动时付出解压代价，且破坏 macOS 签名

用户数据（config.json、blank.pdf、排版 PDF）存放在系统标准应用数据目录，
不随程序打包（见 core/config.py）。
"""
import sys

IS_WIN = sys.platform == 'win32'

hiddenimports = [
    'PySide6.QtCore',
    'PySide6.QtGui',
    'PySide6.QtWidgets',
    'PySide6.QtPdf',
    'PySide6.QtPrintSupport',
]

# 项目未使用的大型 Qt 子模块：不打包，减小体积、加快启动
excludes = [
    # Web 全家桶（最大头，约数百 MB）
    'PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets',
    'PySide6.QtWebEngineQuick', 'PySide6.QtWebChannel', 'PySide6.QtWebSockets',
    # QML / Quick / 3D
    'PySide6.QtQuick', 'PySide6.QtQuickWidgets', 'PySide6.QtQuick3D',
    'PySide6.QtQml', 'PySide6.Qt3DAnimation', 'PySide6.Qt3DCore',
    'PySide6.Qt3DExtras', 'PySide6.Qt3DInput', 'PySide6.Qt3DLogic',
    'PySide6.Qt3DRender',
    # 多媒体 / 图表 / 可视化
    'PySide6.QtMultimedia', 'PySide6.QtMultimediaWidgets',
    'PySide6.QtSpatialAudio', 'PySide6.QtCharts',
    'PySide6.QtDataVisualization', 'PySide6.QtGraphs',
    # 硬件 / 通信 / 其他桌面应用用不到的
    'PySide6.QtBluetooth', 'PySide6.QtNfc', 'PySide6.QtPositioning',
    'PySide6.QtLocation', 'PySide6.QtSensors', 'PySide6.QtSerialPort',
    'PySide6.QtSerialBus', 'PySide6.QtRemoteObjects', 'PySide6.QtScxml',
    'PySide6.QtStateMachine', 'PySide6.QtSql', 'PySide6.QtTest',
    'PySide6.QtDesigner', 'PySide6.QtHelp', 'PySide6.QtUiTools',
    'PySide6.QtOpenGL', 'PySide6.QtOpenGLWidgets', 'PySide6.QtXml',
    'PySide6.QtAxContainer',
    'tkinter',
]

datas = []
if IS_WIN:
    # 随软件分发的 SumatraPDF（Windows 打印后端，运行时经 sys._MEIPASS 解析）
    datas += [('assets/SumatraPDF.exe', 'assets')]

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
)

pyz = PYZ(a.pure)

# onedir：EXE 不内嵌二进制（exclude_binaries=True），由 COLLECT 落盘
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='打印助手',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,           # UPX 拖慢启动且破坏 macOS 签名，禁用
    console=False,       # GUI 程序，不显示控制台
    icon='assets/app.ico' if IS_WIN else None,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='print_helper',
)

# macOS 生成 .app（自动把 app.png 转成 icns 图标）
if not IS_WIN:
    app = BUNDLE(
        coll,
        name='打印助手.app',
        icon='assets/app.png',
        info_plist={
            'CFBundleDisplayName': '打印助手',
            'NSHighResolutionCapable': True,
        },
    )
