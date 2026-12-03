"""Windows 无边框窗口的窗口按钮（最小化 / 最大化 / 关闭）。

只在 win32 主窗口顶栏右侧创建（macOS 用系统红绿灯，不需要）。
按钮外观由全局 QSS 按 objectName 定制，最大化图标随窗口状态切换 □ / ❐。
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QHBoxLayout, QPushButton, QWidget

import ui.icons as icons

_BUTTON_SIZE = QSize(30, 26)
_ICON_SIZE = 16
_ICON_COLOR = '#6E6659'


class WindowControls(QWidget):
    """右上角三枚窗口控制按钮，点击行为由 MainWindow 接线。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.min_btn = self._make_button('winMinBtn', 'win_min')
        self.max_btn = self._make_button('winMaxBtn', 'win_max')
        self.close_btn = self._make_button('winCloseBtn', 'win_close')
        layout.addWidget(self.min_btn)
        layout.addWidget(self.max_btn)
        layout.addWidget(self.close_btn)

    def _make_button(self, object_name, icon_name):
        btn = QPushButton(self)
        btn.setObjectName(object_name)
        btn.setFixedSize(_BUTTON_SIZE)
        btn.setIcon(icons.icon(icon_name, _ICON_COLOR, _ICON_SIZE))
        btn.setIconSize(QSize(_ICON_SIZE, _ICON_SIZE))
        btn.setFocusPolicy(Qt.NoFocus)  # 窗口按钮不进 Tab 遍历
        return btn

    def set_maximized(self, maximized):
        """最大化状态变化时替换按钮图标（□ ↔ ❐）。"""
        name = 'win_restore' if maximized else 'win_max'
        self.max_btn.setIcon(icons.icon(name, _ICON_COLOR, _ICON_SIZE))
