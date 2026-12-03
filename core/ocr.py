"""GLM OCR 解析：读取本地 PDF 转 Base64 后调用布局解析接口。"""
import base64

import requests


def parse_local_pdf(file_path: str, api_key: str, api_url: str,
                    start_page: int = 1, end_page=None):
    """读取本地 PDF 并调用 GLM OCR 接口解析。

    返回 (result, error)，成功时 error 为 None。
    """
    try:
        with open(file_path, "rb") as pdf_file:
            pdf_bytes = pdf_file.read()
            base64_data = base64.b64encode(pdf_bytes).decode("utf-8")
            file_param = f"data:application/pdf;base64,{base64_data}"
    except FileNotFoundError:
        return None, f"错误：未找到本地文件 {file_path}"
    except Exception as e:  # noqa: BLE001
        return None, f"读取文件失败: {e}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "glm-ocr",
        "file": file_param,
        "start_page_id": start_page,
        "return_crop_images": False,
        "need_layout_visualization": False
    }
    if end_page is not None:
        payload["end_page_id"] = end_page

    try:
        response = requests.post(api_url, headers=headers, json=payload)
        if response.status_code == 200:
            return response.json(), None
        return None, f"请求失败，状态码: {response.status_code}, 错误信息: {response.text}"
    except Exception as e:  # noqa: BLE001
        return None, f"请求发生异常: {e}"
