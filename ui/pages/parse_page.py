"""智能拣货页：上传 PDF/Excel 订单，后台解析并展示 SKU 汇总。"""
import os

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.ocr import parse_local_pdf
from core.summary import extract_summary, parse_excel
import ui.icons as icons
from ui.styles import PALETTE
from ui.widgets.card import Card
from ui.widgets.summary_table import SummaryTable
from ui.widgets.upload_box import UploadBox


class ParseWorker(QThread):
    """后台执行订单解析，避免阻塞 UI。"""
    succeeded = Signal(list)
    failed = Signal(str)

    def __init__(self, file_path, ext, api_key, api_url, start_page, end_page):
        super().__init__()
        self.file_path = file_path
        self.ext = ext
        self.api_key = api_key
        self.api_url = api_url
        self.start_page = start_page
        self.end_page = end_page

    def run(self):
        try:
            if self.ext == 'pdf':
                result, error = parse_local_pdf(
                    self.file_path, self.api_key, self.api_url,
                    self.start_page, self.end_page)
                if error:
                    self.failed.emit(error)
                    return
                summary, err = extract_summary(result)
            else:  # xlsx / xls
                summary, err = parse_excel(self.file_path)

            if err and not summary:
                self.failed.emit(err)
                return
            self.succeeded.emit(summary or [])
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class ParsePage(QWidget):
    def __init__(self, context, parent=None):
        super().__init__(parent)
        self.context = context
        self.selected_path = ''
        self.worker = None
        self._build_ui()

    def _build_ui(self):
        self.setObjectName('page')
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 20, 28, 24)
        root.setSpacing(20)

        body = QHBoxLayout()
        body.setSpacing(20)
        body.addWidget(self._build_left())
        body.addWidget(self._build_right(), 1)
        root.addLayout(body, 1)

    def _sync_end_special(self, value):
        """结束页为最小值（0）时显示特殊值「全部」，按设计稿用灰色弱显。"""
        self.end_spin.setProperty('specialValue', value == 0)
        style = self.end_spin.style()
        style.unpolish(self.end_spin)
        style.polish(self.end_spin)

    def _build_left(self):
        left = QWidget()
        left.setFixedWidth(320)
        layout = QVBoxLayout(left)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        # 文档上传
        upload_card = Card('文档上传', step='01')
        self.upload_box = UploadBox(
            '上传 PDF 拣货单 / Excel 订单',
            '拖放或点击上传',
            'PDF/Excel (*.pdf *.xlsx *.xls)')
        self.upload_box.file_selected.connect(self._on_file_selected)
        upload_card.body_layout.addWidget(self.upload_box)

        self.file_label = QLabel('')
        self.file_label.setObjectName('selectedFile')
        self.file_label.setVisible(False)
        upload_card.body_layout.addWidget(self.file_label)
        layout.addWidget(upload_card)

        # 解析范围
        scope_card = Card('解析范围', step='02')
        scope_row = QHBoxLayout()
        scope_row.setSpacing(12)

        start_col = QVBoxLayout()
        start_col.setSpacing(6)
        start_label = QLabel('起始页')
        start_label.setObjectName('scopeLabel')
        self.start_spin = QSpinBox()
        self.start_spin.setRange(1, 9999)
        self.start_spin.setValue(1)
        start_col.addWidget(start_label)
        start_col.addWidget(self.start_spin)

        end_col = QVBoxLayout()
        end_col.setSpacing(6)
        end_label = QLabel('结束页')
        end_label.setObjectName('scopeLabel')
        self.end_spin = QSpinBox()
        self.end_spin.setRange(0, 9999)
        self.end_spin.setSpecialValueText('全部')
        self.end_spin.setValue(0)
        self.end_spin.valueChanged.connect(self._sync_end_special)
        self._sync_end_special(self.end_spin.value())
        end_col.addWidget(end_label)
        end_col.addWidget(self.end_spin)

        scope_row.addLayout(start_col, 1)
        scope_row.addLayout(end_col, 1)
        scope_card.body_layout.addLayout(scope_row)
        layout.addWidget(scope_card)

        # 开始解析
        self.parse_btn = QPushButton('开始解析')
        self.parse_btn.setObjectName('primary')
        self.parse_btn.setEnabled(False)
        self.parse_btn.setFixedHeight(44)
        self.parse_btn.setCursor(Qt.PointingHandCursor)
        self.parse_btn.clicked.connect(self._on_parse)
        layout.addWidget(self.parse_btn)

        layout.addStretch()
        return left

    def _build_right(self):
        right = QWidget()
        layout = QVBoxLayout(right)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 空态 / 加载态 / 结果态
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_empty())
        self.stack.addWidget(self._build_loading())
        self.stack.addWidget(self._build_results())
        layout.addWidget(self.stack, 1)

        return right

    def _build_empty(self):
        """空态：白底卡片 + 文档图标 + 标题 + 说明（纯提示，不提供操作按钮）。"""
        widget = QWidget()
        widget.setObjectName('emptyCard')
        widget.setAttribute(Qt.WA_StyledBackground, True)  # QWidget 需显式开启才绘制 QSS 背景
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setAlignment(Qt.AlignCenter)
        layout.setSpacing(10)

        icon_label = QLabel()
        icon_label.setPixmap(icons.icon('doc', PALETTE['muted_light'], 30).pixmap(30, 30))
        icon_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(icon_label)

        title = QLabel('等待上传文档')
        title.setObjectName('emptyTitle')
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        return widget

    def _build_loading(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        label = QLabel('正在解析文档...')
        label.setObjectName('loadingText')
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        return widget

    def _build_results(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 结果头部：只保留分隔用的标签，状态与数字由下方统计卡展示
        header = QHBoxLayout()
        header.setSpacing(10)
        tag = QLabel('解析结果')
        tag.setObjectName('resultTag')
        header.addWidget(tag)
        header.addStretch()
        layout.addLayout(header)

        # 统计大卡：两个左对齐大数字，不再附加说明文字
        summary_card = QWidget()
        summary_card.setObjectName('statBox')
        card_layout = QHBoxLayout(summary_card)
        card_layout.setContentsMargins(24, 18, 24, 18)
        card_layout.setSpacing(40)

        self.sku_count_value = self._metric_value('SKU 数量')
        self.total_units_value = self._metric_value('总数量')
        card_layout.addLayout(self.sku_count_value['layout'])
        card_layout.addLayout(self.total_units_value['layout'])
        card_layout.addStretch(1)

        layout.addWidget(summary_card)

        self.table = SummaryTable(
            self.context.config_manager.get('static_folder', ''),
            self.context.inventory_store)
        self.table.print_requested.connect(self._on_print_requested)
        self.table.layout_requested.connect(self._on_layout_requested)
        layout.addWidget(self.table, 1)

        return widget

    def _metric_value(self, caption):
        """左对齐统计块：灰色小标签 + 深色等宽大数字（设计稿统计大卡样式）。"""
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(4)
        label = QLabel(caption)
        label.setObjectName('metricLabel')
        value = QLabel('0')
        value.setObjectName('metricValue')
        col.addWidget(label)
        col.addWidget(value)
        return {'layout': col, 'value': value}

    # ================= 事件处理 =================
    def _on_file_selected(self, path):
        ext = os.path.splitext(path)[1].lower().lstrip('.')
        if ext not in ('pdf', 'xlsx', 'xls'):
            QMessageBox.warning(self, '提示', '请选择 PDF 或 Excel 文件')
            return
        self.selected_path = path
        self.file_label.setText(os.path.basename(path))
        self.file_label.setVisible(True)
        self.parse_btn.setEnabled(True)

    def _on_parse(self):
        if not self.selected_path:
            return
        ext = os.path.splitext(self.selected_path)[1].lower().lstrip('.')
        cfg = self.context.config_manager
        api_key = cfg.get('api_key', '')
        api_url = cfg.get('api_url', '')
        start_page = self.start_spin.value()
        end_page = self.end_spin.value() if self.end_spin.value() > 0 else None

        self.parse_btn.setEnabled(False)
        self.parse_btn.setText('解析中...')
        self.stack.setCurrentIndex(1)  # 加载态

        self.worker = ParseWorker(self.selected_path, ext, api_key, api_url, start_page, end_page)
        self.worker.succeeded.connect(self._on_parse_success)
        self.worker.failed.connect(self._on_parse_failed)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_parse_success(self, summary):
        self.context.summary_data = summary
        self._maybe_deduct(summary)  # 询问并扣减；结果与缺口由表格「库存」列展示
        sku_count = len(summary)
        total_units = sum(item.get('总数量', 0) for item in summary)
        self.table.set_summary(summary)
        self.sku_count_value['value'].setText(str(sku_count))
        self.total_units_value['value'].setText(str(total_units))
        self.stack.setCurrentIndex(2)  # 结果态

    def _maybe_deduct(self, summary):
        """解析成功后询问并自动扣减库存（库存不足的货号扣至 0）。

        返回 {matched, shortage, deducted} 供结果态展示。
        """
        store = self.context.inventory_store
        stats = {'matched': 0, 'shortage': 0, 'deducted': False}
        if not store.items:
            return stats  # 库存为空时静默跳过，仅显示解析结果

        matched = 0
        total_units = 0
        shortage = 0
        for it in summary:
            code = (it.get('SKU货号') or '').strip()
            if not code:
                continue
            need = it.get('总数量', 0)
            _, have = store.lookup(code)
            matched += 1
            total_units += need
            if have < need:
                shortage += 1
        stats['matched'] = matched
        stats['shortage'] = shortage
        if not matched:
            return stats

        msg = f'解析到 {matched} 个货号、共 {total_units} 件。\n'
        if shortage:
            msg += f'其中 {shortage} 个货号库存不足，将扣至 0 并标记缺口。\n'
        msg += '是否自动从库存扣减？'
        ret = QMessageBox.question(self, '自动扣减库存', msg,
                                   QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        if ret != QMessageBox.Yes:
            return stats
        store.deduct(summary)
        stats['deducted'] = True
        self.context.inventory_changed.emit()  # 通知库存页刷新
        return stats

    def showEvent(self, event):
        """页面重新显示时刷新预览列（例如从排版页返回后 PDF 已生成）。"""
        super().showEvent(event)
        self._refresh_previews()

    def _refresh_previews(self):
        if self.context.summary_data:
            self.table.set_summary(self.context.summary_data)

    def _on_parse_failed(self, msg):
        QMessageBox.critical(self, '解析失败', msg)
        self.stack.setCurrentIndex(0)  # 空态

    def _on_worker_finished(self):
        self.parse_btn.setEnabled(True)
        self.parse_btn.setText('开始解析')

    def _on_layout_requested(self, sku):
        self.context.navigate_to_layout.emit(sku)

    def _on_print_requested(self, sku):
        from ui.widgets.print_dialog import PrintDialog
        dlg = PrintDialog(self.context, sku, self)
        dlg.exec()
