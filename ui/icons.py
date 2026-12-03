"""自绘线性图标：与设计稿一致的 1.5px 描边、圆角端点小图标。

所有图标用 QPainter 矢量绘制，颜色可指定，随主题（暖纸白）取色。
用法：btn.setIcon(icons.icon('doc'))
"""
import os
import tempfile

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

STROKE = 1.5

# ---------- QSpinBox 细线箭头资源（QSS 无法用 border 画可靠三角，改用 PNG） ----------

_ARROW_DIR = os.path.join(tempfile.gettempdir(), 'picking_ui_assets')

ARROW_SPECS = {
    'arrow_up': ('#8A8173', 'up'),
    'arrow_up_hover': ('#26221C', 'up'),
    'arrow_down': ('#8A8173', 'down'),
    'arrow_down_hover': ('#26221C', 'down'),
}


def arrow_paths() -> dict:
    """返回箭头 PNG 路径映射（纯路径计算，可在 QApplication 之前调用）。

    注意：路径会嵌入 QSS 的 url()，必须使用正斜杠——Windows 反斜杠在 QSS
    字符串中是转义符，会导致整张样式表解析失败、其后规则全部失效。
    """
    return {name: os.path.join(_ARROW_DIR, name + '.png').replace('\\', '/')
            for name in ARROW_SPECS}


def draw_arrows() -> None:
    """绘制 spinbox 上下细线 chevron PNG（需在 QApplication 创建后调用）。"""
    os.makedirs(_ARROW_DIR, exist_ok=True)
    for name, (color, direction) in ARROW_SPECS.items():
        pm = QPixmap(9, 6)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing)
        pen = QPen(QColor(color))
        pen.setWidthF(1.4)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        if direction == 'up':
            p.drawPolyline([QPointF(1, 4.6), QPointF(4.5, 1.4), QPointF(8, 4.6)])
        else:
            p.drawPolyline([QPointF(1, 1.4), QPointF(4.5, 4.6), QPointF(8, 1.4)])
        p.end()
        pm.save(os.path.join(_ARROW_DIR, name + '.png'), 'PNG')


def _pixmap(name: str, color: str, size: int) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(STROKE)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    # 统一在 24x24 的逻辑坐标系里画，再按 size 缩放
    p.scale(size / 24, size / 24)
    getattr(_Icon, name)(p)
    p.end()
    return pm


def icon(name: str, color: str = '#4A443A', size: int = 16) -> QIcon:
    """生成指定名称/颜色/尺寸的线性图标。"""
    return QIcon(_pixmap(name, color, size))


