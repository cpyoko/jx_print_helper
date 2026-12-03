"""排版核心：计算网格布局 + 生成可打印 PDF。"""
import os
import tempfile

from PIL import Image
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

A4_W_MM, A4_H_MM = 210, 297
A6_W_MM, A6_H_MM = 105, 148
A7_W_MM, A7_H_MM = 74, 105


def get_cell_size_mm(spec: str, size_mm: float, rotate: bool):
    """根据图片规格返回单元格尺寸 (宽mm, 高mm)。旋转时交换宽高。"""
    if spec == 'a7-p':
        w, h = A7_W_MM, A7_H_MM
    elif spec == 'a6-p':
        w, h = A6_W_MM, A6_H_MM
    else:  # square
        w, h = size_mm, size_mm
    return (h, w) if rotate else (w, h)


def calculate_layout(orientation: str, margin_mm: float, cell_w_mm: float, cell_h_mm: float):
    """计算 A4 页上可排布的列数、行数。"""
    if orientation == 'l':
        a4w, a4h = A4_H_MM, A4_W_MM
    else:
        a4w, a4h = A4_W_MM, A4_H_MM
    avail_w = a4w - margin_mm * 2
    avail_h = a4h - margin_mm * 2
    cols = int(avail_w // cell_w_mm)
    rows = int(avail_h // cell_h_mm)
    return cols, rows


def generate_layout_pdf(img, sku_code, orientation, cell_w_mm, cell_h_mm,
                        margin_mm, output_dir):
    """把图片按单元格尺寸排版生成 PDF。返回 (filename, error)。"""
    try:
        pdf_filename = f'{sku_code}.pdf'
        pdf_path = os.path.join(output_dir, pdf_filename)
        os.makedirs(output_dir, exist_ok=True)

        page_width, page_height = A4
        if orientation == 'l':
            page_width, page_height = landscape(A4)

        c = canvas.Canvas(pdf_path, pagesize=(page_width, page_height))

        avail_width = page_width - (margin_mm * mm * 2)
        avail_height = page_height - (margin_mm * mm * 2)
        cell_w = cell_w_mm * mm
        cell_h = cell_h_mm * mm

        cols = int(avail_width // cell_w)
        rows = int(avail_height // cell_h)

        if cols <= 0 or rows <= 0:
            return None, '图片尺寸太大，无法排版'

        total_content_width = cols * cell_w
        total_content_height = rows * cell_h
        offset_x = (page_width - total_content_width) / 2
        offset_y = (page_height - total_content_height) / 2

        # 按单元格比例 cover 裁切
        target_ratio = cell_w / cell_h
        src_w, src_h = img.size
        src_ratio = src_w / src_h if src_h > 0 else 1

        if abs(src_ratio - target_ratio) < 1e-4:
            cropped = img.convert('RGB')
        elif src_ratio > target_ratio:
            new_w = int(round(src_h * target_ratio))
            left = (src_w - new_w) // 2
            cropped = img.crop((left, 0, left + new_w, src_h)).convert('RGB')
        else:
            new_h = int(round(src_w / target_ratio))
            top = (src_h - new_h) // 2
            cropped = img.crop((0, top, src_w, top + new_h)).convert('RGB')

        # 300dpi 重采样
        px_per_mm = 300 / 25.4
        out_w_px = max(1, int(round(cell_w_mm * px_per_mm)))
        out_h_px = max(1, int(round(cell_h_mm * px_per_mm)))
        if cropped.size != (out_w_px, out_h_px):
            cropped = cropped.resize((out_w_px, out_h_px), Image.LANCZOS)

        temp_png = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        temp_png_path = temp_png.name
        cropped.save(temp_png_path, format='PNG', dpi=(300, 300))
        temp_png.close()

        bleed_pt = 0.15
        try:
            for row in range(rows):
                for col in range(cols):
                    x = offset_x + (col * cell_w)
                    y = page_height - offset_y - ((row + 1) * cell_h)
                    c.drawImage(
                        temp_png_path,
                        x - bleed_pt, y - bleed_pt,
                        width=cell_w + (bleed_pt * 2),
                        height=cell_h + (bleed_pt * 2),
                        preserveAspectRatio=False,
                        anchor='c')
            c.save()
        finally:
            try:
                os.unlink(temp_png_path)
            except Exception:  # noqa: BLE001
                pass

        return pdf_filename, None
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def ensure_blank_pdf(path):
    """确保存在一张空白 A4 PDF（用于分组打印间隔）。"""
    if os.path.exists(path):
        return
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    c = canvas.Canvas(path, pagesize=A4)
    c.showPage()
    c.save()
