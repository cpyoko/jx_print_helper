"""打印设置对话框 + 打印后端。

- Windows: 调用 SumatraPDF 命令行打印（与 web 版行为 1:1 一致，
  `fit` 参数保证整页等比缩放到打印机真实可打印区域）。
- macOS/其他: QPrinter 原生打印（开发测试用）。
"""
import os
import subprocess
import sys

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QPainter
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
from PySide6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import ui.icons as icons
from core.layout import ensure_blank_pdf

IS_WINDOWS = sys.platform == 'win32'


def print_with_sumatra(sumatra_path, pdf_path, printer_name, settings):
    """调用 SumatraPDF 命令行打印，命令与 web 版完全一致。返回 (success, error)。

    settings 示例: '50x,fit'（50份+缩放到可打印区域）、'fit'（1份+缩放）。
    """
    if not sumatra_path or not os.path.exists(sumatra_path):
        return False, f'SumatraPDF 不存在: {sumatra_path}，请在设置中配置路径'
    cmd = [
        sumatra_path,
        '-silent',
        '-exit-on-print',
        '-print-to', printer_name,
        '-print-settings', settings,
        pdf_path,
    ]
    kwargs = {}
    if IS_WINDOWS:
        # 隐藏 SumatraPDF 控制台窗口
        kwargs['creationflags'] = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    try:
        result = subprocess.run(cmd, capture_output=True, timeout=600, **kwargs)
    except Exception as e:  # noqa: BLE001
        return False, f'执行 SumatraPDF 失败: {e}'
    if result.returncode != 0:
        err = ''
        if result.stderr:
            err = result.stderr.decode('utf-8', 'ignore').strip()
        return False, f'SumatraPDF 打印失败 (退出码 {result.returncode}): {err}'
    return True, None


def print_pdf(pdf_path, printer_name, copies=1):
    """用 QPrinter 打印 PDF 文件。返回 (success, error)。"""
    try:
        printer = QPrinter(QPrinter.HighResolution)
        printer.setPrinterName(printer_name)
        printer.setCopyCount(copies)

        doc = QPdfDocument()
        if doc.load(pdf_path) != QPdfDocument.Error.None_:
            return False, f'无法加载 PDF: {pdf_path}'
        if doc.pageCount() == 0:
            return False, 'PDF 内容为空'

        painter = QPainter()
        if not painter.begin(printer):
            return False, '无法初始化打印机'

        rect = printer.pageRect(QPrinter.DevicePixel)
        size = QSize(rect.width(), rect.height())
        for page in range(doc.pageCount()):
            if page > 0:
                printer.newPage()
            image = doc.render(page, size)
            if image.isNull():
                continue
            painter.drawImage(rect.topLeft(), image)
        painter.end()
        return True, None
    except Exception as e:  # noqa: BLE001
        return False, str(e)


class PrintWorker(QThread):
    """后台执行打印任务，避免阻塞 UI。"""
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, sku_pdf, blank_pdf, printer_name, groups, sumatra_path=''):
        super().__init__()
        self.sku_pdf = sku_pdf
        self.blank_pdf = blank_pdf
        self.printer_name = printer_name
        self.groups = groups
        self.sumatra_path = sumatra_path

    def run(self):
        try:
            use_sumatra = IS_WINDOWS
            for i in range(1, self.groups + 1):
                # 打印货号PDF 50张
                if use_sumatra:
                    ok, err = print_with_sumatra(
                        self.sumatra_path, self.sku_pdf, self.printer_name, '50x,fit')
                else:
                    ok, err = print_pdf(self.sku_pdf, self.printer_name, 50)
                if not ok:
                    self.failed.emit(err)
                    return
                # 打印空白页（除了最后一组）
                if i < self.groups:
                    if use_sumatra:
                        ok, err = print_with_sumatra(
                            self.sumatra_path, self.blank_pdf, self.printer_name, 'fit')
                    else:
                        ok, err = print_pdf(self.blank_pdf, self.printer_name, 1)
                    if not ok:
                        self.failed.emit(err)
                        return
            total = self.groups * 50
            blank = self.groups - 1
            msg = f'打印任务已下发：{total}张货号图' + (f' + {blank}张空白页' if blank > 0 else '')
            self.succeeded.emit(msg)
        except Exception as e:  # noqa: BLE001
            self.failed.emit(str(e))


