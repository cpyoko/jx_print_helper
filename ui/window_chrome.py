"""窗口外观：macOS 隐藏式标题栏 + 可拖动背景区。

apply_mac_hidden_titlebar 让系统标题栏变透明并隐藏标题文字，
红绿灯按钮保留（拖动/缩放/全屏等系统行为不受影响），内容顶到窗口上沿，
与设计稿一致。非 macOS 或非 cocoa 平台（如离屏测试）自动跳过。

DragSurface 是「按下即拖动窗口」的容器：侧栏与顶栏的空白背景可拖窗口，
按钮等子控件照常点击不受影响。
"""
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget


class DragSurface(QWidget):
    """背景可拖动窗口的容器控件。"""

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemMove()
        super().mousePressEvent(event)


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
