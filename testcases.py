"""13 ca kiểm thử của Bảng 16, dùng chung cho pytest và tab Kiểm thử trên giao diện."""
from __future__ import annotations

import pandas as pd

from engine import ALERT, CRITICAL, NORMAL, WARNING, Params, clean_transactions, detect_anomalies_and_budget, pct, vnd


def _budget_edge(bill: int) -> pd.Series:
    df = pd.DataFrame([
        {"transaction_id": "S1", "timestamp": pd.Timestamp("2026-11-10 09:00"), "category": "Mua sắm",
         "amount": 6_800_000, "balance_before": 20_000_000},
        {"transaction_id": "S2", "timestamp": pd.Timestamp("2026-11-12 09:45"), "category": "Hóa đơn",
         "amount": bill, "balance_before": 13_200_000},
    ])
    return detect_anomalies_and_budget(df).iloc[1]


def _rejected(row: pd.DataFrame) -> bool:
    """Đúng nếu Hàm 2 từ chối bản ghi bằng ValueError."""
    try:
        detect_anomalies_and_budget(row)
    except ValueError:
        return True
    return False


def run_test_cases(raw: pd.DataFrame) -> pd.DataFrame:
    clean, errors = clean_transactions(raw)
    res = detect_anomalies_and_budget(clean, Params()).set_index("transaction_id")
    err = errors.set_index("transaction_id")
    rows = []

    def add(code, desc, given, expected, actual, ok):
        rows.append({"Mã": code, "Mô tả": desc, "Đầu vào": given, "Kỳ vọng": expected,
                     "Thực tế": actual, "Kết quả": "Đạt" if ok else "Không đạt"})

    def add_tx(code, desc, tx, status, notify, extra=None):
        r = res.loc[tx]
        ok = r["alert_status"] == status and r["notify"] == notify and (extra is None or bool(extra(r)))
        z = "chưa có" if pd.isna(r["z_score"]) else f"{r['z_score']:.2f}".replace(".", ",")
        add(code, desc,
            f"{tx}: {r['category']} {vnd(r['amount'])}đ lúc {r['timestamp']:%H:%M %d/%m}; "
            f"Z = {z}; R_drain = {pct(r['r_drain'], 2)}; Uₜ = {pct(r['u_t'], 2)}",
            f"{status}, notify = {notify}", f"{r['alert_status']}, notify = {r['notify']}", ok)

    add_tx("TC01", "Bình thường, ban ngày", "TX0050", NORMAL, 0)
    add_tx("TC02a", "Rút cạn số dư ban đêm (1)", "TX0283", CRITICAL, 1, lambda r: r["held"] == 1)
    add_tx("TC02b", "Rút cạn số dư ban đêm (2)", "TX0294", CRITICAL, 1, lambda r: r["held"] == 1)
    add_tx("TC03a", "Biên: vượt mốc 80%", "TX0188", WARNING, 1, lambda r: r["crossed_warning"] == 1)
    add_tx("TC03b", "Biên: vượt mốc 100%", "TX0231", WARNING, 1, lambda r: r["crossed_limit"] == 1)

    for code, bill, status, label in [("TC03c", 1_200_000, WARNING, "đúng 80,0%"),
                                      ("TC03d", 1_199_999, NORMAL, "79,99999%")]:
        got = _budget_edge(bill)["alert_status"]
        add(code, f"Biên tổng hợp: lũy kế {label}", f"6.800.000đ + hóa đơn {vnd(bill)}đ", status, got, got == status)

    for code, desc, tx, kind in [("TC04a", "Lỗi: số tiền bằng 0", "ERR01", "Amount_Zero"),
                                 ("TC04b", "Lỗi: số tiền âm", "ERR02", "Amount_Negative"),
                                 ("TC05a", "Lỗi: số tiền vượt số dư", "ERR07", "Invalid_Balance")]:
        got = err.loc[tx, "error_type"]
        rejected = _rejected(errors[errors["transaction_id"] == tx])
        add(code, desc, f"{tx}: {vnd(err.loc[tx, 'amount'])}đ, số dư {vnd(err.loc[tx, 'balance_before'])}đ",
            f"{kind}; Hàm 2 báo ValueError",
            f"{got}; {'Hàm 2 báo ValueError' if rejected else 'Hàm 2 không chặn'}", got == kind and rejected)

    over = pd.DataFrame([{"transaction_id": "S3", "timestamp": pd.Timestamp("2026-11-15 10:00"),
                          "category": "Mua sắm", "amount": 3_200_000, "balance_before": 2_500_000}])
    rejected = _rejected(over)
    add("TC05b", "Lỗi tổng hợp: vượt số dư", "Mua sắm 3.200.000đ, số dư 2.500.000đ", "ValueError",
        "ValueError" if rejected else "Không chặn", rejected)

    add_tx("TC06", "Giá trị bất thường ban ngày", "TX0202", ALERT, 1)
    add_tx("TC07", "Giao dịch đêm nhưng nhỏ", "TX0184", NORMAL, 0)
    return pd.DataFrame(rows)
