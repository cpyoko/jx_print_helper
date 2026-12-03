"""卡片容器：统一信息层级。"""
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


class Card(QFrame):
    """带标题栏的卡片；step 为步骤序号，hint 为右侧格式标注。"""

    def __init__(self, title: str = '', step: str = '', hint: str = '', parent=None):
        super().__init__(parent)
        self.setObjectName('card')

        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)

        if title:
            header = QWidget()
            header.setObjectName('cardHeader')
            header_layout = QHBoxLayout(header)
            header_layout.setContentsMargins(14, 12, 14, 12)
            header_layout.setSpacing(9)
            if step:
                step_label = QLabel(step)
                step_label.setObjectName('cardStep')
                header_layout.addWidget(step_label)
            label = QLabel(title)
            label.setObjectName('cardTitle')
            header_layout.addWidget(label)
            header_layout.addStretch(1)
            if hint:
                hint_label = QLabel(hint)
                hint_label.setObjectName('cardHint')
                header_layout.addWidget(hint_label)
            self._root.addWidget(header)

        body = QWidget()
        body.setObjectName('cardBody')
        self.body_layout = QVBoxLayout(body)
        self.body_layout.setContentsMargins(16, 16, 16, 16)
        self.body_layout.setSpacing(12)
        self._root.addWidget(body)
