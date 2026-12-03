"""应用入口。"""
import sys

from PySide6.QtWidgets import QApplication, QStyleFactory

from core.config import ConfigManager
from ui import styles
from ui.app_context import AppContext
from ui.main_window import MainWindow
from ui.window_chrome import apply_mac_hidden_titlebar, apply_windows_round_corners


def main():
    app = QApplication(sys.argv)
    # Qt 6.7 起 Windows 11 默认启用原生 windows11 样式，该样式对全局 QSS 支持不完整
    # （静态容器背景、滚动区透明、部分文字颜色会失效）。Fusion 对 QSS 全覆盖且跨
    # 平台表现一致，设计稿即在该样式下验收。
    app.setStyle(QStyleFactory.create('Fusion'))
    app.setPalette(styles.build_palette())  # 暖纸白调色板：QSS 未覆盖的原生绘制不露系统灰
    styles.init_fonts()  # 按本机已装字体解析设计稿字体栈（Noto Sans SC / Geist Mono）
    app.setStyleSheet(styles.GLOBAL_QSS)

    config_manager = ConfigManager()
    context = AppContext(config_manager)
    window = MainWindow(context)
    window.show()
    apply_mac_hidden_titlebar(window)  # macOS 隐藏原生标题栏，保留红绿灯
    apply_windows_round_corners(window)  # Windows 无边框窗口：Win11 下补 DWM 圆角

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