class _Icon:
    """各图标在 24x24 逻辑坐标内的绘制逻辑（仅描边）。"""

    @staticmethod
    def doc(p: QPainter):
        # 文档：折角页 + 两行内容
        path = QPainterPath()
        path.moveTo(6, 3.5)
        path.lineTo(14, 3.5)
        path.lineTo(18, 7.5)
        path.lineTo(18, 20.5)
        path.lineTo(6, 20.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(14, 3.5), QPointF(14, 7.5))
        p.drawLine(QPointF(18, 7.5), QPointF(14, 7.5))
        p.drawLine(QPointF(8.5, 12), QPointF(15.5, 12))
        p.drawLine(QPointF(8.5, 15.5), QPointF(13, 15.5))

    @staticmethod
    def grid(p: QPainter):
        # 2x2 网格
        for x, y in ((4, 4), (13.5, 4), (4, 13.5), (13.5, 13.5)):
            p.drawRoundedRect(QRectF(x, y, 6.5, 6.5), 1.5, 1.5)

    @staticmethod
    def box(p: QPainter):
        # 库存箱：立方体
        p.drawPolygon([QPointF(12, 3), QPointF(20, 7.5), QPointF(20, 16.5),
                       QPointF(12, 21), QPointF(4, 16.5), QPointF(4, 7.5)])
        p.drawLine(QPointF(4, 7.5), QPointF(12, 12))
        p.drawLine(QPointF(20, 7.5), QPointF(12, 12))
        p.drawLine(QPointF(12, 12), QPointF(12, 21))

    @staticmethod
    def gear(p: QPainter):
        # 齿轮：外圈 8 齿 + 中心圆
        import math
        cx, cy, r = 12, 12, 5.5
        for i in range(8):
            a = math.pi * 2 * i / 8
            x1 = cx + math.cos(a) * (r - 0.5)
            y1 = cy + math.sin(a) * (r - 0.5)
            x2 = cx + math.cos(a) * (r + 3.5)
            y2 = cy + math.sin(a) * (r + 3.5)
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        p.drawEllipse(QPointF(cx, cy), r, r)

    @staticmethod
    def arrow_right(p: QPainter):
        p.drawLine(QPointF(4, 12), QPointF(19, 12))
        p.drawPolyline([QPointF(13, 6), QPointF(19, 12), QPointF(13, 18)])

    @staticmethod
    def arrow_left(p: QPainter):
        p.drawLine(QPointF(20, 12), QPointF(5, 12))
        p.drawPolyline([QPointF(11, 6), QPointF(5, 12), QPointF(11, 18)])

    @staticmethod
    def download(p: QPainter):
        # 下载：箭头向下 + 底部托盘
        p.drawLine(QPointF(12, 4), QPointF(12, 14))
        p.drawPolyline([QPointF(7, 9.5), QPointF(12, 14.5), QPointF(17, 9.5)])
        p.drawPolyline([QPointF(4.5, 15.5), QPointF(4.5, 19), QPointF(19.5, 19),
                        QPointF(19.5, 15.5)])

    @staticmethod
    def printer(p: QPainter):
        # 打印机：机身 + 出纸
        p.drawRoundedRect(QRectF(5, 9, 14, 7), 1.5, 1.5)
        p.drawRect(QRectF(8, 4, 8, 5))
        p.drawRect(QRectF(8, 14, 8, 6))
        p.drawEllipse(QPointF(16.5, 12), 0.8, 0.8)

    @staticmethod
    def upload(p: QPainter):
        p.drawLine(QPointF(12, 15), QPointF(12, 5))
        p.drawPolyline([QPointF(7, 9.5), QPointF(12, 4.5), QPointF(17, 9.5)])
        p.drawPolyline([QPointF(4.5, 15.5), QPointF(4.5, 19), QPointF(19.5, 19),
                        QPointF(19.5, 15.5)])

    @staticmethod
    def search(p: QPainter):
        p.drawEllipse(QPointF(10.5, 10.5), 6, 6)
        p.drawLine(QPointF(15, 15), QPointF(19.5, 19.5))

    @staticmethod
    def close(p: QPainter):
        p.drawLine(QPointF(6.5, 6.5), QPointF(17.5, 17.5))
        p.drawLine(QPointF(17.5, 6.5), QPointF(6.5, 17.5))

    @staticmethod
    def image(p: QPainter):
        # 图片：圆角框 + 山形 + 太阳
        p.drawRoundedRect(QRectF(4, 4.5, 16, 15), 2, 2)
        p.drawEllipse(QPointF(9, 9.5), 1.6, 1.6)
        p.drawPolyline([QPointF(5.5, 17), QPointF(10, 12.5), QPointF(13.5, 16),
                        QPointF(16, 13.5), QPointF(19.5, 17)])

    @staticmethod
    def doc_check(p: QPainter):
        # 带对勾的文档（解析完成）
        path = QPainterPath()
        path.moveTo(6, 3.5)
        path.lineTo(14, 3.5)
        path.lineTo(18, 7.5)
        path.lineTo(18, 20.5)
        path.lineTo(6, 20.5)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(14, 3.5), QPointF(14, 7.5))
        p.drawLine(QPointF(18, 7.5), QPointF(14, 7.5))
        p.drawPolyline([QPointF(8.5, 14), QPointF(11, 16.5), QPointF(15.5, 11.5)])

    @staticmethod
    def plus(p: QPainter):
        p.drawLine(QPointF(12, 5), QPointF(12, 19))
        p.drawLine(QPointF(5, 12), QPointF(19, 12))

    @staticmethod
    def minus(p: QPainter):
        p.drawLine(QPointF(5, 12), QPointF(19, 12))

    @staticmethod
    def trash(p: QPainter):
        # 删除：垃圾桶
        p.drawLine(QPointF(4.5, 6.5), QPointF(19.5, 6.5))
        p.drawPolyline([QPointF(9, 6.5), QPointF(9, 4), QPointF(15, 4), QPointF(15, 6.5)])
        path = QPainterPath()
        path.moveTo(6.5, 6.5)
        path.lineTo(7.5, 20)
        path.lineTo(16.5, 20)
        path.lineTo(17.5, 6.5)
        p.drawPath(path)
        p.drawLine(QPointF(10.5, 10), QPointF(10.5, 16.5))
        p.drawLine(QPointF(13.5, 10), QPointF(13.5, 16.5))

    @staticmethod
    def excel(p: QPainter):
        # 表格：3x3 网格面板（用于导入 Excel）
        p.drawRoundedRect(QRectF(4, 4, 16, 16), 2, 2)
        p.drawLine(QPointF(4, 9.3), QPointF(20, 9.3))
        p.drawLine(QPointF(4, 14.6), QPointF(20, 14.6))
        p.drawLine(QPointF(9.3, 4), QPointF(9.3, 20))
        p.drawLine(QPointF(14.6, 4), QPointF(14.6, 20))

    @staticmethod
    def check(p: QPainter):
        p.drawPolyline([QPointF(5.5, 12.5), QPointF(10, 17), QPointF(18.5, 7.5)])

    @staticmethod
    def win_min(p: QPainter):
        p.drawLine(QPointF(5, 12), QPointF(19, 12))

    @staticmethod
    def win_max(p: QPainter):
        p.drawRect(QRectF(5.5, 5.5, 13, 13))

    @staticmethod
    def win_restore(p: QPainter):
        # 还原：后板只露右上两条边 + 前板完整矩形
        p.drawPolyline([QPointF(9.5, 4.5), QPointF(19.5, 4.5), QPointF(19.5, 14.5)])
        p.drawRect(QRectF(4.5, 9.5, 10, 10))

    @staticmethod
    def win_close(p: QPainter):
        p.drawLine(QPointF(5, 5), QPointF(19, 19))
        p.drawLine(QPointF(19, 5), QPointF(5, 19))
