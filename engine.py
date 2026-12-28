"""Lõi xử lý dữ liệu của tính năng "Cảnh báo giao dịch bất thường & Kiểm soát ngân sách".

Mô-đun này không phụ thuộc Streamlit, có thể chạy trong notebook hoặc pytest.
Luồng xử lý (mục 3.1.4 của báo cáo):
    làm sạch -> tính Z, R_drain, U_t -> xét quy tắc theo ưu tiên -> tạo thông báo
"""
from __future__ import annotations

import calendar
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

VALID_CATEGORIES = ["Ăn uống", "Mua sắm", "Hóa đơn", "Chuyển tiền"]
REQUIRED_COLUMNS = ["transaction_id", "timestamp", "category", "amount", "balance_before"]

NORMAL = "Normal"
WARNING = "Warning_Budget"
ALERT = "Alert_Anomaly"
CRITICAL = "Critical_Block"


@dataclass(frozen=True)
class Params:
    """Tham số người dùng (Bảng 9). Giá trị mặc định đúng theo báo cáo."""

    monthly_budget: float = 10_000_000
    z_threshold: float = 2.5
    drain_threshold: float = 0.70
    night_start: int = 0
    night_end: int = 5  # không gồm 05:00
    warning_level: float = 0.80
    min_history: int = 10

    def dict(self) -> dict:
        return asdict(self)


def vnd(x: float) -> str:
    """12698000 -> '12.698.000'."""
    return f"{x:,.0f}".replace(",", ".")


def pct(x: float, digits: int = 1) -> str:
    """0.8006 -> '80,1%' (dấu phẩy thập phân)."""
    return f"{x * 100:.{digits}f}%".replace(".", ",")


# --------------------------------------------------------------------------- #
# Bước 1. Làm sạch dữ liệu
# --------------------------------------------------------------------------- #
def clean_transactions(raw: pd.DataFrame, params: Params = Params()) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tách bản ghi lỗi khỏi dữ liệu tính toán.

    Mỗi dòng chỉ nhận lỗi đầu tiên gặp phải. Bản ghi lỗi không bị xóa mà được trả về
    kèm lý do để kiểm toán.

    Trả về (df_clean, df_errors).
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc: {', '.join(missing)}")

    df = raw.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df["balance_before"] = pd.to_numeric(df["balance_before"], errors="coerce")
    df["error_type"] = pd.Series(pd.NA, index=df.index, dtype="object")

    rules = [
        ("Missing_Value", df["amount"].isna() | df["category"].isna() | df["balance_before"].isna()),
        ("Invalid_Timestamp", df["timestamp"].isna()),
        ("Amount_Zero", df["amount"] == 0),
        ("Amount_Negative", df["amount"] < 0),
        ("Invalid_Category", ~df["category"].isin(VALID_CATEGORIES)),
        ("Invalid_Balance", df["amount"] > df["balance_before"]),
        ("Duplicate_ID", df.duplicated("transaction_id", keep="first")),
    ]
    for name, mask in rules:
        df.loc[mask & df["error_type"].isna(), "error_type"] = name

    errors = df[df["error_type"].notna()].reset_index(drop=True)
    clean = df[df["error_type"].isna()].drop(columns="error_type")
    clean = clean.sort_values("timestamp", kind="stable").reset_index(drop=True)
    return add_time_columns(clean, params), errors


def add_time_columns(d: pd.DataFrame, params: Params = Params()) -> pd.DataFrame:
    d = d.copy()
    d["date"] = d["timestamp"].dt.normalize()
    d["hour"] = d["timestamp"].dt.hour
    d["is_night"] = ((d["hour"] >= params.night_start) & (d["hour"] < params.night_end)).astype(int)
    return d


# --------------------------------------------------------------------------- #
# Bước 2. Ba chỉ số hành vi
# --------------------------------------------------------------------------- #
def compute_z_scores(d: pd.DataFrame, min_history: int = 10) -> pd.DataFrame:
    """Điểm Z trên ln(số tiền) trong cùng danh mục, chỉ dùng lịch sử TRƯỚC giao dịch.

    Trả về bảng cột n_hist, mu, sigma, z_score. Chưa đủ `min_history` giao dịch
    trước đó, hoặc sigma = 0, thì z_score là NaN.
    """
    ln_amount = np.log(d["amount"].astype(float))
    hist = ln_amount.groupby(d["category"])

    def past(s):
        # shift(1): giao dịch đang xét không tự kéo sigma lên để che chính nó
        return s.shift(1).expanding(min_periods=min_history)

    mu = hist.transform(lambda s: past(s).mean())
    sigma = hist.transform(lambda s: past(s).std(ddof=1))
    # Sai số số thực có thể khiến sigma của chuỗi hằng là ~1e-17 thay vì 0
    sigma = sigma.where(sigma > 1e-9)
    return pd.DataFrame(
        {"n_hist": hist.cumcount(), "mu": mu, "sigma": sigma, "z_score": (ln_amount - mu) / sigma}
    )


