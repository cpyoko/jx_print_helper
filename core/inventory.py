"""库存管理：库存数据的本地存储、Excel 导入与查询。

库存数据保存在 APP_DATA_DIR/inventory.json，页面上的修改直接写回该文件；
Excel 导入以"库存总表"为准做全量覆盖。
"""
import json
import os

from openpyxl import load_workbook

from core.config import APP_DATA_DIR

INVENTORY_PATH = os.path.join(APP_DATA_DIR, 'inventory.json')


class InventoryStore:
    """库存数据存取，供库存页与后续拣货联动共用。

    数据结构：items = [{'货号', '货架号', '数量', '备注'}, ...]
    同一货号可能对应多条记录（存放在多个货架）。
    """

    def __init__(self, path: str = INVENTORY_PATH):
        self.path = path
        self.items = []
        self.load()

    # ================= 存取 =================
    def load(self):
        if not os.path.exists(self.path):
            self.items = []
            return
        try:
            with open(self.path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.items = [item for item in data.get('items', []) if isinstance(item, dict)]
        except Exception as e:  # noqa: BLE001
            print(f'加载库存文件失败: {e}')
            self.items = []

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump({'items': self.items}, f, ensure_ascii=False, indent=2)

    # ================= 查询 =================
    def all_items(self):
        return list(self.items)

    def search(self, keyword: str):
        """按货号子串模糊匹配（不区分大小写），空关键词返回全部。"""
        kw = keyword.strip().lower()
        if not kw:
            return self.all_items()
        return [it for it in self.items if kw in str(it.get('货号', '')).lower()]

    def update_record(self, item: dict, **fields):
        """更新一条库存记录的字段（数量/货架号等）并保存。

        item 须是 items 中的记录对象（页面持有的是同一对象）。
        """
        if any(rec is item for rec in self.items):
            item.update(fields)
            self.save()
            return True
        return False

    # ================= 增删 =================
    def add_record(self, item: dict = None) -> dict:
        """新增一条记录（默认空行，置于列表开头便于立即编辑）并保存。"""
        record = item or {'货号': '', '货架号': '', '数量': 0, '备注': ''}
        self.items.insert(0, record)
        self.save()
        return record

    def remove_record(self, item: dict) -> bool:
        """按对象身份移除一条记录并保存。"""
        for i, rec in enumerate(self.items):
            if rec is item:
                del self.items[i]
                self.save()
                return True
        return False

    def clear(self):
        """清空全部库存记录并保存。"""
        self.items = []
        self.save()

    # ================= 查询 / 扣减（拣货页联动） =================
    def lookup(self, sku_code: str):
        """查询某货号的全部库存记录，返回 (records, 合计数量)。"""
        records = [it for it in self.items if (it.get('货号') or '').strip() == sku_code]
        return records, sum(r.get('数量', 0) for r in records)

    def deduct(self, demands):
        """按订单需求批量扣减库存并保存。

        demands: 解析汇总列表，每项含 'SKU货号' 与 '总数量'。
        同一货号多条记录按存储顺序依次扣减，不足的扣至 0。
        返回明细列表：[{'货号', '需求数量', '货架号', '扣减后库存', '缺口'}]
        """
        results = []
        for d in demands:
            code = (d.get('SKU货号') or '').strip()
            need = int(d.get('总数量') or 0)
            if not code or need <= 0:
                continue
            records, _ = self.lookup(code)
            remaining = need
            for rec in records:
                if remaining <= 0:
                    break
                avail = rec.get('数量', 0)
                take = min(avail, remaining)
                if take > 0:
                    rec['数量'] = avail - take
                    remaining -= take
            shelves = ' / '.join((r.get('货架号') or '-') for r in records)
            results.append({
                '货号': code,
                '需求数量': need,
                '货架号': shelves or '',
                '扣减后库存': sum(r.get('数量', 0) for r in records),
                '缺口': remaining,
            })
        self.save()
        return results

    # ================= Excel 导入 =================
    def import_excel(self, path: str):
        """导入库存 Excel，全量覆盖现有数据。

        兼容"库存总表"式协同表：货架号为合并单元格时向下沿用；
        列名映射：商品名称→货号、货架号、库存→数量（空值按 0）、备注。
        返回 (统计{'记录数','商品数'}, error)。
        """
        try:
            wb = load_workbook(path, data_only=True)
        except Exception as e:  # noqa: BLE001
            return None, str(e)

        ws = wb['库存总表'] if '库存总表' in wb.sheetnames else wb.active
        rows = list(ws.iter_rows(values_only=True))
        wb.close()
        if len(rows) < 2:
            return None, 'Excel 文件为空或没有数据行'

        header = [str(name).strip() if name is not None else '' for name in rows[0]]
        col = {name: i for i, name in enumerate(header)}

        def find(*names):
            for name in names:
                if name in col:
                    return col[name]
            return None

        shelf_col = find('货架号', '货架')
        name_col = find('商品名称', '货号', '商品')
        qty_col = find('库存', '数量')
        note_col = find('备注')
        if name_col is None or qty_col is None:
            return None, "Excel 缺少 '商品名称' 或 '库存' 列"

        def cell(row, i):
            return row[i] if i is not None and i < len(row) else None

        items = []
        shelf = ''
        for row in rows[1:]:
            # 货架号合并单元格：空值沿用上一个非空货架号
            raw_shelf = cell(row, shelf_col)
            if raw_shelf not in (None, ''):
                shelf = str(raw_shelf).strip()

            name = cell(row, name_col)
            if name in (None, ''):
                continue

            raw_qty = cell(row, qty_col)
            try:
                qty = int(float(raw_qty)) if raw_qty not in (None, '') else 0
            except (ValueError, TypeError):
                qty = 0

            note = cell(row, note_col)
            items.append({
                '货号': str(name).strip(),
                '货架号': shelf,
                '数量': qty,
                '备注': str(note).strip() if note not in (None, '') else '',
            })

        if not items:
            return None, '未找到有效库存数据'

        self.items = items
        self.save()
        return {'记录数': len(items), '商品数': len({it['货号'] for it in items})}, None
