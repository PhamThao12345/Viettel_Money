"""Đọc dữ liệu đầu vào và khai báo các kịch bản trình diễn."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent / "viettel_money_du_lieu_dau_vao.xlsx"
RAW_SHEET = "Du_lieu_tho_313"


def load_raw(source=DATA_FILE) -> pd.DataFrame:
    """Đọc sheet dữ liệu thô; file người dùng tải lên có thể là CSV hoặc Excel."""
    if str(getattr(source, "name", source)).lower().endswith(".csv"):
        return pd.read_csv(source)
    book = pd.ExcelFile(source)
    return pd.read_excel(book, sheet_name=RAW_SHEET if RAW_SHEET in book.sheet_names else 0)


# Mỗi kịch bản quay đồng hồ về ngay trước một giao dịch có thật trong bộ dữ liệu,
# nên kết quả trên màn hình đối chiếu được với Bảng 12 và Bảng 16 của báo cáo.
SCENARIOS = [
    {"id": "TX0050", "tc": "TC01", "title": "Giao dịch bình thường", "expect": "Normal"},
    {"id": "TX0202", "tc": "TC06", "title": "Khoản mua sắm cao bất thường", "expect": "Alert_Anomaly"},
    {"id": "TX0283", "tc": "TC02a", "title": "Rút cạn ví lúc 02:57", "expect": "Critical_Block"},
    {"id": "TX0188", "tc": "TC03a", "title": "Chạm mốc 80% ngân sách", "expect": "Warning_Budget"},
    {"id": "TX0231", "tc": "TC03b", "title": "Vượt 100% ngân sách", "expect": "Warning_Budget"},
    {"id": "TX0184", "tc": "TC07", "title": "Giao dịch đêm nhưng nhỏ", "expect": "Normal"},
]
