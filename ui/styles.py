"""全局 QSS 样式 —— 暖纸白（Warm Paper）浅色工业控制台风。

对应设计稿「智能拣货 · UI 重设计」/「暖纸白」配色方案：
- 画布 #F4F1EA / 侧栏 #EAE4D8 / 卡片与输入 #FFFFFF / 表头 #F7F4ED
- 描边 #DDD6C7（次级 #C9C0AE）
- 强调 #A9621B（焦糖琥珀，主按钮为深底白字）、浅底 #F3E3CC、边 #DCC49B
- 文字：主 #26221C / 正文 #4A443A / 三级 #6E6659 / 次要 #7A7266 / 辅助 #8A8173
- 状态：成功 #2F7D5B（底 #E3F1E9）、危险 #BA3F34（底 #F8E9E7）、警告 #A9621B
- 中文 PingFang SC / Noto Sans SC；货号与所有数值、路径使用等宽字体
"""

# 供 Python 侧复用的色值（表格前景色、序号列等无法走 QSS 的地方）。
PALETTE = {    'canvas': '#F4F1EA',
    'sidebar': '#EAE4D8',
    'card': '#FFFFFF',
    'surface': '#F7F4ED',
    'border': '#DDD6C7',
    'border_strong': '#C9C0AE',
    'accent': '#A9621B',
    'accent_bg': '#F3E3CC',
    'accent_border': '#DCC49B',
    'text': '#26221C',
    'text_body': '#4A443A',
    'text_3': '#6E6659',
    'muted': '#7A7266',
    'muted_light': '#8A8173',
    'disabled': '#A79E8E',
    'success': '#2F7D5B',
    'success_bg': '#E3F1E9',
    'success_border': '#BFDCCB',
    'danger': '#BA3F34',
    'danger_bg': '#F8E9E7',
    'danger_border': '#E9C9C4',
    'warn_bg': '#F6E7D0',
    'info': '#4E7C96',
    'info_bg': '#E4EEF3',
    'info_border': '#C9DCE6',
    'grid_gap': '#E9E3D6',
}

# ---------- 字体解析 ----------
# 设计稿字体：界面 Noto Sans SC / 数字与货号 Geist Mono；
# 本机缺字体时按顺序回退（中文 PingFang SC → Microsoft YaHei；
# 等宽 SF Mono → Menlo（macOS）/ Cascadia Mono → Consolas（Windows））。
from PySide6.QtGui import QFontDatabase  # noqa: E402

import ui.icons as icons  # noqa: E402  （QSpinBox 细线箭头 PNG 由 icons 生成）

_SANS_TOP = None
_MONO_TOP = None
_SANS_BASE = '"PingFang SC", "Noto Sans SC", "Microsoft YaHei", "Helvetica Neue", sans-serif'
_MONO_BASE = '"SF Mono", "Menlo", "JetBrains Mono", "Consolas", "Courier New", monospace'
SANS = _SANS_BASE
MONO = _MONO_BASE


def _first_installed(families, *names):
    for name in names:
        if name in families:
            return name
    return None


def mono_font_family():
    """QFont 用等宽字体族名：Geist Mono 缺失时 macOS 回退 Menlo、Windows 回退 Consolas。"""
    if _MONO_TOP:
        return _MONO_TOP
    families = set(QFontDatabase.families())
    for name in ('Menlo', 'Cascadia Mono', 'Consolas', 'Courier New'):
        if name in families:
            return name
    return QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont).family()


def build_palette():
    """应用级暖色调色板。

    QSS 只能约束被规则命中的控件；表头、斑马纹、视口底色、占位符、选中态等
    原生绘制取的是 QPalette 角色色。统一换成暖纸白系，避免某些平台/样式下
    QSS 未覆盖处露出系统灰（Windows 默认窗口色 #F0F0F0 等）。
    """
    from PySide6.QtGui import QColor, QPalette

    p = QPalette()
    roles = {
        QPalette.Window: PALETTE['canvas'],
        QPalette.WindowText: PALETTE['text'],
        QPalette.Base: PALETTE['card'],
        QPalette.AlternateBase: PALETTE['surface'],
        QPalette.Text: PALETTE['text'],
        QPalette.Button: PALETTE['card'],
        QPalette.ButtonText: PALETTE['text'],
        QPalette.ToolTipBase: PALETTE['card'],
        QPalette.ToolTipText: PALETTE['text'],
        QPalette.PlaceholderText: PALETTE['muted_light'],
        QPalette.Highlight: PALETTE['accent_bg'],
        QPalette.HighlightedText: PALETTE['text'],
        QPalette.Link: PALETTE['accent'],
        QPalette.BrightText: '#FFFFFF',
        QPalette.Light: '#FFFFFF',
        QPalette.Midlight: PALETTE['surface'],
        QPalette.Mid: PALETTE['border'],
        QPalette.Dark: PALETTE['border_strong'],
        QPalette.Shadow: PALETTE['text_body'],
    }
    for role, color in roles.items():
        p.setColor(role, QColor(color))
    return p


