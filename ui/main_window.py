"""主窗口：左侧固定导航栏 + 顶栏 + QStackedWidget 页面路由。

对应设计稿「暖纸白」：232px 侧栏（品牌 / 工作台分组 / 三项导航 / 服务状态卡）
与 64px 顶栏（面包屑 / 设置）。服务状态只在侧栏底部展示一处，避免重复。
页面逻辑与信号保持不变。
"""
import sys

from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

import ui.icons as icons
from ui.pages.inventory_page import InventoryPage
from ui.pages.layout_page import LayoutPage
from ui.pages.parse_page import ParsePage
from ui.settings_dialog import DEFAULT_SETTINGS_PASSWORD, SettingsDialog
from ui.styles import PALETTE
from ui.widgets.window_controls import WindowControls
from ui.window_chrome import DragSurface, handle_win_native_event

NAV_ICONS = ('doc', 'grid', 'box')  # 与设计稿导航图标一致
# macOS 隐藏式标题栏，顶部留出红绿灯区域；Windows 无边框窗口没有系统标题栏，
# 用常规留白（窗口按钮自绘在顶栏右侧）
SIDEBAR_TOP_PAD = 44 if sys.platform == 'darwin' else 14


class PasswordDialog(QDialog):
    """设置弹窗密码门：密码正确才放行打开设置。"""

    def __init__(self, cfg, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle('输入密码')
        self.setFixedSize(320, 150)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)
        label = QLabel('请输入设置密码')
        label.setObjectName('dialogFieldLabel')
        self.edit = QLineEdit()
        self.edit.setEchoMode(QLineEdit.Password)
        self.error = QLabel('')
        self.error.setObjectName('dialogCardLabel')
        self.error.setStyleSheet('color: #BA3F34;')
        self.error.setVisible(False)
        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        cancel_btn = QPushButton('取消')
        ok_btn = QPushButton('确定')
        ok_btn.setObjectName('primary')
        cancel_btn.clicked.connect(self.reject)
        ok_btn.clicked.connect(self._verify)
        self.edit.returnPressed.connect(self._verify)
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(ok_btn)
        layout.addWidget(label)
        layout.addWidget(self.edit)
        layout.addWidget(self.error)
        layout.addLayout(btn_row)

    def _verify(self):
        pwd = self.cfg.get('settings_password', DEFAULT_SETTINGS_PASSWORD)
        if self.edit.text() == pwd:
            self.accept()
        else:
            self.error.setText('密码错误，请重试')
            self.error.setVisible(True)
            self.edit.selectAll()
            self.edit.setFocus()


