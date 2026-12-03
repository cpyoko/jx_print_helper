"""排版工具页：上传 PNG，设置规格/旋转/方向/尺寸，实时 A4 预览并生成打印 PDF。"""
import os

from PySide6.QtCore import QSize, Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from PIL import Image

from core.layout import calculate_layout, generate_layout_pdf, get_cell_size_mm
import ui.icons as icons
from ui.styles import PALETTE
from ui.widgets.card import Card
from ui.widgets.upload_box import UploadBox

PORTRAIT_SIZE = (420, 594)
LANDSCAPE_SIZE = (594, 420)


def pil_to_pixmap(img):
    """PIL.Image 转 QPixmap。"""
    img = img.convert('RGBA')
    data = img.tobytes('raw', 'RGBA')
    qimg = QImage(data, img.width, img.height, QImage.Format_RGBA8888)
    return QPixmap.fromImage(qimg)


def cover_scale(pixmap, target_w, target_h):
    """把 pixmap 按 cover 方式裁切并缩放到目标尺寸。"""
    if pixmap is None or target_w <= 0 or target_h <= 0:
        return pixmap
    src_ratio = pixmap.width() / max(1, pixmap.height())
    tgt_ratio = target_w / target_h
    if abs(src_ratio - tgt_ratio) < 1e-4:
        cropped = pixmap
    elif src_ratio > tgt_ratio:
        new_w = int(pixmap.height() * tgt_ratio)
        x = (pixmap.width() - new_w) // 2
        cropped = pixmap.copy(x, 0, new_w, pixmap.height())
    else:
        new_h = int(pixmap.width() / tgt_ratio)
        y = (pixmap.height() - new_h) // 2
        cropped = pixmap.copy(0, y, pixmap.width(), new_h)
    return cropped.scaled(target_w, target_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


class LayoutWorker(QThread):
    """后台生成排版 PDF，避免阻塞 UI。"""
    succeeded = Signal(str)  # 文件名
    failed = Signal(str)

    def __init__(self, img, sku, orientation, cell_w_mm, cell_h_mm, margin_mm, output_dir):
        super().__init__()
        self.img = img
        self.sku = sku
        self.orientation = orientation
        self.cell_w_mm = cell_w_mm
        self.cell_h_mm = cell_h_mm
        self.margin_mm = margin_mm
        self.output_dir = output_dir

    def run(self):
        filename, err = generate_layout_pdf(
            self.img, self.sku, self.orientation,
            self.cell_w_mm, self.cell_h_mm, self.margin_mm, self.output_dir)
        if err:
            self.failed.emit(err)
        else:
            self.succeeded.emit(filename)


class LayoutPage(QWidget):
    def __init__(self, context, parent=None):
        super().__init__(parent)
        self.context = context

        self.original_img = None   # PIL.Image（原始，未旋转）
        self.display_pixmap = None  # QPixmap（已按需旋转）
        self.spec = 'square'
        self.rotate = True
        self.orientation = 'p'
        self.size_mm = 70
        self.margin_mm = 0
        self.worker = None

        self._build_ui()
        self._update_size_visibility()
        self._update_preview_frame_size()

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

    # ================= 左栏 =================
    def _build_left(self):
        left = QWidget()
        left.setFixedWidth(376)
        outer = QVBoxLayout(left)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        # 可滚动内容区（卡片）
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        # 图片上传
        upload_card = Card('图片上传', step='01')
        self.upload_box = UploadBox(
            '上传 PNG 图片', '拖放或点击上传', 'PNG 图片 (*.png)')
        self.upload_box.file_selected.connect(self._on_file_selected)
        upload_card.body_layout.addWidget(self.upload_box)

        # 已选文件卡（设计稿：缩略块 + 文件名/尺寸/移除图片）
        self.preview_container = QWidget()
        file_row = QHBoxLayout(self.preview_container)
        file_row.setContentsMargins(0, 0, 0, 0)
        file_row.setSpacing(10)

        self.image_preview = QLabel()
        self.image_preview.setObjectName('fileThumb')
        self.image_preview.setFixedSize(64, 64)
        self.image_preview.setAlignment(Qt.AlignCenter)
        file_row.addWidget(self.image_preview, 0, Qt.AlignTop)

        info_col = QVBoxLayout()
        info_col.setContentsMargins(0, 0, 0, 0)
        info_col.setSpacing(4)
        self.file_name_label = QLabel('')
        self.file_name_label.setObjectName('fileName')
        self.file_size_label = QLabel('')
        self.file_size_label.setObjectName('fileSize')
        self.remove_btn = QPushButton('移除图片')
        self.remove_btn.setObjectName('removeBtn')
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.clicked.connect(self._on_remove_image)
        info_col.addWidget(self.file_name_label)
        info_col.addWidget(self.file_size_label)
        info_col.addWidget(self.remove_btn)
        info_col.addStretch(1)
        file_row.addLayout(info_col, 1)
        self.preview_container.setVisible(False)
        upload_card.body_layout.addWidget(self.preview_container)
        layout.addWidget(upload_card)

        # 货号信息
        sku_card = Card('货号信息', step='02')
        self.sku_input = QLineEdit()
        self.sku_input.setPlaceholderText('输入货号')
        sku_card.body_layout.addWidget(self.sku_input)
        layout.addWidget(sku_card)

        # 排版设置
        self.settings_card = Card('排版设置', step='03')
        self.settings_card.setVisible(False)
        s = self.settings_card.body_layout

        s.addWidget(self._setting_label('图片规格'))
        self._rebuild_specs(keep=False)  # 按设置弹窗开关构建 A6/A7 选项

        self.rotate_check = QCheckBox('逆时针旋转 90°')
        self.rotate_check.setChecked(True)
        self.rotate_check.toggled.connect(self._on_rotate_changed)
        s.addWidget(self.rotate_check)

        s.addWidget(self._setting_label('纸张方向'))
        self.orient_widget, _ = self._make_segment(
            [('纵向', 'p'), ('横向', 'l')], 0, self._on_orientation_changed)
        s.addWidget(self.orient_widget)

        self.size_item = QWidget()
        size_layout = QVBoxLayout(self.size_item)
        size_layout.setContentsMargins(0, 0, 0, 0)
        size_layout.setSpacing(6)
        size_header = QHBoxLayout()
        size_header.addWidget(self._setting_label('图片尺寸'))
        self.size_value = QLabel('70mm')
        self.size_value.setObjectName('settingValue')
        size_header.addStretch()
        size_header.addWidget(self.size_value)
        size_layout.addLayout(size_header)
        self.size_slider = QSlider(Qt.Horizontal)
        self.size_slider.setRange(10, 200)
        self.size_slider.setValue(70)
        self.size_slider.valueChanged.connect(self._on_size_changed)
        size_layout.addWidget(self.size_slider)
        s.addWidget(self.size_item)

        self.margin_item = QWidget()
        margin_layout = QVBoxLayout(self.margin_item)
        margin_layout.setContentsMargins(0, 0, 0, 0)
        margin_layout.setSpacing(6)
        margin_header = QHBoxLayout()
        margin_header.addWidget(self._setting_label('页面边距'))
        self.margin_value = QLabel('0mm')
        self.margin_value.setObjectName('settingValue')
        margin_header.addStretch()
        margin_header.addWidget(self.margin_value)
        margin_layout.addLayout(margin_header)
        self.margin_slider = QSlider(Qt.Horizontal)
        self.margin_slider.setRange(0, 50)
        self.margin_slider.setValue(0)
        self.margin_slider.valueChanged.connect(self._on_margin_changed)
        margin_layout.addWidget(self.margin_slider)
        s.addWidget(self.margin_item)

        layout.addWidget(self.settings_card)

        layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        # 视口不填充系统窗口色：Windows 默认 QPalette 窗口色是灰的，会露出 #F0F0F0 底
        scroll.viewport().setAutoFillBackground(False)
        scroll.setWidget(content)
        outer.addWidget(scroll, 1)

        # 固定底部按钮区（始终可见，无需滚动）
        footer = QWidget()
        footer_layout = QVBoxLayout(footer)
        footer_layout.setContentsMargins(0, 0, 0, 0)
        footer_layout.setSpacing(8)

        self.success_label = QLabel('')
        self.success_label.setObjectName('successMessage')
        self.success_label.setWordWrap(True)
        self.success_label.setVisible(False)
        footer_layout.addWidget(self.success_label)

        self.generate_btn = QPushButton(' 生成打印 PDF')
        self.generate_btn.setObjectName('primary')
        self.generate_btn.setIcon(icons.icon('download', '#FFFFFF'))
        self.generate_btn.setIconSize(QSize(13, 13))
        self.generate_btn.setEnabled(False)
        self.generate_btn.setCursor(Qt.PointingHandCursor)
        self.generate_btn.clicked.connect(self._on_generate)
        # 设置弹窗保存后（A6/A7 开关变化）实时重建规格按钮组
        self.context.config_changed.connect(lambda: self._rebuild_specs())
        footer_layout.addWidget(self.generate_btn)

        self.back_btn = QPushButton(' 返回解析')
        self.back_btn.setObjectName('backBtn')
        self.back_btn.setIcon(icons.icon('arrow_left', '#4A443A'))
        self.back_btn.setIconSize(QSize(13, 13))
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.clicked.connect(lambda: self.context.navigate_to_parse.emit())
        footer_layout.addWidget(self.back_btn)

        outer.addWidget(footer)
        return left

    # ================= 右栏 =================
    def _build_right(self):
        right = QWidget()
        layout = QVBoxLayout(right)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)
        layout.setAlignment(Qt.AlignCenter)

        self.preview_frame = QFrame()
        self.preview_frame.setObjectName('a4Preview')
        self.preview_grid = QGridLayout(self.preview_frame)
        self.preview_grid.setSpacing(1)
        self.preview_grid.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.preview_frame)

        self.stats_widget = QWidget()
        stats_layout = QHBoxLayout(self.stats_widget)
        stats_layout.setContentsMargins(0, 0, 0, 0)
        stats_layout.setSpacing(12)
        stats_layout.setAlignment(Qt.AlignCenter)
        self.grid_stat = QLabel('0 × 0')
        self.grid_stat.setObjectName('previewStat')
        stats_layout.addWidget(self.grid_stat)
        layout.addWidget(self.stats_widget)

        self._update_preview()  # 空态先铺占位

        return right

    # ================= 小工具 =================
    def _setting_label(self, text):
        label = QLabel(text)
        label.setObjectName('scopeLabel')
        return label

    def _make_segment(self, options, default_idx, handler):
        """独立 chip 按钮组（设计稿：规格/方向为分立小按钮，非连续分段条）。"""
        widget = QWidget()
        layout = QHBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        group = QButtonGroup(self)
        group.setExclusive(True)
        for idx, (text, _) in enumerate(options):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setObjectName('chipBtn')
            btn.setChecked(idx == default_idx)
            btn.setCursor(Qt.PointingHandCursor)
            group.addButton(btn, idx)
            layout.addWidget(btn)
        group.buttonClicked.connect(lambda b: handler(group.id(b)))
        return widget, group

    def _clear_grid(self):
        while self.preview_grid.count():
            item = self.preview_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _show_preview_placeholder(self):
        """A4 预览空态：白纸上「A4 排版预览」大字（设计稿）。"""
        self._clear_grid()
        placeholder = QLabel('A4 排版预览')
        placeholder.setObjectName('a4Placeholder')
        placeholder.setAlignment(Qt.AlignCenter)
        self.preview_grid.addWidget(placeholder, 0, 0)

    def _update_size_visibility(self):
        # 尺寸/边距使用固定值（70mm / 0mm），隐藏滑动条；代码保留以便后续恢复
        self.size_item.setVisible(False)
        self.margin_item.setVisible(False)

    def _update_preview_frame_size(self):
        size = LANDSCAPE_SIZE if self.orientation == 'l' else PORTRAIT_SIZE
        self.preview_frame.setFixedSize(*size)

    # ================= 事件处理 =================
    def set_sku(self, sku):
        if sku:
            self.sku_input.setText(sku)

    def _on_file_selected(self, path):
        try:
            self.original_img = Image.open(path)
            self.original_img.load()
        except Exception as e:  # noqa: BLE001
            QMessageBox.warning(self, '提示', f'无法打开图片: {e}')
            return

        # 文件卡信息（设计稿：mockup-cat.png / 1348 × 1755 px）
        self.file_name_label.setText(os.path.basename(path))
        self.file_size_label.setText(
            f'{self.original_img.width} × {self.original_img.height} px')

        self.upload_box.setVisible(False)
        self.preview_container.setVisible(True)
        self.settings_card.setVisible(True)
        self.generate_btn.setEnabled(True)
        self._update_size_visibility()
        self._refresh_display_image()

    def _on_remove_image(self):
        self.original_img = None
        self.display_pixmap = None
        self.upload_box.setVisible(True)
        self.preview_container.setVisible(False)
        self.settings_card.setVisible(False)
        self.generate_btn.setEnabled(False)
        self.success_label.setVisible(False)
        self.image_preview.clear()
        self._update_preview()

    def _rebuild_specs(self, keep=True):
        """按配置重建图片规格按钮组（设置弹窗开关 A6/A7 显示）。

        keep=True 时保留当前选中规格；被隐藏则回退正方形。
        """
        prev = self.spec if keep else 'square'
        old = getattr(self, 'spec_widget', None)

        specs = [('正方形', 'square')]
        if self.context.config_manager.get('show_a6_spec', False):
            specs.append(('A6纵向', 'a6-p'))
        if self.context.config_manager.get('show_a7_spec', False):
            specs.append(('A7纵向', 'a7-p'))
        self._spec_keys = [k for _, k in specs]
        self.spec_widget, self.spec_group = self._make_segment(
            specs, 0, self._on_spec_changed)

        body = self.settings_card.body_layout
        if old is not None:
            body.replaceWidget(old, self.spec_widget)
            old.deleteLater()
        else:
            body.addWidget(self.spec_widget)

        if prev not in self._spec_keys:
            prev = 'square'
        idx = self._spec_keys.index(prev)
        self.spec_group.button(idx).setChecked(True)
        self.spec = prev
        if old is not None:
            # 仅重建时刷新依赖控件（初始构建阶段 size_item 等尚未创建）
            self._update_size_visibility()
            self._update_preview()

    def _on_spec_changed(self, idx):
        self.spec = self._spec_keys[idx]
        self._update_size_visibility()
        self._update_preview()

    def _on_rotate_changed(self, checked):
        self.rotate = checked
        self._refresh_display_image()

    def _on_orientation_changed(self, idx):
        self.orientation = 'p' if idx == 0 else 'l'
        self._update_preview_frame_size()
        self._update_preview()

    def _on_size_changed(self, v):
        self.size_mm = v
        self.size_value.setText(f'{v}mm')
        self._update_preview()

    def _on_margin_changed(self, v):
        self.margin_mm = v
        self.margin_value.setText(f'{v}mm')
        self._update_preview()

    def _refresh_display_image(self):
        if self.original_img is None:
            return
        img = self.original_img
        if self.rotate:
            img = img.rotate(90, expand=True)
        self.display_pixmap = pil_to_pixmap(img)
        self._update_image_preview()
        self._update_preview()

    def _update_image_preview(self):
        """64px 缩略块内居中显示图片（文件卡左侧）。"""
        self.image_preview.setPixmap(self.display_pixmap.scaled(
            60, 60, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _update_preview(self):
        if self.display_pixmap is None:
            self.grid_stat.setText('0 × 0')
            self._show_preview_placeholder()
            return
        cell_w_mm, cell_h_mm = get_cell_size_mm(self.spec, self.size_mm, self.rotate)
        cols, rows = calculate_layout(self.orientation, self.margin_mm, cell_w_mm, cell_h_mm)

        self._clear_grid()
        if cols <= 0 or rows <= 0:
            self.grid_stat.setText('0 × 0')
            self._show_preview_placeholder()
            return

        pw = self.preview_frame.width()
        ph = self.preview_frame.height()
        cell_pixmap = cover_scale(self.display_pixmap, pw // cols, ph // rows)

        for i in range(rows * cols):
            cell = QLabel()
            cell.setPixmap(cell_pixmap)
            cell.setAlignment(Qt.AlignCenter)
            cell.setStyleSheet('background: white;')
            self.preview_grid.addWidget(cell, i // cols, i % cols)

        self.grid_stat.setText(f'{cols} × {rows}')

    def _on_generate(self):
        sku = self.sku_input.text().strip()
        if not sku:
            QMessageBox.warning(self, '提示', '请输入货号名称')
            return
        if self.original_img is None:
            QMessageBox.warning(self, '提示', '请先上传图片')
            return

        cell_w_mm, cell_h_mm = get_cell_size_mm(self.spec, self.size_mm, self.rotate)
        img = self.original_img
        if self.rotate:
            img = img.rotate(90, expand=True)

        output_dir = self.context.config_manager.get('static_folder', '')

        self.generate_btn.setEnabled(False)
        self.generate_btn.setText('生成中...')

        self.worker = LayoutWorker(
            img, sku, self.orientation, cell_w_mm, cell_h_mm, self.margin_mm, output_dir)
        self.worker.succeeded.connect(self._on_generate_success)
        self.worker.failed.connect(self._on_generate_failed)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_generate_success(self, filename):
        self.success_label.setText(f'{filename} 已生成')
        self.success_label.setVisible(True)

    def _on_generate_failed(self, msg):
        QMessageBox.critical(self, '生成失败', msg)

    def _on_worker_finished(self):
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText('生成打印 PDF')
