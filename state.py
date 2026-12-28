"""Trạng thái phiên và các hành động nghiệp vụ (giả lập) của ứng dụng."""
from __future__ import annotations

from dataclasses import replace

import pandas as pd
import streamlit as st

from data import SCENARIOS, load_raw
from engine import CRITICAL, Params, clean_transactions, detect_anomalies_and_budget, evaluate_new, vnd

ss = st.session_state
DEMO_OTP = "123456"
DEFAULT_NOW = pd.Timestamp("2026-11-17 15:05")

# Tên đơn vị đều là giả định. (tên, danh mục, loại đơn vị)
MERCHANTS = [
    ("Cửa hàng tiện lợi An Khang", "Mua sắm", "Cửa hàng tiện lợi"),
    ("Siêu thị Minh Tâm", "Mua sắm", "Siêu thị"),
    ("Sàn Chợ Số", "Mua sắm", "Sàn TMĐT"),
    ("Quán ăn Bếp Nhà", "Ăn uống", "Quán ăn"),
    ("Cà phê Góc Phố", "Ăn uống", "Quán cà phê"),
    ("Giao đồ ăn Nhanh Tay", "Ăn uống", "Giao đồ ăn"),
    ("Hóa đơn điện", "Hóa đơn", "Điện"),
    ("Hóa đơn nước", "Hóa đơn", "Nước"),
    ("Hóa đơn Internet", "Hóa đơn", "Internet"),
    ("Cước viễn thông", "Hóa đơn", "Viễn thông"),
]
RECIPIENTS = [
    ("CUA HANG TIEN LOI AN KHANG", "Ngân hàng ABC", "123456789"),
    ("TRAN VAN MINH", "Ngân hàng XYZ", "555501023"),
    ("LE THU HANG", "Ngân hàng ABC", "777700456"),
]
ERROR_TEXT = {
    "Missing_Value": "Vui lòng nhập số tiền.",
    "Amount_Zero": "Số tiền phải lớn hơn 0.",
    "Amount_Negative": "Số tiền không được âm.",
    "Invalid_Balance": "Số dư không đủ cho giao dịch này.",
    "Invalid_Category": "Danh mục không hợp lệ.",
    "Invalid_Timestamp": "Thời điểm không hợp lệ.",
}


@st.cache_data(show_spinner=False)
def dataset():
    raw = load_raw()
    clean, errors = clean_transactions(raw)
    return raw, clean, errors


def init() -> None:
    if "screen" in ss:
        return
    ss.enabled, ss.consent_at, ss.params = False, None, Params()
    ss.locked, ss.after_consent = False, "guard"
    reset_clock(DEFAULT_NOW)


def reset_clock(now: pd.Timestamp, balance: float | None = None) -> None:
    """Quay đồng hồ mô phỏng: lịch sử là phần dữ liệu trước `now`, xóa giao dịch của phiên."""
    clean = dataset()[1]
    past = clean[clean["timestamp"] < now]
    if balance is None:
        balance = 3_000_000.0 if past.empty else past.iloc[-1]["balance_before"] - past.iloc[-1]["amount"]
    ss.cut, ss.now, ss.balance = now, now, float(balance)
    ss.user_tx, ss.released, ss.rejected, ss.confirmed, ss.cleared = [], set(), set(), set(), set()
    ss.last, ss.draft, ss.otp, ss.error, ss.pending = None, {}, "", "", None
    ss.locked, ss.screen = False, "home"


def base_history() -> pd.DataFrame:
    clean = dataset()[1]
    past = clean[clean["timestamp"] < ss.cut]
    return pd.concat([past, pd.DataFrame(ss.user_tx)], ignore_index=True) if ss.user_tx else past


def session_result() -> pd.DataFrame | None:
    h = base_history()
    return None if h.empty else detect_anomalies_and_budget(h, ss.params, frozenset(ss.released))


def month_view(res: pd.DataFrame | None) -> dict:
    """Tình trạng ngân sách của tháng hiện tại theo đồng hồ mô phỏng."""
    now, budget = ss.now, ss.params.monthly_budget
    cur = None if res is None else res[res["timestamp"].dt.to_period("M") == now.to_period("M")]
    spent = 0.0 if cur is None or cur.empty else float(cur["cum_spend"].iloc[-1])
    days_left = now.days_in_month - now.day
    left = budget - spent
    return {"rows": cur, "spent": spent, "u": spent / budget, "left": left, "days_left": days_left,
            "per_day": max(left, 0) / max(days_left, 1)}


