"""配置面板：读写 config.json 的路径与排版设置（设计稿「设置」弹窗布局）。"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import ui.icons as icons
from ui.styles import mono_font_family

# 打开设置弹窗的默认密码（可在 config.json 中改 settings_password）
DEFAULT_SETTINGS_PASSWORD = 'Hajimi@321'


class SettingsDialog(QDialog):
    def __init__(self, context, parent=None):
        super().__init__(parent)
        self.context = context
        self.cfg = context.config_manager
        self.setWindowTitle('设置')
        self.resize(520, 420)
        self._build_ui()
        self._load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        # 标题行：标题 + 右上角圆形 ✕（设计稿）
        title_row = QHBoxLayout()
        title = QLabel('设置')
        title.setObjectName('dialogTitle')
        close_btn = QPushButton()
        close_btn.setObjectName('iconBtn')
        close_btn.setIcon(icons.icon('close', '#7A7266', 16))
        close_btn.setIconSize(QSize(14, 14))
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.clicked.connect(self.reject)
        title_row.addWidget(title)
        title_row.addStretch(1)
        title_row.addWidget(close_btn)
        root.addLayout(title_row)

        # SumatraPDF 路径（标签在上方，字段自解释）
        root.addWidget(self._field_label('SumatraPDF 路径'))
        self.sumatra_path = self._mono_edit()
        root.addWidget(self._path_row(self.sumatra_path, 'exe'))
        root.addSpacing(4)

        # 输出目录
        root.addWidget(self._field_label('输出目录'))
        self.static_folder = self._mono_edit()
        root.addWidget(self._path_row(self.static_folder, 'dir'))
        root.addSpacing(4)

        # 排版设置：A6/A7 规格显示开关（复选框文案已说明作用）
        root.addWidget(self._field_label('排版设置'))
        self.show_a6 = QCheckBox('显示 A6纵向 图片规格')
        self.show_a7 = QCheckBox('显示 A7纵向 图片规格')
        for sw in (self.show_a6, self.show_a7):
            sw.setObjectName('switch')
            sw.setCursor(Qt.PointingHandCursor)
            root.addWidget(sw)

        root.addStretch(1)

        # 底部按钮（右对齐：取消 / 保存）
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch()
        self.cancel_btn = QPushButton('取消')
        self.cancel_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn = QPushButton('保存')
        self.save_btn.setObjectName('primary')
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        self.save_btn.clicked.connect(self._save)
        btn_row.addWidget(self.cancel_btn)
        btn_row.addWidget(self.save_btn)
        root.addLayout(btn_row)

    def _field_label(self, text):
        label = QLabel(text)
        label.setObjectName('dialogFieldLabel')
        return label

    def _mono_edit(self):
        """路径输入框：等宽字体（设计稿路径使用等宽）。"""
        edit = QLineEdit()
        font = QFont(mono_font_family())
        font.setStyleHint(QFont.TypeWriter)
        font.setPointSize(10)
        edit.setFont(font)
        return edit

    def _path_row(self, edit: QLineEdit, kind: str) -> QWidget:
        """构建「输入框 + 浏览」行。"""
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        browse_btn = QPushButton('浏览')
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.clicked.connect(lambda: self._browse(edit, kind))
        layout.addWidget(edit, 1)
        layout.addWidget(browse_btn)
        return box

    def _browse(self, edit: QLineEdit, kind: str):
        if kind == 'dir':
            path = QFileDialog.getExistingDirectory(self, '选择输出目录')
        else:
            path, _ = QFileDialog.getOpenFileName(self, '选择文件', '', '可执行文件 (*.exe)')
        if path:
            edit.setText(path)

    def _load(self):
        self.sumatra_path.setText(self.cfg.get('sumatra_path', ''))
        self.static_folder.setText(self.cfg.get('static_folder', ''))
        self.show_a6.setChecked(bool(self.cfg.get('show_a6_spec', False)))
        self.show_a7.setChecked(bool(self.cfg.get('show_a7_spec', False)))

    def _save(self):
        self.cfg.set('sumatra_path', self.sumatra_path.text().strip())
        self.cfg.set('static_folder', self.static_folder.text().strip())
        self.cfg.set('show_a6_spec', self.show_a6.isChecked())
        self.cfg.set('show_a7_spec', self.show_a7.isChecked())
        self.cfg.save()
        self.context.config_changed.emit()
        QMessageBox.information(self, '保存成功', '配置已保存')
        self.accept()