class MainWindow(QMainWindow):
    """顶层窗口，负责侧栏导航、面包屑同步与全局设置入口。"""

    PAGE_TITLES = ('拣货解析', '排版工具', '库存管理')

    def __init__(self, context, parent=None):
        super().__init__(parent)
        self.context = context
        self.setWindowTitle('智能拣货')
        self.resize(1440, 900)
        if sys.platform == 'win32':
            # Windows 无边框：去掉白底系统标题栏，窗口按钮自绘在顶栏右侧
            self.setWindowFlag(Qt.FramelessWindowHint, True)
        self.window_controls = None
        self._build_ui()
        self._connect()

    def _build_ui(self):
        central = QWidget()
        central.setObjectName('root')
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())

        main = QWidget()
        main.setObjectName('mainArea')
        main_layout = QVBoxLayout(main)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        self.topbar = self._build_topbar()
        main_layout.addWidget(self.topbar)

        self.stack = QStackedWidget()
        self.parse_page = ParsePage(self.context)
        self.layout_page = LayoutPage(self.context)
        self.inventory_page = InventoryPage(self.context)
        self.stack.addWidget(self.parse_page)       # index 0
        self.stack.addWidget(self.layout_page)      # index 1
        self.stack.addWidget(self.inventory_page)   # index 2
        main_layout.addWidget(self.stack, 1)
        root.addWidget(main, 1)

    # ================= 左侧栏 =================
    def _build_sidebar(self):
        sidebar = DragSurface()  # 背景可拖动窗口
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(232)
        layout = QVBoxLayout(sidebar)
        # 顶部加大留白避开系统红绿灯（隐藏式标题栏后内容顶到窗口上沿）
        layout.setContentsMargins(20, SIDEBAR_TOP_PAD, 20, 20)
        layout.setSpacing(8)

        # 品牌区：仅名称，导航结构自解释
        brand = QWidget()
        brand_layout = QHBoxLayout(brand)
        brand_layout.setContentsMargins(0, 0, 0, 16)
        brand_layout.setSpacing(11)
        mark = QLabel('✓')
        mark.setObjectName('brandMark')
        name = QLabel('智能拣货')
        name.setObjectName('brandName')
        brand_layout.addWidget(mark)
        brand_layout.addWidget(name)
        brand_layout.addStretch(1)
        layout.addWidget(brand)

        divider = QWidget()
        divider.setObjectName('hDivider')
        divider.setFixedHeight(1)
        layout.addWidget(divider)

        # 三项导航（排版工具补齐为独立入口，仍可通过页面内信号跳转）
        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons = []
        for index, title in enumerate(self.PAGE_TITLES):
            btn = QPushButton(title)
            btn.setObjectName('navBtn')
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setIcon(icons.icon(NAV_ICONS[index], '#7A7266'))
            btn.setIconSize(QSize(15, 15))
            self.nav_group.addButton(btn, index)
            btn.clicked.connect(lambda checked=False, i=index: self._on_nav_clicked(i))
            layout.addWidget(btn)
            self.nav_buttons.append(btn)
        self.nav_buttons[0].setChecked(True)
        self._sync_nav_icons(0)

        layout.addStretch(1)

        # 底部服务状态卡：状态本就一目了然，不再附加版本说明
        status_card = QWidget()
        status_card.setObjectName('statusCard')
        card_layout = QVBoxLayout(status_card)
        card_layout.setContentsMargins(12, 12, 12, 12)
        card_layout.setSpacing(6)
        status_row = QWidget()
        row_layout = QHBoxLayout(status_row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)
        dot = QLabel()
        dot.setObjectName('statusDot')
        status_text = QLabel('API 服务正常')
        status_text.setObjectName('statusCardTitle')
        row_layout.addWidget(dot)
        row_layout.addWidget(status_text)
        row_layout.addStretch(1)
        card_layout.addWidget(status_row)
        layout.addWidget(status_card)
        return sidebar

    # ================= 顶栏 =================
    def _build_topbar(self):
        topbar = DragSurface()  # 背景可拖动窗口
        topbar.setObjectName('topbar')
        topbar.setFixedHeight(64)
        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(24, 0, 24, 0)
        layout.setSpacing(16)

        # 顶栏左侧只显示当前页面名，避免与侧栏导航重复「工作台」
        crumb = QWidget()
        crumb_layout = QHBoxLayout(crumb)
        crumb_layout.setContentsMargins(0, 0, 0, 0)
        crumb_layout.setSpacing(8)
        self.breadcrumb_current = QLabel(self.PAGE_TITLES[0])
        self.breadcrumb_current.setObjectName('breadcrumbCurrent')
        crumb_layout.addWidget(self.breadcrumb_current)
        layout.addWidget(crumb)
        layout.addStretch(1)

        # 顶栏右侧只保留全局操作入口；服务/连接状态统一由侧栏底部状态卡展示
        self.settings_btn = QPushButton(' 设置')
        self.settings_btn.setObjectName('headerBtn')
        self.settings_btn.setIcon(icons.icon('gear', '#7A7266'))
        self.settings_btn.setIconSize(QSize(13, 13))
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.clicked.connect(self.open_settings)
        layout.addWidget(self.settings_btn)

        # Windows 无边框窗口：窗口按钮（最小化/最大化/关闭）贴在设置右侧
        if sys.platform == 'win32':
            self.window_controls = WindowControls()
            self.window_controls.min_btn.clicked.connect(self.showMinimized)
            self.window_controls.max_btn.clicked.connect(self._toggle_maximized)
            self.window_controls.close_btn.clicked.connect(self.close)
            layout.addWidget(self.window_controls)
        return topbar

    # ================= 路由 =================
    def _connect(self):
        self.context.navigate_to_layout.connect(self.show_layout_page)
        self.context.navigate_to_parse.connect(self.show_parse_page)
        self.context.navigate_to_inventory.connect(self.show_inventory_page)
        self.stack.currentChanged.connect(self._sync_nav)

    def _on_nav_clicked(self, index):
        self.stack.setCurrentIndex(index)

    def show_parse_page(self):
        self.stack.setCurrentWidget(self.parse_page)

    def show_layout_page(self, sku=''):
        if sku:
            self.layout_page.set_sku(sku)
        self.stack.setCurrentWidget(self.layout_page)

    def show_inventory_page(self):
        self.stack.setCurrentWidget(self.inventory_page)

    def _sync_nav(self, index):
        """三项导航与面包屑跟随当前页面。"""
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)
        self._sync_nav_icons(index)
        if 0 <= index < len(self.PAGE_TITLES):
            self.breadcrumb_current.setText(self.PAGE_TITLES[index])

    def _sync_nav_icons(self, index):
        """选中项图标用琥珀色，未选中用灰色（与设计稿一致）。"""
        for i, btn in enumerate(self.nav_buttons):
            color = PALETTE['accent'] if i == index else '#7A7266'
            btn.setIcon(icons.icon(NAV_ICONS[i], color))

    # ================= 无边框窗口（Windows） =================
    def _toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange \
                and self.window_controls is not None:
            self.window_controls.set_maximized(self.isMaximized())
        super().changeEvent(event)

    def nativeEvent(self, eventType, message):
        # 顶栏空白区交给系统当「标题栏」：拖动、双击最大化/还原、右键菜单
        # 都由 Windows 原生处理；四边热区则交给系统做边缘缩放。
        if sys.platform == 'win32' and eventType == b'windows_generic_MSG':
            exclusions = [self.settings_btn]
            if self.window_controls is not None:
                exclusions.append(self.window_controls)
            result = handle_win_native_event(
                self, int(message), self.topbar, exclusions)
            if result is not None:
                return True, result
        return super().nativeEvent(eventType, message)

    def open_settings(self):
        """打开设置前先过密码门。"""
        gate = PasswordDialog(self.context.config_manager, self)
        if gate.exec() != QDialog.Accepted:
            return
        dlg = SettingsDialog(self.context, self)
        dlg.exec()
