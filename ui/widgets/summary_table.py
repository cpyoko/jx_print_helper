"""汇总结果表格：展示 SKU 汇总、PDF 预览，并内嵌打印/排版操作按钮。"""
import os

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPixmap
from PySide6.QtPdf import QPdfDocument
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ui.styles import PALETTE, mono_font_family

PREVIEW_W = 72
PREVIEW_H = 96
ACTION_COL_W = 140

_MONO_FONT = None


def mono_font():
    """等宽字体懒加载（QFont 需在 QApplication 创建后使用）。"""
    global _MONO_FONT
    if _MONO_FONT is None:
        _MONO_FONT = QFont()
        _MONO_FONT.setFamily(mono_font_family())
        _MONO_FONT.setStyleHint(QFont.TypeWriter)
    return _MONO_FONT


def is_ascii(value):
    """纯 ASCII 值才套等宽字体，避免中文回退字形变丑。"""
    return bool(value) and all(ord(ch) < 128 for ch in value)


def time_color(remaining):
    """根据剩余时间返回警示颜色（与网页版逻辑一致）。"""
    if not remaining:
        return PALETTE['success']
    if remaining == '已过期':
        return PALETTE['danger']
    if '天' in remaining:
        return PALETTE['success']
    if '小时' in remaining:
        hours = int(remaining.split('小时')[0])
        if hours < 24:
            return PALETTE['danger']
        if hours < 48:
            return PALETTE['accent']
    return PALETTE['success']