class PrintDialog(QDialog):
    def __init__(self, context, sku_code, parent=None):
        super().__init__(parent)
        self.context = context
        self.sku_code = sku_code
        self.selected_group = 5
        self.worker = None
        self.setWindowTitle('打印设置')
        self.resize(420, 400)
        self._build_ui()
        self._load_printers()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # 标题行：标题 + 右上角 ✕（设计稿）
        title_row = QHBoxLayout()
        title = QLabel('打印设置')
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
        layout.addLayout(title_row)

        # 货号卡：左侧灰标签 + 右侧琥珀等宽货号（设计稿）
        sku_card = QWidget()
        sku_card.setObjectName('statBox')
        sku_row = QHBoxLayout(sku_card)
        sku_row.setContentsMargins(14, 10, 14, 10)
        sku_row.setSpacing(8)
        sku_label = QLabel('货号')
        sku_label.setObjectName('dialogCardLabel')
        sku_value = QLabel(self.sku_code)
        sku_value.setObjectName('skuAccent')
        sku_row.addWidget(sku_label)
        sku_row.addStretch(1)
        sku_row.addWidget(sku_value)
        layout.addWidget(sku_card)

        # 分组（纯数字按钮 1-5，规则由下方一行提示说明）
        layout.addWidget(self._label('打印分组'))
        group_widget, _ = self._make_groups()
        layout.addWidget(group_widget)
        self.hint_label = QLabel()
        self.hint_label.setObjectName('printHint')
        self.hint_label.setWordWrap(True)
        layout.addWidget(self.hint_label)

        # 打印机
        layout.addWidget(self._label('选择打印机'))
        self.printer_combo = QComboBox()
        layout.addWidget(self.printer_combo)

        layout.addStretch(1)

        # 打印按钮（带打印机图标）
        self.print_btn = QPushButton('  开始打印')
        self.print_btn.setObjectName('primary')
        self.print_btn.setIcon(icons.icon('printer', '#FFFFFF'))
        self.print_btn.setIconSize(QSize(14, 14))
        self.print_btn.setFixedHeight(44)
        self.print_btn.setCursor(Qt.PointingHandCursor)
        self.print_btn.clicked.connect(self._on_print)
        layout.addWidget(self.print_btn)

        self._update_hint()

    def _label(self, text):
        label = QLabel(text)
        label.setObjectName('dialogFieldLabel')
        return label

    def _make_groups(self):
        """1-5 纯数字分组按钮（设计稿：等宽数字 + 选中琥珀浅底）。"""
        widget = QWidget()
        wlayout = QHBoxLayout(widget)
        wlayout.setContentsMargins(0, 0, 0, 0)
        wlayout.setSpacing(8)

        group = QButtonGroup(self)
        group.setExclusive(True)
        for g in range(1, 6):
            btn = QPushButton(str(g))
            btn.setCheckable(True)
            btn.setObjectName('groupNumBtn')
            btn.setChecked(g == 5)
            btn.setCursor(Qt.PointingHandCursor)
            group.addButton(btn, g)
            wlayout.addWidget(btn)
        group.buttonClicked.connect(lambda b: self._on_group_changed(group.id(b)))
        return widget, group

    def _on_group_changed(self, g):
        self.selected_group = g
        self._update_hint()

    def _update_hint(self):
        if self.selected_group == 1:
            self.hint_label.setText('打印 50 张')
        else:
            self.hint_label.setText(
                f'{self.selected_group} 组 · 每组 50 张，组间插入空白页')

    def _load_printers(self):
        self.printer_combo.clear()
        for info in QPrinterInfo.availablePrinters():
            self.printer_combo.addItem(info.printerName(), info.printerName())

        default = QPrinterInfo.defaultPrinter()
        if default.printerName():
            idx = self.printer_combo.findData(default.printerName())
            if idx >= 0:
                self.printer_combo.setCurrentIndex(idx)

        if self.printer_combo.count() == 0:
            self.printer_combo.addItem('无可用打印机', None)
            self.print_btn.setEnabled(False)

    def _on_print(self):
        printer_name = self.printer_combo.currentData()
        if not printer_name:
            QMessageBox.warning(self, '提示', '请选择打印机')
            return

        cfg = self.context.config_manager
        static_folder = cfg.get('static_folder', '')
        blank_pdf = cfg.get('blank_pdf_path', '')
        sku_pdf = os.path.join(static_folder, f'{self.sku_code}.pdf')

        if not os.path.exists(sku_pdf):
            QMessageBox.critical(self, '错误', f'货号PDF不存在: {sku_pdf}')
            return
        ensure_blank_pdf(blank_pdf)

        sumatra_path = cfg.get('sumatra_path', '')
        if IS_WINDOWS and (not sumatra_path or not os.path.exists(sumatra_path)):
            QMessageBox.critical(
                self, '错误', '未找到 SumatraPDF，请先在"设置"中配置 SumatraPDF 路径')
            return

        self.print_btn.setEnabled(False)
        self.print_btn.setText('正在打印...')

        self.worker = PrintWorker(
            sku_pdf, blank_pdf, printer_name, self.selected_group, sumatra_path)
        self.worker.succeeded.connect(self._on_success)
        self.worker.failed.connect(self._on_failed)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_success(self, msg):
        QMessageBox.information(self, '打印', msg)
        self.accept()

    def _on_failed(self, msg):
        QMessageBox.critical(self, '打印失败', msg)

    def _on_worker_finished(self):
        self.print_btn.setEnabled(True)
        self.print_btn.setText('开始打印')
