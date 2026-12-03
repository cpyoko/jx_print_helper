"""订单汇总：从 OCR 结果或 Excel 提取 SKU 汇总。"""
import re
from datetime import datetime

from bs4 import BeautifulSoup
from openpyxl import load_workbook


def extract_skc_from_info(info_text: str):
    """从商品信息中提取 SKC。"""
    match = re.search(r'SKC[：:](\d+)', info_text)
    return match.group(1) if match else None


def extract_ship_dates_from_info(info_text: str):
    """从商品信息中提取要求发货时间。"""
    pattern = r'要求发货时间[：:](\d{4}-\d{2}-\d{2} \d{2}:\d{2})'
    return re.findall(pattern, info_text)


def get_nearest_ship_date(dates):
    """获取最近的发货时间。"""
    if not dates:
        return None
    try:
        date_objs = [datetime.strptime(d, '%Y-%m-%d %H:%M') for d in dates]
        date_objs.sort()
        return date_objs[0].strftime('%Y-%m-%d %H:%M')
    except Exception:  # noqa: BLE001
        return dates[0] if dates else None


def calculate_remaining_time(ship_date_str: str):
    """计算剩余时间。"""
    if not ship_date_str:
        return None
    try:
        ship_date = datetime.strptime(ship_date_str, '%Y-%m-%d %H:%M')
        now = datetime.now()
        delta = ship_date - now
        if delta.total_seconds() < 0:
            return "已过期"
        days = delta.days
        hours, remainder = divmod(delta.seconds, 3600)
        minutes, _ = divmod(remainder, 60)
        if days > 0:
            return f"{days}天{hours}小时"
        elif hours > 0:
            return f"{hours}小时{minutes}分钟"
        else:
            return f"{minutes}分钟"
    except Exception:  # noqa: BLE001
        return None


def extract_markup_from_ocr_response(payload):
    """把 OCR 接口返回归一化为可解析的 HTML/Markdown 字符串。"""
    if isinstance(payload, str):
        return payload

    if isinstance(payload, dict):
        for key in ('md_results', 'html_results', 'content', 'result'):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value
            if isinstance(value, list):
                parts = []
                for item in value:
                    if isinstance(item, str) and item.strip():
                        parts.append(item)
                    elif isinstance(item, dict):
                        for nested_key in ('content', 'html', 'md', 'text'):
                            nested_value = item.get(nested_key)
                            if isinstance(nested_value, str) and nested_value.strip():
                                parts.append(nested_value)
                                break
                if parts:
                    return "\n".join(parts)

    return None


def extract_summary(html):
    """从 OCR 结果中提取表格并按 SKU货号 汇总。返回 (result, error)。"""
    markup = extract_markup_from_ocr_response(html)
    if not markup:
        return None, "OCR 接口返回格式异常，未找到可解析内容"

    soup = BeautifulSoup(markup, "html.parser")
    tables = soup.find_all("table")

    summary = {}
    for table in tables:
        for tr in table.find_all("tr")[1:]:  # 跳过表头
            tds = [td.get_text(strip=True) for td in tr.find_all("td")]
            if len(tds) >= 7:
                product_info = tds[1]
                sku_id = tds[3]
                sku_code = tds[4]
                qty = tds[5]

                # 没有货号时用 SKC 代替
                if not sku_code or sku_code.strip() == '':
                    skc = extract_skc_from_info(product_info)
                    if skc:
                        sku_code = f"SKC-{skc}"

                if qty.isdigit() and sku_id.isdigit() and sku_code:
                    qty_num = int(qty)
                    ship_dates = extract_ship_dates_from_info(product_info)
                    ship_date = get_nearest_ship_date(ship_dates) if ship_dates else None

                    if sku_code in summary:
                        summary[sku_code]['总数量'] += qty_num
                        if ship_date:
                            summary[sku_code]['dates'].append(ship_date)
                    else:
                        summary[sku_code] = {
                            'SKUID': sku_id,
                            'SKU货号': sku_code,
                            '总数量': qty_num,
                            '要求发货时间': ship_date,
                            '剩余时间': calculate_remaining_time(ship_date) if ship_date else None,
                            'dates': [ship_date] if ship_date else []
                        }

    if not summary:
        return None, "未找到有效数据"

    result = []
    for item in summary.values():
        if item['dates']:
            nearest_date = get_nearest_ship_date(item['dates'])
            item['要求发货时间'] = nearest_date
            item['剩余时间'] = calculate_remaining_time(nearest_date) if nearest_date else None
        item.pop('dates', None)
        result.append(item)

    return result, None


def _summarize_rows(rows):
    """按表头定位列并按 SKU货号 汇总下单数量。返回 (result, error)。"""
    header = next(rows, None)
    if not header:
        return None, "Excel 文件为空"

    col_idx = {name: i for i, name in enumerate(header) if name is not None}

    def find_col(*names):
        """按候选名查找列索引，兼容不同导出格式的列名。"""
        for name in names:
            if name in col_idx:
                return col_idx[name]
        return None

    # 标准导出用 'SKU货号'/'SKU'，订单列表导出用 '货号'/'sku'/'商家SKU'
    sku_code_col = find_col('SKU货号', '货号')
    qty_col = find_col('下单数量')
    sku_col = find_col('SKU', 'sku', '商家SKU')
    if sku_code_col is None or qty_col is None:
        return None, "Excel 缺少 'SKU货号' 或 '下单数量' 列"

    summary = {}
    for row in rows:
        if row is None:
            continue
        sku_code = row[sku_code_col] if sku_code_col < len(row) else None
        qty = row[qty_col] if qty_col < len(row) else None
        if sku_code is None or qty is None:
            continue
        try:
            qty = int(qty)
        except (ValueError, TypeError):
            continue

        key = str(sku_code)
        skuid = ''
        if sku_col is not None and sku_col < len(row) and row[sku_col] is not None:
            skuid = str(row[sku_col])

        if key in summary:
            summary[key]['总数量'] += qty
        else:
            summary[key] = {
                'SKU货号': key,
                'SKUID': skuid,
                '总数量': qty,
                '要求发货时间': None,
                '剩余时间': None,
            }
    return list(summary.values()), None


def _parse_excel_mode(file_path: str, read_only: bool):
    """以指定模式加载工作簿并汇总，返回 (result, error)。"""
    try:
        wb = load_workbook(file_path, read_only=read_only, data_only=True)
        result, error = _summarize_rows(wb.active.iter_rows(values_only=True))
        wb.close()
        return result, error
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def parse_excel(file_path: str):
    """解析订单 Excel，按 SKU货号 汇总下单数量。返回 (result, error)。

    兼容两类文件：
    - 标准 TikTok 导出（'SKU货号'/'SKU'/'下单数量' 列）
    - 订单列表导出（'货号'/'sku' 等列名）。此类文件常缺失默认样式且
      sheet 维度元数据损坏（如声明为 A1:A1），read_only 模式下 openpyxl
      只能读出表头首格，因此读不到数据时回退普通模式重读。
    """
    result, error = _parse_excel_mode(file_path, read_only=True)
    if not result:
        result, error = _parse_excel_mode(file_path, read_only=False)
    return result, error