# ------------------------------- Điều hướng ------------------------------- #
def go(screen: str) -> None:
    ss.screen, ss.error = screen, ""


def start_payment(kind: str, **draft) -> None:
    """Mở biểu mẫu thanh toán ('qr') hoặc chuyển tiền ('transfer')."""
    if ss.locked:
        ss.screen = "home"
        return
    ss.draft = {"kind": kind, "amount": 0, "note": "", **draft}
    ss.w_amount = vnd(ss.draft["amount"]) if ss.draft["amount"] else ""
    ss.w_note = ss.draft["note"]
    ss.w_category = ss.draft["category"]
    if kind == "transfer":
        ss.w_bank = ss.draft.get("bank", "Ngân hàng ABC")
        ss.w_account = ss.draft.get("account", "")
    go("form")


def pick_merchant() -> None:
    name, cat, mtype = MERCHANTS[ss.w_merchant]
    start_payment("qr", name=name, category=cat, merchant_type=mtype, note="Thanh toan mua hang")


def pick_recipient(i: int | None) -> None:
    name, bank, acc = RECIPIENTS[i] if i is not None else ("", "Ngân hàng ABC", "")
    start_payment("transfer", name=name, bank=bank, account=acc, category="Chuyển tiền",
                  merchant_type="Chuyển tiền cá nhân", note="Chuyen tien")


def start_scenario(tx_id: str) -> None:
    clean = dataset()[1]
    tx = clean[clean["transaction_id"] == tx_id].iloc[0]
    reset_clock(tx["timestamp"], tx["balance_before"])
    if not ss.enabled:
        ss.pending = tx_id
        ss.after_consent = "scenario"
        go("consent")
        return
    open_scenario_form(tx)


def open_scenario_form(tx) -> None:
    common = {"amount": int(tx["amount"]), "category": tx["category"], "merchant_type": tx["merchant_type"]}
    if tx["category"] == "Chuyển tiền":
        name, bank, acc = RECIPIENTS[1]
        start_payment("transfer", name=name, bank=bank, account=acc, note="Chuyen tien", **common)
    else:
        name = next(m[0] for m in MERCHANTS if m[2] == tx["merchant_type"])
        start_payment("qr", name=name, note="Thanh toan mua hang", **common)


def scenario_title(tx_id: str) -> str:
    return next(s["title"] for s in SCENARIOS if s["id"] == tx_id)


# -------------------------------- Giao dịch ------------------------------- #
def parse_amount(text: str) -> int | None:
    digits = "".join(c for c in str(text) if c.isdigit())
    if not digits:
        return None
    return -int(digits) if str(text).strip().startswith("-") else int(digits)


def format_amount() -> None:
    value = parse_amount(ss.w_amount)
    if value is not None:
        ss.w_amount = vnd(value)


def build_tx() -> dict:
    d = ss.draft
    return {"transaction_id": f"MP{len(ss.user_tx) + 1:06d}", "timestamp": ss.now, "category": d["category"],
            "merchant_type": d["merchant_type"], "amount": d["amount"], "balance_before": ss.balance,
            "is_injected_anomaly": 0, "anomaly_type": "none", "name": d["name"], "note": d["note"]}


def submit_form() -> None:
    d = ss.draft
    d.update(amount=parse_amount(ss.w_amount), note=ss.w_note.strip(), category=ss.w_category)
    if d["kind"] == "transfer":
        d["bank"], d["account"] = ss.w_bank, "".join(c for c in ss.w_account if c.isdigit())
        if len(d["account"]) < 6:
            ss.error = "Số tài khoản cần ít nhất 6 chữ số."
            return
        d["name"] = next((r[0] for r in RECIPIENTS if r[2] == d["account"]), "NGUOI NHAN MO PHONG")
    # Dùng lại đúng bộ quy tắc làm sạch để chặn đầu vào lỗi
    errors = clean_transactions(pd.DataFrame([build_tx()]), ss.params)[1]
    if len(errors):
        ss.error = ERROR_TEXT[errors.iloc[0]["error_type"]]
        return
    ss.otp = ""
    go("otp")


