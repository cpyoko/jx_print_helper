"""库存管理页：Excel 导入库存、按货号搜索、双击编辑货架号/数量/备注。

数据经 context.inventory_store 共享（core/inventory.py），页面只做展示与交互。
"""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import ui.icons as icons
from ui.styles import PALETTE, mono_font_family

SEQ_COL = 0    # 序号列索引（不可编辑，仅展示）
SKU_COL = 1    # 货号列索引（可编辑）
SHELF_COL = 2  # 货架号列索引（可编辑）
QTY_COL = 3    # 数量列索引（可编辑）
NOTE_COL = 4   # 备注列索引（可编辑）
EDIT_COLS = (SKU_COL, SHELF_COL, QTY_COL, NOTE_COL)
EDIT_TIPS = {SKU_COL: '货号', SHELF_COL: '货架号', QTY_COL: '数量', NOTE_COL: '备注'}
SEQ_COLOR = PALETTE['muted_light']  # 序号列文字色

_MONO_FONT = None


def mono_font():
    """等宽字体（货号/数量列），与设计稿 Geist Mono 档位一致。"""
    global _MONO_FONT
    if _MONO_FONT is None:
        _MONO_FONT = QFont()
        _MONO_FONT.setFamily(mono_font_family())
        _MONO_FONT.setStyleHint(QFont.TypeWriter)
    return _MONO_FONT


def is_ascii(value):
    return bool(value) and all(ord(ch) < 128 for ch in value)


