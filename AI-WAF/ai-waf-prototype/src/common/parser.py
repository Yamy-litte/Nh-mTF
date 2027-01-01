import html
import re
from urllib.parse import unquote
from typing import Dict

EXCLUDED_PAYLOAD_HEADERS = {
    "accept",
    "accept-encoding",
    "accept-language",
    "connection",
    "content-length",
    "host",
    "sec-ch-ua",
    "sec-ch-ua-mobile",
    "sec-ch-ua-platform",
    "sec-fetch-dest",
    "sec-fetch-mode",
    "sec-fetch-site",
    "sec-fetch-user",
}


def canonicalize_text(raw_text: str, max_depth: int = 2) -> str:
    """
    Chuẩn hóa chuỗi HTTP payload theo đúng đặc tả Mục 2.3.1:
    1. Giải mã URL đệ quy tối đa max_depth=2 vòng (chống double-encoding %2527).
    2. Giải mã HTML entities (ví dụ: &lt;script&gt; -> <script>).
    3. Loại bỏ ký tự null-byte (\x00).
    4. Chuyển về chữ thường (lowercase) và chuẩn hóa khoảng trắng liên tiếp.
    """
    if not raw_text:
        return ""

    text = raw_text
    for _ in range(max_depth):
        decoded = unquote(text)
        if decoded == text:
            break
        text = decoded

    text = html.unescape(text)
    text = text.replace("\x00", "")
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text


def build_raw_payload(
    method: str,
    path: str,
    query_string: str,
    body_text: str,
    headers: Dict[str, str],
) -> str:
    """
    Trích xuất và ghép nối 3 thành phần kiểm soát được bởi người dùng
    với các thẻ phân tách [URI], [BODY], [HDR].
    """
    uri_part = f"{path}?{query_string}" if query_string else path
    body_part = body_text.strip() if body_text else ""

    lower_headers = {k.lower(): v for k, v in headers.items()}
    hdr_items = [
        f"{name}: {value}"
        for name, value in lower_headers.items()
        if name not in EXCLUDED_PAYLOAD_HEADERS and value
    ]
    hdr_part = " | ".join(hdr_items)

    return f"[URI] {uri_part} [BODY] {body_part} [HDR] {hdr_part}".strip()