def compute_drain_ratio(d: pd.DataFrame) -> pd.Series:
    """R_drain = X_i / Balance_before_i."""
    if (d["balance_before"] <= 0).any():
        raise ValueError("Số dư trước giao dịch phải > 0 để tính R_drain.")
    return d["amount"] / d["balance_before"]


# --------------------------------------------------------------------------- #
# Bước 3-4. Phân loại và tạo thông báo
# --------------------------------------------------------------------------- #
def _validate(d: pd.DataFrame, p: Params) -> None:
    missing = [c for c in REQUIRED_COLUMNS if c not in d.columns]
    if missing:
        raise ValueError(f"Thiếu cột bắt buộc: {', '.join(missing)}")
    if d.empty:
        raise ValueError("Bảng giao dịch rỗng.")
    if p.monthly_budget <= 0:
        raise ValueError("Hạn mức tháng phải lớn hơn 0.")
    if not 0 < p.warning_level < 1:
        raise ValueError("Mốc cảnh báo phải nằm trong khoảng (0; 1).")
    if d[REQUIRED_COLUMNS].isna().any().any():
        raise ValueError("Dữ liệu còn giá trị thiếu hoặc thời điểm sai, cần làm sạch trước.")
    if (d["amount"] <= 0).any():
        raise ValueError("Số tiền phải lớn hơn 0.")
    if (d["balance_before"] <= 0).any():
        raise ValueError("Số dư trước giao dịch phải lớn hơn 0.")
    if (d["amount"] > d["balance_before"]).any():
        raise ValueError("Số tiền vượt quá số dư trước giao dịch.")


def build_message(r, p: Params) -> str:
    """Nội dung thông báo đẩy; chuỗi rỗng nếu giao dịch không cần thông báo."""
    parts = []
    if r["alert_status"] == CRITICAL:
        parts.append(
            f"Giao dịch {vnd(r['amount'])} đồng lúc {r['timestamp']:%H:%M} đang chờ xác thực "
            f"vì lấy đi {pct(r['r_drain'], 0)} số dư trong khung giờ đêm. "
            "Nếu không phải bạn, hãy khóa tài khoản."
        )
    elif r["alert_status"] == ALERT:
        ratio = r["amount"] / np.exp(r["mu"])
        times = f"{ratio:.1f}".replace(".", ",")
        parts.append(
            f"Khoản {r['category']} {vnd(r['amount'])} đồng lúc {r['timestamp']:%H:%M} cao gấp "
            f"khoảng {times} lần mức chi quen thuộc của bạn. Đây có phải là bạn không?"
        )
    if r["crossed_limit"] == 1:
        parts.append(
            f"Bạn đã vượt ngân sách tháng ({pct(r['u_t'])} hạn mức {vnd(p.monthly_budget)} đồng)."
        )
    elif r["crossed_warning"] == 1:
        ts = r["timestamp"]
        days_left = calendar.monthrange(ts.year, ts.month)[1] - ts.day
        left = p.monthly_budget - r["cum_spend"]
        tail = f"cho {days_left} ngày tới" if days_left else "cho hôm nay"
        parts.append(f"Bạn đã dùng {pct(r['u_t'])} ngân sách tháng, còn {vnd(left)} đồng {tail}.")
    return " ".join(parts)