class InventoryPage(QWidget):
    """库存管理：导入 / 搜索 / 编辑货架号与数量备注。"""

    COLUMNS = ['序号', '货号', '货架号', '数量', '备注']

    def __init__(self, context, parent=None):
        super().__init__(parent)
        self.context = context
        self._records = []   # 当前表格行对应的库存记录（与 store.items 同源）
        self._loading = False  # 程序填充表格时抑制 itemChanged
        self._build_ui()
        self.refresh()
        # 其他页面修改库存（如拣货页扣减）时自动刷新本页
        self.context.inventory_changed.connect(
            lambda: self.refresh(self.search_edit.text()))

    def _build_ui(self):
        self.setObjectName('page')
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 24)
        root.setSpacing(16)

        root.addLayout(self._build_toolbar())
        root.addLayout(self._build_stats())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_empty())
        self.stack.addWidget(self._build_table())
        root.addWidget(self.stack, 1)
        root.addLayout(self._build_footer())

    def _build_toolbar(self):
        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)

        import_btn = QPushButton(' 导入库存 Excel')
        import_btn.setObjectName('primary')
        import_btn.setIcon(icons.icon('excel', '#FFFFFF'))
        import_btn.setIconSize(QSize(13, 13))
        import_btn.setCursor(Qt.PointingHandCursor)
        import_btn.clicked.connect(self._on_import)
        toolbar.addWidget(import_btn)

        add_btn = QPushButton(' 新增行')
        add_btn.setIcon(icons.icon('plus', '#4A443A'))
        add_btn.setIconSize(QSize(12, 12))
        add_btn.setCursor(Qt.PointingHandCursor)
        add_btn.clicked.connect(self._on_add_row)
        toolbar.addWidget(add_btn)

        del_btn = QPushButton(' 删除行')
        del_btn.setIcon(icons.icon('minus', '#4A443A'))
        del_btn.setIconSize(QSize(12, 12))
        del_btn.setCursor(Qt.PointingHandCursor)
        del_btn.clicked.connect(self._on_delete_row)
        toolbar.addWidget(del_btn)

        clear_btn = QPushButton(' 清空列表')
        clear_btn.setObjectName('danger')  # 危险操作：红字样式
        clear_btn.setIcon(icons.icon('trash', PALETTE['danger']))
        clear_btn.setIconSize(QSize(12, 12))
        clear_btn.setCursor(Qt.PointingHandCursor)
        clear_btn.clicked.connect(self._on_clear)
        toolbar.addWidget(clear_btn)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText('搜索货号')
        self.search_edit.addAction(
            icons.icon('search', PALETTE['muted_light']),
            QLineEdit.LeadingPosition)
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.refresh)
        toolbar.addWidget(self.search_edit, 1)
        return toolbar

    def _build_stats(self):
        """指标条：单张白卡 + 竖分隔线，数字左对齐（设计稿库存页样式）。"""
        card = QWidget()
        card.setObjectName('statBox')
        row = QHBoxLayout(card)
        row.setContentsMargins(24, 16, 24, 16)
        row.setSpacing(32)

        self.stat_boxes = {}
        for i, (key, label) in enumerate((('products', '商品数'),
                                          ('records', '记录条数'),
                                          ('units', '库存总件数'))):
            if i:
                divider = QWidget()
                divider.setObjectName('metricDivider')
                divider.setFixedHeight(40)
                row.addWidget(divider)
            col = QVBoxLayout()
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(4)
            value = QLabel('0')
            value.setObjectName('metricValueAccent' if key == 'units' else 'metricValue')
            col.addWidget(value)
            name = QLabel(label)
            name.setObjectName('metricLabel')
            col.addWidget(name)
            row.addLayout(col)
            self.stat_boxes[key] = value
        row.addStretch(1)

        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(card)
        return layout

    def _build_footer(self):
        """表尾说明：只保留当前条数（编辑方式由单元格提示承担）。"""
        footer = QHBoxLayout()
        footer.setContentsMargins(4, 0, 4, 0)
        self.footer_left = QLabel('')
        self.footer_left.setObjectName('footNote')
        footer.addWidget(self.footer_left)
        footer.addStretch(1)
        return footer

    def _build_empty(self):
        widget = QWidget()
        widget.setObjectName('emptyCard')
        widget.setAttribute(Qt.WA_StyledBackground, True)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(10)
        self.empty_title = QLabel('暂无库存数据')
        self.empty_title.setObjectName('emptyTitle')
        self.empty_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.empty_title)
        return widget

    def _build_table(self):
        self.table = QTableWidget()
        self.table.setColumnCount(len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)  # 斑马纹（QSS alternate-background-color）
        self.table.setShowGrid(False)  # 隐藏网格线，靠斑马纹区分行

        # 列宽全部随内容自适应；行高加大保证行内编辑框完整显示
        header = self.table.horizontalHeader()
        # 序号固定窄宽；货号/备注拉伸占满剩余空间，其余按内容自适应
        header.setSectionResizeMode(SEQ_COL, QHeaderView.Fixed)
        header.resizeSection(SEQ_COL, 48)
        header.setSectionResizeMode(SKU_COL, QHeaderView.Stretch)
        header.setSectionResizeMode(SHELF_COL, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(QTY_COL, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(NOTE_COL, QHeaderView.Stretch)
        self.table.verticalHeader().setDefaultSectionSize(36)  # 加大行高，编辑更从容
        self.table.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)  # 平滑滚动

        # 全部表头居中，与列内容对齐
        for col in range(len(self.COLUMNS)):
            header_item = self.table.horizontalHeaderItem(col)
            if header_item is not None:
                header_item.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)

        self.table.itemChanged.connect(self._on_item_changed)
        return self.table

    # ================= 数据刷新 =================
    def refresh(self, keyword=''):
        """按关键词刷新表格（关键词为空显示全部）。"""
        records = self.context.inventory_store.search(keyword)
        self._records = records

        self._loading = True
        self.table.setRowCount(len(records))
        total = len(self.context.inventory_store.items)
        for row, it in enumerate(records):
            cells = [
                (SEQ_COL, f'{row + 1}.'),
                (SKU_COL, it.get('货号', '')),
                (SHELF_COL, it.get('货架号', '') or '-'),
                (QTY_COL, str(it.get('数量', 0))),
                (NOTE_COL, it.get('备注', '')),
            ]
            for col, value in cells:
                cell = QTableWidgetItem(value)
                cell.setTextAlignment(Qt.AlignHCenter | Qt.AlignVCenter)  # 全部列水平居中
                if col == SEQ_COL:  # 序号仅展示：灰字不可编辑
                    cell.setFlags(cell.flags() & ~Qt.ItemIsEditable)
                    cell.setForeground(QColor(SEQ_COLOR))
                elif col == SKU_COL:  # 货号：等宽字体
                    if is_ascii(value):
                        cell.setFont(mono_font())
                elif col == QTY_COL:  # 数量：等宽粗体（设计稿数字加粗）
                    if is_ascii(value):
                        cell.setFont(mono_font())
                    f = cell.font()
                    f.setBold(True)
                    cell.setFont(f)
                elif col == NOTE_COL:  # 备注：次要灰
                    cell.setForeground(QColor(PALETTE['muted']))
                elif col == SHELF_COL and value == '-':
                    cell.setForeground(QColor(SEQ_COLOR))
                if col in EDIT_COLS:
                    cell.setToolTip(f'双击修改{EDIT_TIPS[col]}')
                self.table.setItem(row, col, cell)
        self._loading = False

        # 统计卡片（反映当前筛选结果）
        products = len({it.get('货号', '') for it in records if it.get('货号', '')})
        self.stat_boxes['products'].setText(str(products))
        self.stat_boxes['records'].setText(str(len(records)))
        self.stat_boxes['units'].setText(f'{sum(it.get("数量", 0) for it in records):,}')
        self.footer_left.setText(f'显示 {len(records)}/{total} 条记录')

        if records:
            self.stack.setCurrentIndex(1)
        elif self.context.inventory_store.items:
            self.empty_title.setText('没有匹配的货号')
            self.stack.setCurrentIndex(0)
        else:
            self.empty_title.setText('暂无库存数据')
            self.stack.setCurrentIndex(0)

    # ================= 事件处理 =================
    def _on_import(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择库存 Excel', '', 'Excel (*.xlsx)')
        if not path:
            return
        store = self.context.inventory_store
        if store.items:
            ret = QMessageBox.question(
                self, '确认导入',
                f'导入将替换现有 {len(store.items)} 条库存记录，是否继续？')
            if ret != QMessageBox.Yes:
                return

        stats, err = store.import_excel(path)
        if err:
            QMessageBox.critical(self, '导入失败', err)
            return
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self.refresh('')  # 导入后立即刷新显示（clear 在框已空时不会触发信号）
        QMessageBox.information(
            self, '导入成功',
            f"导入 {stats['记录数']} 条记录（{stats['商品数']} 个商品）")

    def _on_item_changed(self, item):
        if self._loading:
            return
        col = item.column()
        if col not in EDIT_COLS:
            return
        record = self._records[item.row()]
        text = item.text().strip()
        if col == QTY_COL:
            try:
                qty = int(float(text))
                if qty < 0:
                    raise ValueError
            except (ValueError, TypeError):
                self._revert(item, str(record.get('数量', 0)), '请输入不小于 0 的整数')
                return
            self.context.inventory_store.update_record(record, 数量=qty)
        elif col == SKU_COL:  # 货号：自由文本（新增行允许先留空）
            self.context.inventory_store.update_record(record, 货号=text)
        elif col == SHELF_COL:  # 货架号：自由文本，空值显示 '-'
            self.context.inventory_store.update_record(record, 货架号=text)
            if not text:
                self._loading = True
                item.setText('-')
                self._loading = False
        else:  # 备注：自由文本，允许为空
            self.context.inventory_store.update_record(record, 备注=text)

    # ================= 新增 / 删除 / 清空 =================
    def _on_add_row(self):
        """新增一条空记录到列表顶部，并直接进入货号编辑。"""
        self.context.inventory_store.add_record()
        self.search_edit.blockSignals(True)
        self.search_edit.clear()
        self.search_edit.blockSignals(False)
        self.refresh('')
        self.table.selectRow(0)
        self.table.editItem(self.table.item(0, SKU_COL))

    def _on_delete_row(self):
        """删除当前选中的行（带确认）。"""
        row = self.table.currentRow()
        if row < 0 or row >= len(self._records):
            QMessageBox.information(self, '删除行', '请先选中要删除的行')
            return
        record = self._records[row]
        name = record.get('货号') or '（空货号）'
        ret = QMessageBox.question(
            self, '删除行',
            f'确定删除记录「{name}」（货架号 {record.get("货架号") or "-"}）吗？')
        if ret != QMessageBox.Yes:
            return
        self.context.inventory_store.remove_record(record)
        self.refresh(self.search_edit.text())

    def _on_clear(self):
        """清空全部库存记录（带确认，不可恢复）。"""
        store = self.context.inventory_store
        if not store.items:
            return
        ret = QMessageBox.question(
            self, '清空列表',
            f'将删除全部 {len(store.items)} 条库存记录，此操作不可恢复！是否继续？',
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if ret != QMessageBox.Yes:
            return
        store.clear()
        self.refresh(self.search_edit.text())

    def _revert(self, item, text, tip):
        """输入非法时恢复原值并提示。"""
        self._loading = True
        item.setText(text)
        self._loading = False
        QMessageBox.warning(self, '无效输入', tip)
