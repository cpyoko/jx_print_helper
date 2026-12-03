"""全局共享状态与跨页面信号。"""
from PySide6.QtCore import QObject, Signal

from core.inventory import InventoryStore


class AppContext(QObject):
    """承载全局配置、库存数据与当前解析结果，页面之间通过信号解耦通信。"""

    # 配置面板保存后触发
    config_changed = Signal()
    # 解析完成，携带汇总数据列表
    parse_finished = Signal(list)
    # 库存数据被其他页面修改（扣减等），库存页需刷新
    inventory_changed = Signal()
    # 跳转到排版工具页，携带货号（可为空）
    navigate_to_layout = Signal(str)
    # 跳转到库存管理页
    navigate_to_inventory = Signal()
    # 返回解析页
    navigate_to_parse = Signal()

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.inventory_store = InventoryStore()  # 全局库存数据
        self.summary_data = []   # 当前解析汇总结果
        self.current_sku = ''    # 当前选中的货号