def detect_anomalies_and_budget(
    df: pd.DataFrame, params: Params = Params(), released: frozenset | set = frozenset()
) -> pd.DataFrame:
    """Tính chỉ số, gắn nhãn cảnh báo và tạo thông báo cho từng giao dịch.

    released: mã các giao dịch Critical_Block đã được chủ tài khoản xác thực. Nhãn giữ
    nguyên để kiểm toán, nhưng khoản tiền đã rời ví nên được cộng vào U_t.
    """
    p = params
    _validate(df, p)
    d = df.sort_values("timestamp", kind="stable").reset_index(drop=True)
    d = add_time_columns(d, p)

    z = compute_z_scores(d, p.min_history)
    for col in z.columns:
        d[col] = z[col]
    d["r_drain"] = compute_drain_ratio(d)

    # Quy tắc 1: rút cạn VÀ trong khung giờ đêm
    critical = (d["r_drain"] >= p.drain_threshold) & (d["is_night"] == 1)
    # H_j = 1: khoản đang bị giữ, chưa rời ví nên không cộng vào chi tiêu
    d["held"] = (critical & ~d["transaction_id"].isin(released)).astype(int)

    month = d["timestamp"].dt.to_period("M")
    counted = d["amount"].astype(float).where(d["held"] == 0, 0.0)
    d["cum_spend"] = counted.groupby(month).cumsum()
    d["u_t"] = d["cum_spend"] / p.monthly_budget
    prev_u = (d["cum_spend"] - counted) / p.monthly_budget
    d["crossed_warning"] = ((prev_u < p.warning_level) & (d["u_t"] >= p.warning_level)).astype(int)
    d["crossed_limit"] = ((prev_u < 1) & (d["u_t"] >= 1)).astype(int)

    # np.select lấy điều kiện đúng đầu tiên = thứ tự ưu tiên; Z = NaN so sánh ra False
    d["alert_status"] = np.select(
        [critical, d["z_score"] > p.z_threshold, d["u_t"] >= p.warning_level],
        [CRITICAL, ALERT, WARNING],
        default=NORMAL,
    )
    d["budget_level"] = np.select(
        [d["u_t"] >= 1, d["u_t"] >= p.warning_level], ["Đỏ", "Vàng"], default="Xanh"
    )
    d["message"] = [build_message(r, p) for r in d.to_dict("records")]
    d["notify"] = (d["message"] != "").astype(int)
    return d


def evaluate_new(history: pd.DataFrame, tx: dict, params: Params = Params(),
                 released: frozenset | set = frozenset()) -> pd.Series:
    """Chấm một giao dịch mới dựa trên lịch sử; trả về dòng kết quả của giao dịch đó."""
    new = pd.DataFrame([tx])
    full = new if history.empty else pd.concat([history, new], ignore_index=True)
    out = detect_anomalies_and_budget(full, params, released)
    return out.loc[out["transaction_id"] == tx["transaction_id"]].iloc[0]


# --------------------------------------------------------------------------- #
# Đánh giá và tổng hợp
# --------------------------------------------------------------------------- #
def evaluate_alerts(result: pd.DataFrame) -> dict:
    """Recall và tỷ lệ cảnh báo giả, so với nhãn cài sẵn is_injected_anomaly."""
    flagged = result["alert_status"].isin([ALERT, CRITICAL])
    truth = result["is_injected_anomaly"].fillna(0).astype(int) == 1
    tp, fp = int((flagged & truth).sum()), int((flagged & ~truth).sum())
    n_pos, n_neg = int(truth.sum()), int((~truth).sum())
    return {
        "tp": tp, "n_pos": n_pos, "recall": tp / n_pos if n_pos else float("nan"),
        "fp": fp, "n_neg": n_neg, "fpr": fp / n_neg if n_neg else float("nan"),
        "held_count": int(result["held"].sum()),
        "held_amount": float(result.loc[result["held"] == 1, "amount"].sum()),
        "notifications": int(result["notify"].sum()),
    }


def sensitivity_analysis(clean: pd.DataFrame, params: Params = Params(),
                         thresholds=(2.0, 2.5, 3.0)) -> pd.DataFrame:
    """Chạy lại toàn bộ với từng ngưỡng Z (Bảng 14)."""
    rows = []
    for t in thresholds:
        m = evaluate_alerts(detect_anomalies_and_budget(clean, Params(**{**params.dict(), "z_threshold": t})))
        rows.append({
            "Ngưỡng Z": f"{t:.1f}".replace(".", ","),
            "Phát hiện đúng": f"{m['tp']}/{m['n_pos']}", "Recall": pct(m["recall"], 0),
            "Cảnh báo giả": f"{m['fp']}/{m['n_neg']}", "Tỷ lệ cảnh báo giả": pct(m["fpr"]),
            "Số thông báo đẩy": m["notifications"],
        })
    return pd.DataFrame(rows)


def build_user_summary(result: pd.DataFrame, params: Params = Params()) -> pd.DataFrame:
    """Chi tiêu theo danh mục so với hạn mức; không tính khoản đang bị giữ."""
    g = (result[result["held"] == 0].groupby("category")["amount"].agg(count="size", spent="sum")
         .sort_values("spent", ascending=False).reset_index())
    g["share"] = g["spent"] / params.monthly_budget
    return g