def init_fonts():
    """QApplication 创建后调用：绘制箭头资源、按已装字体调整字体栈并重建全局 QSS。"""
    global SANS, MONO, GLOBAL_QSS, _SANS_TOP, _MONO_TOP
    icons.draw_arrows()  # QPixmap 需要 QApplication，只能在此时绘制
    families = set(QFontDatabase.families())
    _SANS_TOP = _first_installed(
        families, 'Noto Sans SC', 'Source Han Sans SC', 'Source Han Sans CN')
    _MONO_TOP = _first_installed(
        families, 'Geist Mono', 'JetBrains Mono', 'SF Mono', 'Menlo',
        'Cascadia Mono', 'Consolas')
    SANS = f'"{_SANS_TOP}", {_SANS_BASE}' if _SANS_TOP else _SANS_BASE
    MONO = f'"{_MONO_TOP}", {_MONO_BASE}' if _MONO_TOP else _MONO_BASE
    GLOBAL_QSS = _build_qss()


def _build_qss():
    ARROWS = icons.arrow_paths()
    return f"""
    * {{
        font-family: {SANS};
        font-size: 13px;
        color: #26221C;
    }}

    QMainWindow, QWidget#root, QWidget#mainArea, QStackedWidget, QWidget#page {{
        background: #F4F1EA;
    }}

    QToolTip {{
        background: #26221C;
        color: #F4F1EA;
        border: none;
        padding: 6px 9px;
        border-radius: 4px;
        font-size: 11px;
    }}

    /* ================= 左侧栏 ================= */
    QWidget#sidebar {{
        background: #EAE4D8;
        border-right: 1px solid #DDD6C7;
    }}

    QLabel#brandMark {{
        background: #A9621B;
        color: #FFFFFF;
        font-size: 16px;
        font-weight: bold;
        border-radius: 9px;
        min-width: 34px;
        max-width: 34px;
        min-height: 34px;
        max-height: 34px;
        qproperty-alignment: AlignCenter;
    }}

    QLabel#brandName {{
        font-size: 15px;
        font-weight: 600;
        color: #26221C;
    }}

    QWidget#hDivider {{
        background: #DDD6C7;
    }}

    QPushButton#navBtn {{
        background: transparent;
        border: none;
        border-left: 3px solid transparent;
        border-radius: 6px;
        color: #7A7266;
        font-size: 12px;
        font-weight: 500;
        text-align: left;
        padding: 10px 12px 10px 12px;
    }}

    QPushButton#navBtn:hover {{
        background: #E2DACB;
        color: #26221C;
    }}

    QPushButton#navBtn:checked {{
        background: #F3E3CC;
        border-left: 3px solid #A9621B;
        color: #A9621B;
        font-weight: 700;
    }}

    QWidget#statusCard {{
        background: #F7F4ED;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
    }}

    QLabel#statusCardTitle {{
        font-size: 11px;
        font-weight: 600;
        color: #4A443A;
    }}

    QLabel#statusDot {{
        background: #2F7D5B;
        border-radius: 4px;
        min-width: 7px;
        max-width: 7px;
        min-height: 7px;
        max-height: 7px;
    }}

    /* ================= 顶栏 ================= */
    QWidget#topbar {{
        background: #FFFFFF;
        border-bottom: 1px solid #DDD6C7;
    }}

    QLabel#breadcrumbCurrent {{
        font-size: 12px;
        font-weight: 600;
        color: #26221C;
    }}

    /* ================= 按钮 ================= */
    QPushButton {{
        background: #FFFFFF;
        color: #4A443A;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        padding: 8px 14px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background: #F7F4ED;
        border-color: #C9C0AE;
        color: #A9621B;
    }}

    QPushButton:pressed {{
        background: #EFEBE2;
    }}

    QPushButton:disabled {{
        background: #FFFFFF;
        color: #A79E8E;
        border-color: #E3DED2;
    }}

    QPushButton#headerBtn {{
        background: #F7F4ED;
    }}

    /* 无边框窗口的右上角窗口按钮：透明底 + 轻悬浮反馈 */
    QPushButton#winMinBtn, QPushButton#winMaxBtn, QPushButton#winCloseBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        padding: 0px;
    }}

    QPushButton#winMinBtn:hover, QPushButton#winMaxBtn:hover {{
        background: #EFEAE0;
    }}

    QPushButton#winCloseBtn:hover {{
        background: #F3DAD6;
    }}

    QPushButton#winMinBtn:pressed, QPushButton#winMaxBtn:pressed {{
        background: #E5DDCB;
    }}

    QPushButton#winCloseBtn:pressed {{
        background: #EBC9C3;
    }}

    QPushButton#backBtn {{
        background: #FFFFFF;
        color: #4A443A;
    }}

    QPushButton#primary {{
        background: #A9621B;
        color: #FFFFFF;
        border: 1px solid #A9621B;
        padding: 10px 16px;
    }}

    QPushButton#primary:hover {{
        background: #92520F;
        border-color: #92520F;
        color: #FFFFFF;
    }}

    QPushButton#primary:pressed {{
        background: #7C440B;
        border-color: #7C440B;
    }}

    QPushButton#primary:disabled {{
        background: #DCC49B;
        color: #FBF9F4;
        border-color: #DCC49B;
    }}

    /* 危险操作：浅红底 + 深红字 */
    QPushButton#danger {{
        background: #F8E9E7;
        color: #BA3F34;
        border: 1px solid #E9C9C4;
    }}

    QPushButton#danger:hover {{
        background: #F1D9D5;
        border-color: #BA3F34;
        color: #9A3128;
    }}

    QPushButton#danger:pressed {{
        background: #EBC9C3;
    }}

    /* ================= 输入控件 ================= */
    QLineEdit, QComboBox, QSpinBox {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        padding: 8px 12px;
        color: #26221C;
        selection-background-color: #F3E3CC;
        selection-color: #26221C;
    }}

    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border-color: #A9621B;
        background: #FFFFFF;
    }}

    QComboBox::drop-down {{
        border: none;
        width: 22px;
    }}

    QComboBox QAbstractItemView {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        selection-background-color: #F3E3CC;
        selection-color: #A9621B;
        outline: none;
    }}

    /* QSpinBox：对齐设计稿「解析范围」——38px 高、等宽值、灰显特殊值、细线小箭头 */
    QSpinBox {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        padding: 4px 10px;
        min-height: 28px;
        color: #26221C;
        font-family: {MONO};
        font-size: 13px;
        font-weight: 500;
        selection-background-color: #F3E3CC;
        selection-color: #26221C;
    }}

    QSpinBox[specialValue="true"] {{
        color: #7A7266;
        font-family: {SANS};
        font-size: 12px;
        font-weight: normal;
    }}

    QSpinBox::up-button, QSpinBox::down-button {{
        background: transparent;
        border: none;
        width: 16px;
    }}

    QSpinBox::up-button:hover, QSpinBox::down-button:hover {{
        background: #F7F4ED;
        border-radius: 4px;
    }}

    QSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        right: 2px;
        top: 3px;
    }}

    QSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        right: 2px;
        bottom: 3px;
    }}

    QSpinBox::up-arrow {{
        image: url('{ARROWS['arrow_up']}');
    }}

    QSpinBox::up-arrow:hover, QSpinBox::up-arrow:pressed {{
        image: url('{ARROWS['arrow_up_hover']}');
    }}

    QSpinBox::down-arrow {{
        image: url('{ARROWS['arrow_down']}');
    }}

    QSpinBox::down-arrow:hover, QSpinBox::down-arrow:pressed {{
        image: url('{ARROWS['arrow_down_hover']}');
    }}

    QListWidget {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
        padding: 4px;
        color: #26221C;
    }}

    QDialog {{
        background: #FFFFFF;
    }}

    QCheckBox {{
        color: #4A443A;
        font-size: 12px;
        spacing: 8px;
    }}

    QCheckBox::indicator {{
        width: 15px;
        height: 15px;
        border: 1px solid #C9C0AE;
        border-radius: 3px;
        background: #FFFFFF;
    }}

    QCheckBox::indicator:checked {{
        background: #A9621B;
        border: 1px solid #A9621B;
    }}

    QCheckBox::indicator:hover {{
        border-color: #A9621B;
    }}

    /* ================= 卡片与上传区 ================= */
    QFrame#card {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
    }}

    QWidget#cardHeader {{
        border-bottom: 1px solid #DDD6C7;
    }}

    QLabel#cardStep {{
        font-family: {MONO};
        font-size: 10px;
        font-weight: 700;
        color: #A9621B;
    }}

    QLabel#cardTitle {{
        font-size: 12px;
        font-weight: 600;
        color: #26221C;
    }}

    QLabel#cardHint {{
        font-family: {MONO};
        font-size: 9px;
        color: #8A8173;
    }}

    QFrame#uploadBox {{
        border: 1px dashed #C9C0AE;
        border-radius: 8px;
        background: #FBF9F4;
    }}

    QLabel#uploadIcon {{
        font-size: 26px;
    }}

    QLabel#uploadTitle {{
        font-size: 12px;
        font-weight: 600;
        color: #26221C;
    }}

    QLabel#uploadSubtitle {{
        font-size: 10px;
        color: #8A8173;
    }}

    QLabel#selectedFile {{
        background: #E3F1E9;
        border: 1px solid #BFDCCB;
        border-radius: 6px;
        padding: 10px 12px;
        font-size: 11px;
        color: #2F7D5B;
    }}

    QLabel#scopeLabel {{
        font-size: 10px;
        color: #7A7266;
    }}

    /* ================= 空态 / 统计 ================= */
    /* 空态：白底浅色卡片（设计规范「空态示例」3:704），内容居中、纯提示无按钮 */
    QWidget#emptyCard {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
    }}

    QLabel#emptyTitle {{
        font-size: 14px;
        font-weight: 600;
        color: #4A443A;
    }}

        QLabel#loadingText {{
        font-size: 13px;
        color: #7A7266;
    }}

    QWidget#statBox, QFrame#statBox {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
    }}

    QLabel#statValue {{
        font-family: {MONO};
        font-size: 26px;
        font-weight: 700;
        color: #A9621B;
    }}

    QLabel#statLabel {{
        font-size: 11px;
        color: #7A7266;
    }}

    /* ================= 表格 ================= */
    QTableWidget {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 8px;
        gridline-color: #DDD6C7;
        color: #26221C;
        alternate-background-color: #F7F4ED;
        selection-background-color: #F3E3CC;
        selection-color: #26221C;
    }}

QTableWidget::item {{
    padding: 4px;
    border: none;
    border-bottom: 1px solid #F0ECE3;
}}

    QTableWidget::item:hover {{
        background: #FBF9F4;
    }}

    QHeaderView {{
        background: #F7F4ED;
    }}

    QHeaderView::section {{
        background: #F7F4ED;
        color: #6E6659;
        font-weight: 600;
        font-size: 11px;
        padding: 10px 12px;
        border: none;
        border-bottom: 1px solid #DDD6C7;
    }}

    QTableCornerButton::section {{
        background: #F7F4ED;
        border: none;
        border-bottom: 1px solid #DDD6C7;
    }}

    /* 表格内行编辑器：减小内边距，避免列宽按文本计算时编辑内容显示不全 */
    QTableWidget QLineEdit {{
        padding: 2px 6px;
        border-radius: 4px;
        border: 1px solid #A9621B;
        background: #FFFFFF;
        color: #26221C;
    }}

    QPushButton#tableAction {{
        padding: 5px 10px;
        font-size: 11px;
    }}

    QLabel#previewPlaceholder {{
        background: #F7F4ED;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        color: #8A8173;
        font-size: 11px;
    }}

    /* ================= 分段控件 / 数值 ================= */
    QWidget#segmentContainer {{
        background: #F4F1EA;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
    }}

    QPushButton#segmentBtn {{
        background: transparent;
        border: 1px solid transparent;
        border-radius: 4px;
        color: #7A7266;
        font-size: 11px;
        font-weight: 500;
        padding: 7px 10px;
    }}

    QPushButton#segmentBtn:hover {{
        color: #26221C;
    }}

    QPushButton#segmentBtn:checked {{
        background: #F3E3CC;
        color: #A9621B;
        border-color: #DCC49B;
        font-weight: 700;
    }}

    QLabel#settingValue {{
        font-family: {MONO};
        font-size: 11px;
        color: #A9621B;
        background: #F3E3CC;
        padding: 3px 8px;
        border-radius: 4px;
    }}

    QLabel#successMessage {{
        background: #E3F1E9;
        border: 1px solid #BFDCCB;
        color: #2F7D5B;
        padding: 10px 12px;
        border-radius: 6px;
        font-size: 11px;
    }}

    QLabel#imagePreview {{
        border: 1px solid #DDD6C7;
        border-radius: 6px;
    }}

    /* A4 预览：底色即 1px 间隙格线色，白纸格子贴上去形成浅灰网格 */
    QFrame#a4Preview {{
        background: #E9E3D6;
        border: 1px solid #C9C0AE;
        border-radius: 4px;
    }}

    QLabel#previewStat {{
        background: #A9621B;
        color: #FFFFFF;
        padding: 8px 16px;
        border-radius: 15px;
        font-family: {MONO};
        font-size: 12px;
        font-weight: 700;
    }}

        /* ================= 滑块 ================= */
    QSlider::groove:horizontal {{
        height: 5px;
        background: #DDD6C7;
        border-radius: 3px;
    }}

    QSlider::sub-page:horizontal {{
        background: #A9621B;
        border-radius: 3px;
    }}

    QSlider::handle:horizontal {{
        width: 16px;
        height: 16px;
        margin: -6px 0;
        background: #FFFFFF;
        border: 1px solid #A9621B;
        border-radius: 8px;
    }}

    QSlider::handle:horizontal:hover {{
        background: #F3E3CC;
    }}

    /* ================= 弹窗 / 排版页分组 ================= */
    QLabel#dialogTitle {{
        font-size: 16px;
        font-weight: 600;
        color: #26221C;
    }}

    QLabel#dialogHint {{
        font-size: 10px;
        color: #8A8173;
    }}

    QLabel#skuDisplay {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        padding: 12px;
        font-family: {MONO};
        font-size: 13px;
        color: #26221C;
    }}

    QPushButton#groupBtn {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        color: #6E6659;
        font-size: 11px;
        font-weight: 600;
        padding: 8px 4px;
    }}

    QPushButton#groupBtn:hover {{
        border-color: #A9621B;
        color: #A9621B;
    }}

    QPushButton#groupBtn:checked {{
        background: #F3E3CC;
        color: #A9621B;
        border-color: #DCC49B;
        font-weight: 700;
    }}

    QLabel#printHint {{
        font-size: 11px;
        color: #8A8173;
    }}

    /* ================= 开关（排版设置 A6/A7 显示） ================= */
    QCheckBox#switch {{
        color: #4A443A;
        font-size: 13px;
        spacing: 10px;
    }}
    QCheckBox#switch::indicator {{
        width: 38px;
        height: 22px;
        border-radius: 11px;
        background: #C9C0AE;
        border: none;
        image: none;
    }}
    QCheckBox#switch::indicator:checked {{
        background: #2F7D5B;
    }}
    QCheckBox#switch::indicator:hover {{
        background: #B5AB97;
    }}
    QCheckBox#switch::indicator:checked:hover {{
        background: #276A4D;
    }}

    /* ================= 滚动条 / 滚动区 ================= */
    QScrollArea {{
        background: transparent;
        border: none;
    }}

    /* 让滚动区 viewport / content 透明，露出页面暖纸白底 */
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}

    QScrollBar:vertical {{
        background: #F4F1EA;
        width: 10px;
        margin: 0;
        border: none;
    }}

    QScrollBar::handle:vertical {{
        background: #C9C0AE;
        border-radius: 5px;
        min-height: 30px;
    }}

    QScrollBar::handle:vertical:hover {{
        background: #A79E8E;
    }}

    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}

    QScrollBar:horizontal {{
        background: #F4F1EA;
        height: 10px;
        margin: 0;
        border: none;
    }}

    QScrollBar::handle:horizontal {{
        background: #C9C0AE;
        border-radius: 5px;
        min-width: 30px;
    }}

    QScrollBar::handle:horizontal:hover {{
        background: #A79E8E;
    }}

    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}

    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: transparent;
    }}

    /* ================= 结果态头部（设计稿第一屏） ================= */
    QLabel#resultTag {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        padding: 6px 14px;
        font-size: 12px;
        font-weight: 600;
        color: #4A443A;
    }}

        QLabel#badgeDanger {{
        background: #F8E9E7;
        border: 1px solid #E9C9C4;
        border-radius: 4px;
        padding: 4px 10px;
        font-size: 11px;
        font-weight: 600;
        color: #BA3F34;
    }}

    QLabel#badgeInfo {{
        background: #E4EEF3;
        border: 1px solid #C9DCE6;
        border-radius: 4px;
        padding: 4px 10px;
        font-size: 11px;
        font-weight: 600;
        color: #4E7C96;
    }}

            /* ================= 统计大卡 / 指标条 ================= */
    QLabel#metricLabel {{
        font-size: 12px;
        color: #7A7266;
    }}

    QLabel#metricValue {{
        font-family: {MONO};
        font-size: 28px;
        font-weight: 700;
        color: #26221C;
    }}

    QLabel#metricValueAccent {{
        font-family: {MONO};
        font-size: 28px;
        font-weight: 700;
        color: #A9621B;
    }}

    QLabel#metricValueSuccess {{
        font-family: {MONO};
        font-size: 28px;
        font-weight: 700;
        color: #2F7D5B;
    }}

            QWidget#metricDivider {{
        background: #E9E3D6;
        max-width: 1px;
    }}

    /* ================= 表格操作按钮 ================= */
    QPushButton#tableActionPrimary {{
        background: #F3E3CC;
        color: #A9621B;
        border: 1px solid #DCC49B;
        border-radius: 6px;
        padding: 5px 12px;
        font-size: 11px;
        font-weight: 600;
    }}

    QPushButton#tableActionPrimary:hover {{
        background: #EDD8B8;
        border-color: #A9621B;
    }}

    /* ================= 表尾说明 ================= */
    QLabel#footNote {{
        font-size: 11px;
        color: #8A8173;
    }}

    /* ================= 规格独立 chip（排版设置） ================= */
    QPushButton#chipBtn {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        color: #7A7266;
        font-size: 12px;
        font-weight: 500;
        padding: 8px 18px;
    }}

    QPushButton#chipBtn:hover {{
        border-color: #C9C0AE;
        color: #26221C;
    }}

    QPushButton#chipBtn:checked {{
        background: #F3E3CC;
        border: 1px solid #DCC49B;
        color: #A9621B;
        font-weight: 600;
    }}

    /* ================= A4 预览空态 / 文件卡 ================= */
    QLabel#a4Placeholder {{
        background: #FFFFFF;
        color: #C9C0AE;
        font-size: 34px;
        font-weight: 600;
    }}

    QLabel#fileThumb {{
        background: #F7F4ED;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        color: #7A7266;
        font-size: 10px;
        font-weight: 600;
        qproperty-alignment: AlignCenter;
    }}

    QLabel#fileName {{
        font-family: {MONO};
        font-size: 12px;
        font-weight: 600;
        color: #26221C;
    }}

    QLabel#fileSize {{
        font-family: {MONO};
        font-size: 10px;
        color: #8A8173;
    }}

    QPushButton#removeBtn {{
        background: #F8E9E7;
        border: 1px solid #E9C9C4;
        border-radius: 5px;
        color: #BA3F34;
        font-size: 11px;
        font-weight: 600;
        padding: 5px 10px;
    }}

    QPushButton#removeBtn:hover {{
        background: #F1D9D5;
        border-color: #BA3F34;
    }}

    QPushButton#iconBtn {{
        background: #F7F4ED;
        border: 1px solid #DDD6C7;
        border-radius: 14px;
        min-width: 26px;
        max-width: 26px;
        min-height: 26px;
        max-height: 26px;
        padding: 0;
    }}

    QPushButton#iconBtn:hover {{
        background: #EFEBE2;
        border-color: #C9C0AE;
    }}

    /* ================= 弹窗表单 ================= */
    QLabel#dialogFieldLabel {{
        font-size: 12px;
        font-weight: 500;
        color: #4A443A;
    }}

    QLabel#dialogCardLabel {{
        font-size: 11px;
        color: #8A8173;
    }}

    QLabel#skuAccent {{
        font-family: {MONO};
        font-size: 14px;
        font-weight: 700;
        color: #A9621B;
    }}

    QPushButton#groupNumBtn {{
        background: #FFFFFF;
        border: 1px solid #DDD6C7;
        border-radius: 6px;
        color: #7A7266;
        font-family: {MONO};
        font-size: 13px;
        font-weight: 600;
        min-height: 34px;
        padding: 6px 0;
    }}

    QPushButton#groupNumBtn:hover {{
        border-color: #C9C0AE;
        color: #26221C;
    }}

    QPushButton#groupNumBtn:checked {{
        background: #F3E3CC;
        border: 1px solid #DCC49B;
        color: #A9621B;
    }}
"""


GLOBAL_QSS = _build_qss()