def press_key(key: str) -> None:
    ss.error = ""
    if key == "del":
        ss.otp = ss.otp[:-1]
        return
    ss.otp = (ss.otp + key)[:6]
    if len(ss.otp) == 6:
        if ss.otp == DEMO_OTP:
            execute()
        else:
            ss.otp, ss.error = "", "Mã chưa đúng. Hãy nhập mã mô phỏng hiển thị bên dưới."


def execute() -> None:
    """Chạy bộ máy cảnh báo rồi hoàn tất hoặc giữ giao dịch."""
    tx = build_tx()
    if not ss.enabled:
        # Chưa đồng ý thì không phân tích, giao dịch chạy như bình thường
        ss.released.add(tx["transaction_id"])
    ss.last = evaluate_new(base_history(), tx, ss.params, frozenset(ss.released)) if ss.enabled else None
    ss.last_tx = tx
    ss.user_tx = ss.user_tx + [tx]
    # Khoản bị giữ cũng được trừ khỏi số dư khả dụng (tiền phong tỏa), hoàn lại nếu bị từ chối
    ss.balance -= tx["amount"]
    ss.now += pd.Timedelta(minutes=2)
    ss.otp = ""
    held = ss.last is not None and ss.last["alert_status"] == CRITICAL
    go("hold" if held else "result")


def release(tx_id: str) -> None:
    """Chủ tài khoản xác thực sinh trắc học: mở giữ, khoản tiền được cộng vào chi tiêu."""
    ss.released.add(tx_id)
    if ss.last is not None and ss.last["transaction_id"] == tx_id:
        ss.last = session_result().set_index("transaction_id", drop=False).loc[tx_id]
        go("result")


def reject(tx_id: str, amount: float) -> None:
    """Không phải tôi: hủy khoản đang giữ, hoàn tiền phong tỏa và khóa tài khoản."""
    ss.rejected.add(tx_id)
    ss.balance += amount
    ss.locked = True
    go("home")


def answer_alert(tx_id: str, is_me: bool) -> None:
    (ss.confirmed if is_me else ss.rejected).add(tx_id)
    if not is_me:
        ss.locked = True
        go("home")


def top_up(amount: float) -> None:
    ss.balance += amount
    st.toast(f"Đã nạp {vnd(amount)}đ (mô phỏng)", icon=":material/add_card:")


# --------------------------- Đồng ý và cài đặt ---------------------------- #
def enable() -> None:
    ss.enabled, ss.consent_at = True, ss.now
    budget = parse_amount(ss.w_first_budget)
    if budget and budget > 0:
        ss.params = replace(ss.params, monthly_budget=budget)
    if ss.after_consent == "scenario" and ss.pending:
        clean = dataset()[1]
        open_scenario_form(clean[clean["transaction_id"] == ss.pending].iloc[0])
        ss.pending = None
    else:
        go("guard")
    ss.after_consent = "guard"


def request_auth(action: str, back: str) -> None:
    """Đổi ngưỡng, tắt cảnh báo, mở khóa đều phải xác thực lại (Bảng 20 - rủi ro gian lận)."""
    if action == "save":
        budget = parse_amount(ss.w_budget)
        if not budget or budget <= 0:
            ss.error = "Hạn mức tháng phải lớn hơn 0."
            return
        ss.new_params = replace(ss.params, monthly_budget=budget, warning_level=ss.w_warning / 100,
                                z_threshold=ss.w_z)
    ss.auth = (action, back)
    go("auth")


def finish_auth() -> None:
    action, back = ss.auth
    if action == "save":
        ss.params = ss.new_params
        st.toast("Đã lưu. Thông báo thay đổi được gửi qua SMS (mô phỏng).", icon=":material/sms:")
    elif action == "disable":
        ss.enabled, ss.consent_at, ss.last = False, None, None
        st.toast("Đã tắt tính năng và rút đồng ý.", icon=":material/toggle_off:")
    elif action == "unlock":
        ss.locked = False
        st.toast("Đã mở khóa tài khoản.", icon=":material/lock_open:")
    go("home" if action == "disable" else back)
