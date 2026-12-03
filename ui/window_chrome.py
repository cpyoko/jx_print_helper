"""窗口外观：macOS 隐藏式标题栏 / Windows 无边框 + 可拖动背景区。

apply_mac_hidden_titlebar 让系统标题栏变透明并隐藏标题文字，
红绿灯按钮保留（拖动/缩放/全屏等系统行为不受影响），内容顶到窗口上沿，
与设计稿一致。非 macOS 或非 cocoa 平台（如离屏测试）自动跳过。

Windows 没有可定制的透明标题栏，改为无边框窗口（FramelessWindowHint）：
handle_win_native_event 在 WM_NCHITTEST 中划分缩放热区与顶栏「标题区」，
把拖动、双击最大化/还原、右键系统菜单、边缘缩放全部交还系统处理；
apply_windows_round_corners 在 Win11 下补上 DWM 圆角。

DragSurface 是「按下即拖动窗口」的容器：侧栏与顶栏的空白背景可拖窗口，
按钮等子控件照常点击不受影响。
"""
import ctypes
import sys

from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import QWidget

# ---------- Windows 原生命中测试（WM_NCHITTEST） ----------
_WM_NCHITTEST = 0x0084
_HTCLIENT = 1
_HTCAPTION = 2
_HTLEFT, _HTRIGHT, _HTTOP = 10, 11, 12
_HTTOPLEFT, _HTTOPRIGHT = 13, 14
_HTBOTTOM, _HTBOTTOMLEFT, _HTBOTTOMRIGHT = 15, 16, 17
_RESIZE_EDGE = 6  # 边缘缩放热区宽度（逻辑像素）


class DragSurface(QWidget):
    """背景可拖动窗口的容器控件。"""

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemMove()
        super().mousePressEvent(event)


def handle_win_native_event(window, msg_ptr, caption_zone=None, exclusions=()):
    """处理 Windows 原生消息（仅 win32 主窗口调用）。

    只接管 WM_NCHITTEST：返回 LRESULT 表示已处理，None 表示交回 Qt。
    - 四边 6px 热区返回缩放命中码，系统接管边缘拖拽缩放；
    - caption_zone（顶栏）除 exclusions 里的按钮外返回 HTCAPTION，从而获得
      系统级拖动、双击最大化/还原、右键系统菜单，以及最大化时下拉还原；
    - 其余返回 HTCLIENT，保持正常点击。
    """
    from ctypes import wintypes

    msg = wintypes.MSG.from_address(msg_ptr)
    if msg.message != _WM_NCHITTEST:
        return None

    pos = QCursor.pos()  # Qt 逻辑坐标（已含高 DPI 换算），与控件几何一致
    if not window.isEnabled():
        return _HTCLIENT

    local = window.mapFromGlobal(pos)
    width, height = window.width(), window.height()
    if not (0 <= local.x() < width and 0 <= local.y() < height):
        return None

    if not window.isMaximized() and not window.isFullScreen():
        left = local.x() < _RESIZE_EDGE
        right = local.x() >= width - _RESIZE_EDGE
        top = local.y() < _RESIZE_EDGE
        bottom = local.y() >= height - _RESIZE_EDGE
        if top and left:
            return _HTTOPLEFT
        if top and right:
            return _HTTOPRIGHT
        if bottom and left:
            return _HTBOTTOMLEFT
        if bottom and right:
            return _HTBOTTOMRIGHT
        if left:
            return _HTLEFT
        if right:
            return _HTRIGHT
        if top:
            return _HTTOP
        if bottom:
            return _HTBOTTOM

    if caption_zone is not None and caption_zone.isVisible():
        zone = QRect(caption_zone.mapToGlobal(QPoint(0, 0)), caption_zone.size())
        if zone.contains(pos):
            for widget in exclusions:
                if widget is None or not widget.isVisible():
                    continue
                rect = QRect(widget.mapToGlobal(QPoint(0, 0)), widget.size())
                if rect.contains(pos):
                    return _HTCLIENT
            return _HTCAPTION
    return _HTCLIENT


def apply_windows_round_corners(window):
    """win32：Windows 11 下给无边框窗口加 DWM 圆角；Win10 或异常时静默忽略。"""
    if sys.platform != 'win32':
        return False
    try:
        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        value = ctypes.c_int(2)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(window.winId())), 33,
            ctypes.byref(value), ctypes.sizeof(value))
        return True
    except Exception:  # noqa: BLE001  老系统缺该属性时保持默认直角
        return False


def apply_mac_hidden_titlebar(window):
    """macOS：隐藏原生标题文字并把内容延伸到标题栏区域之下。

    必须在窗口获得原生句柄后调用（show() 或 winId() 之后）。
    依赖 pyobjc-framework-Cocoa，缺失时静默降级为原生标题栏。
    """
    if sys.platform != 'darwin':
        return False
    if QGuiApplication.platformName() != 'cocoa':
        return False
    try:
        import objc
        from AppKit import (  # noqa: E402
            NSWindowTitleHidden,
            NSWindowStyleMaskFullSizeContentView,
        )

        # winId() 返回的是 QNSView，需经 view.window() 取到真正的 NSWindow
        ns_view = objc.objc_object(c_void_p=int(window.winId()))
        ns_window = ns_view.window()
        style = ns_window.styleMask() | NSWindowStyleMaskFullSizeContentView
        ns_window.setStyleMask_(style)
        ns_window.setTitlebarAppearsTransparent_(True)
        ns_window.setTitleVisibility_(NSWindowTitleHidden)
        return True
    except Exception:  # noqa: BLE001  pyobjc 不可用时保留原生标题栏
        return False
