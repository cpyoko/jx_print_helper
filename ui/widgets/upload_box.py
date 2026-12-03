"""拖放上传区：点击或拖放选择文件，发出文件路径信号。"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFileDialog, QFrame, QLabel, QVBoxLayout

import ui.icons as icons
from ui.styles import PALETTE


class UploadBox(QFrame):
    file_selected = Signal(str)  # 选中的本地文件路径

    def __init__(self, title: str, subtitle: str, file_filter: str, parent=None):
        super().__init__(parent)
        self.file_filter = file_filter
        self.setObjectName('uploadBox')
        self.setAcceptDrops(True)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignCenter)

        icon_label = QLabel()
        icon_label.setObjectName('uploadIcon')
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setPixmap(
            icons.icon('upload', PALETTE['muted'], 26).pixmap(26, 26))

        title_label = QLabel(title)
        title_label.setObjectName('uploadTitle')
        title_label.setAlignment(Qt.AlignCenter)

        layout.addWidget(icon_label)
        layout.addWidget(title_label)
        # 副标题仅在需要时创建，避免空标签占位
        if subtitle:
            sub_label = QLabel(subtitle)
            sub_label.setObjectName('uploadSubtitle')
            sub_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(sub_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._open_dialog()

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            self._emit(urls[0].toLocalFile())

    def _open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择文件', '', self.file_filter)
        if path:
            self._emit(path)

    def _emit(self, path: str):
        if path:
            self.file_selected.emit(path)
