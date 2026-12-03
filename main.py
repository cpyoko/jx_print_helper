"""应用入口。"""
import sys

from PySide6.QtWidgets import QApplication

from core.config import ConfigManager
from ui import styles
from ui.app_context import AppContext
from ui.main_window import MainWindow
from ui.window_chrome import apply_mac_hidden_titlebar


def main():
    app = QApplication(sys.argv)
    styles.init_fonts()  # 按本机已装字体解析设计稿字体栈（Noto Sans SC / Geist Mono）
    app.setStyleSheet(styles.GLOBAL_QSS)

    config_manager = ConfigManager()
    context = AppContext(config_manager)
    window = MainWindow(context)
    window.show()
    apply_mac_hidden_titlebar(window)  # macOS 隐藏原生标题栏，保留红绿灯

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