class SummaryTable(QTableWidget):
    print_requested = Signal(str)   # 货号
    layout_requested = Signal(str)  # 货号

    COLUMNS = ['预览', 'SKU货号', 'SKUID', '数量', '货架号', '库存', '要求发货时间', '剩余时间', '操作']
    COL_PREVIEW = 0
    COL_QTY = 3
    COL_SHELF = 4
    COL_STOCK = 5
    COL_LEFT_TIME = 7
    COL_ACTION = 8

    # 库存状态色
    STOCK_OK = PALETTE['success']
    STOCK_SHORT = PALETTE['danger']
    STOCK_NONE = PALETTE['muted_light']

    def __init__(self, static_folder: str, inventory_store=None, parent=None):
        super().__init__(parent)
        self.static_folder = static_folder
        self.inventory_store = inventory_store

        self.setColumnCount(len(self.COLUMNS))
        self.setHorizontalHeaderLabels(self.COLUMNS)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.verticalHeader().setVisible(False)
        self.setAlternatingRowColors(True)
        self.setShowGrid(False)

        header = self.horizontalHeader()
        header.setDefaultAlignment(Qt.AlignHCenter | Qt.AlignVCenter)  # 表头居中，与内容对齐
        header.setSectionResizeMode(QHeaderView.Stretch)
        header.setSectionResizeMode(self.COL_PREVIEW, QHeaderView.Fixed)          # 预览
        header.setSectionResizeMode(self.COL_QTY, QHeaderView.ResizeToContents)   # 数量
        header.setSectionResizeMode(self.COL_SHELF, QHeaderView.ResizeToContents) # 货架号
        header.setSectionResizeMode(self.COL_STOCK, QHeaderView.ResizeToContents) # 库存
        header.setSectionResizeMode(self.COL_LEFT_TIME - 1, QHeaderView.ResizeToContents)  # 发货时间
        header.setSectionResizeMode(self.COL_LEFT_TIME, QHeaderView.ResizeToContents)      # 剩余时间
        header.setSectionResizeMode(self.COL_ACTION, QHeaderView.Fixed)           # 操作
        header.resizeSection(self.COL_PREVIEW, PREVIEW_W + 24)
        header.resizeSection(self.COL_ACTION, ACTION_COL_W)

    def set_summary(self, data):
        """填充汇总数据。"""
        self.setRowCount(len(data))
        self.verticalHeader().setDefaultSectionSize(PREVIEW_H + 12)
        center = Qt.AlignHCenter | Qt.AlignVCenter

        for row, item in enumerate(data):
            sku_code = item.get('SKU货号', '')

            # 预览列
            self.setCellWidget(row, self.COL_PREVIEW, self._build_preview(sku_code))

            # 文本列：货号等宽粗体、SKUID 等宽灰、数量粗体（全部左对齐，同设计稿）
            sku_cell = QTableWidgetItem(sku_code)
            sku_cell.setTextAlignment(center)
            if is_ascii(sku_code):
                sku_cell.setFont(mono_font())
            f = sku_cell.font()
            f.setBold(True)
            sku_cell.setFont(f)
            self.setItem(row, self.COL_QTY - 2, sku_cell)

            skuid_cell = QTableWidgetItem(item.get('SKUID', ''))
            skuid_cell.setTextAlignment(center)
            skuid_cell.setForeground(QColor(PALETTE['muted']))
            if is_ascii(skuid_cell.text()):
                skuid_cell.setFont(mono_font())
            self.setItem(row, self.COL_QTY - 1, skuid_cell)

            qty_cell = QTableWidgetItem(str(item.get('总数量', '')))
            qty_cell.setTextAlignment(center)
            qty_f = qty_cell.font()
            qty_f.setBold(True)
            qty_cell.setFont(qty_f)
            self.setItem(row, self.COL_QTY, qty_cell)

            # 库存联动列：货架号 + 扣减后库存（缺口着色）
            need = item.get('总数量', 0)
            shelf_cell = QTableWidgetItem('-')
            stock_cell = QTableWidgetItem('')
            if self.inventory_store is not None:
                records, total = self.inventory_store.lookup(sku_code)
                shelf_cell = QTableWidgetItem(
                    ' / '.join((r.get('货架号') or '-') for r in records) or '无记录')
                stock_cell = QTableWidgetItem(str(total))
                if not records:
                    stock_cell.setForeground(QColor(self.STOCK_NONE))
                elif total < need:
                    stock_cell.setText(f'{total}（缺 {need - total}）')
                    stock_cell.setForeground(QColor(self.STOCK_SHORT))
                else:
                    stock_cell.setForeground(QColor(self.STOCK_OK))
            else:
                stock_cell.setText('-')
            shelf_cell.setTextAlignment(center)
            stock_cell.setTextAlignment(center)
            for cell in (shelf_cell, stock_cell):
                if is_ascii(cell.text()):
                    cell.setFont(mono_font())
            self.setItem(row, self.COL_SHELF, shelf_cell)
            self.setItem(row, self.COL_STOCK, stock_cell)

            # 时间列：从「要求发货时间」列开始，剩余时间单独着色
            time_values = [
                item.get('要求发货时间') or '-',
                item.get('剩余时间') or '-',
            ]
            for col, value in enumerate(time_values, start=self.COL_LEFT_TIME - 1):
                cell = QTableWidgetItem(value)
                cell.setTextAlignment(center)
                if is_ascii(value):
                    cell.setFont(mono_font())
                if col == self.COL_LEFT_TIME:  # 剩余时间着色
                    cell.setForeground(QColor(time_color(value)))
                self.setItem(row, col, cell)

            # 操作列
            self.setCellWidget(row, self.COL_ACTION, self._build_actions(sku_code))

    def _build_preview(self, sku_code):
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setAlignment(Qt.AlignCenter)

        label = QLabel()
        label.setFixedSize(PREVIEW_W, PREVIEW_H)
        label.setAlignment(Qt.AlignCenter)

        pixmap = self._render_preview(sku_code)
        if pixmap:
            label.setPixmap(pixmap.scaled(
                PREVIEW_W, PREVIEW_H, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            label.setText(f'📄\n{sku_code}')
            label.setObjectName('previewPlaceholder')

        layout.addWidget(label)
        return container

    def _render_preview(self, sku_code):
        """渲染货号排版 PDF 的第一页缩略图；不存在则返回 None。"""
        filename = sku_code + '.pdf'
        if filename.startswith('SKC-'):
            filename = filename.replace('SKC-', '', 1)
        pdf_path = os.path.join(self.static_folder, filename)
        if not os.path.exists(pdf_path):
            return None
        try:
            doc = QPdfDocument()
            err = doc.load(pdf_path)
            if err != QPdfDocument.Error.None_:
                return None
            if doc.pageCount() < 1:
                return None
            # 2x 渲染再缩放，保证缩略图清晰
            image = doc.render(0, QSize(PREVIEW_W * 2, PREVIEW_H * 2))
            if image.isNull():
                return None
            return QPixmap.fromImage(image)
        except Exception:  # noqa: BLE001
            return None

    def _build_actions(self, sku_code):
        """操作列（设计稿：打印=琥珀浅底主操作，排版=白底次操作）。"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(10, 2, 6, 2)
        layout.setSpacing(6)

        print_btn = QPushButton('打印')
        layout_btn = QPushButton('排版')
        print_btn.setObjectName('tableActionPrimary')
        layout_btn.setObjectName('tableAction')
        for btn in (print_btn, layout_btn):
            btn.setCursor(Qt.PointingHandCursor)
        print_btn.clicked.connect(lambda: self.print_requested.emit(sku_code))
        layout_btn.clicked.connect(lambda: self.layout_requested.emit(sku_code))

        layout.addStretch(1)
        layout.addWidget(print_btn)
        layout.addWidget(layout_btn)
        layout.addStretch(1)
        return widget
