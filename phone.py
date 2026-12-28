"""Các màn hình trong khung điện thoại."""
from __future__ import annotations

from html import escape

import pandas as pd
import segno
import streamlit as st

import state as S
from engine import ALERT, CRITICAL, NORMAL, VALID_CATEGORIES, WARNING, build_user_summary, pct, vnd

ss = st.session_state

LABELS = {
    NORMAL: ("check_circle", "Bình thường"), WARNING: ("savings", "Ngân sách"),
    ALERT: ("error", "Cần kiểm tra"), CRITICAL: ("front_hand", "Đang giữ"),
}
CAT_ICON = {"Ăn uống": "restaurant", "Mua sắm": "shopping_bag", "Hóa đơn": "receipt_long", "Chuyển tiền": "sync_alt"}
Z_OPTIONS = {2.0: "Nhạy cao", 2.5: "Cân bằng", 3.0: "Ít báo hơn"}


def ms(name: str, cls: str = "") -> str:
    return f'<span class="ms {cls}" aria-hidden="true">{name}</span>'


def pill(status: str, text: str | None = None) -> str:
    icon, label = LABELS[status]
    return f'<span class="pill p-{status}">{ms(icon)}{text or label}</span>'


def note(tone: str, icon: str, text: str) -> None:
    st.html(f'<div class="note n-{tone}">{ms(icon)}<div>{text}</div></div>')


def rows(items) -> str:
    return "".join(f'<div class="row"><span>{k}</span><b>{escape(str(v))}</b></div>' for k, v in items)


def status_bar(dark=False) -> None:
    st.html(f'<div class="status {"dark" if dark else ""}"><span>{ss.now:%H:%M}</span><span class="tag">MÔ PHỎNG</span>'
            f'<span>{ms("signal_cellular_alt")} {ms("wifi")} {ms("battery_5_bar")}</span></div>')


def header(title: str, back: str | None, dark=False) -> None:
    status_bar(dark)
    a, b, _ = st.columns([1, 6, 1])
    if back:
        a.button("", key=f"back_{ss.screen}", icon=":material/arrow_back_ios_new:", help="Quay lại", on_click=S.go, args=(back,))
    b.html(f'<div class="title">{title}</div>')


def show_error() -> None:
    if ss.error:
        note("red", "error", ss.error)


def meter(u: float, warn: float) -> str:
    """Thanh ngân sách; thang kéo dài tới 100% hoặc tới mức đã dùng nếu vượt."""
    top = max(1.0, u)
    color = "#D21F3C" if u >= 1 else "#F0A30A" if u >= warn else "#0E9F4F"
    limit = f'<u style="left:{100 / top:.1f}%"></u><em style="left:{100 / top:.1f}%">100%</em>' if top > 1.12 else ""
    return (f'<div class="meter" role="img" aria-label="Đã dùng {pct(u)} hạn mức"><i style="width:{u / top * 100:.1f}%;background:{color}"></i>'
            f'<u style="left:{warn / top * 100:.1f}%"></u><em style="left:{warn / top * 100:.1f}%">{warn:.0%}</em>{limit}</div>')


# --------------------------------- Trang chủ -------------------------------- #
def soon() -> None:
    st.toast("Dịch vụ này nằm ngoài phạm vi bản mẫu.", icon=":material/info:")


def home(res) -> None:
    now_open = open_notifications(res)
    st.html(f'''<div class="hero"><div class="status dark" style="padding:8px 0 8px"><span>{ss.now:%H:%M}</span>
    <span class="tag">MÔ PHỎNG</span><span>{ms("signal_cellular_alt")} {ms("wifi")} {ms("battery_5_bar")}</span></div>
    <div class="hello">Chào bạn<small>{ss.now:%d/%m/%Y}</small></div>
    <div class="banner">{ms("shield_with_heart")}<div><b>Giữ ví an toàn,<br>chi tiêu đúng kế hoạch</b>
    <span class="s">Cảnh báo thông minh theo thói quen của bạn</span></div></div></div>''')
    if ss.locked:
        note("red", "lock", "<b>Tài khoản đang tạm khóa.</b> Mọi giao dịch đã dừng lại.")
        st.button("Mở khóa bằng sinh trắc học", key="unlock", icon=":material/fingerprint:", width="stretch",
                  on_click=S.request_auth, args=("unlock", "home"))
    a, b = st.columns([1.7, 1], vertical_alignment="center")
    a.html(f'<div class="card" style="padding:9px 14px"><span class="muted">Số dư khả dụng</span>'
           f'<div class="bal"><b>{vnd(ss.balance)}đ</b></div></div>')
    with b.popover("Nạp tiền", width="stretch"):
        for amt in (500_000, 2_000_000, 5_000_000):
            st.button(f"+{vnd(amt)}đ", key=f"top_{amt}", width="stretch", on_click=S.top_up, args=(amt,))

    if ss.enabled:
        m = S.month_view(res)
        tail = (f"Còn {vnd(m['left'])}đ cho {m['days_left']} ngày" if m["left"] >= 0
                else f"Đã vượt {vnd(-m['left'])}đ so với hạn mức")
        st.html(f'<div class="card"><div class="bal"><span>Ngân sách tháng {ss.now.month}</span>'
                f'<b>{pct(m["u"])}</b></div>{meter(m["u"], ss.params.warning_level)}<span class="muted">{tail}</span></div>')
        label = f"Xem ngân sách và {len(now_open)} cảnh báo cần xử lý" if len(now_open) else "Xem ngân sách và cảnh báo"
        st.button(label, key="open_guard", icon=":material/shield:", width="stretch", on_click=S.go, args=("guard",))
    else:
        st.html(f'<div class="card" style="display:flex;gap:11px;align-items:center">{ms("shield", "lead")}'
                '<div><b>Cảnh báo & Ngân sách thông minh</b><br><span class="muted">Phát hiện khoản tiền lạ và nhắc khi sắp vượt ngân sách. '
                'Đang tắt.</span></div></div>')
        st.button("Tìm hiểu và bật", key="open_consent", type="primary", width="stretch", on_click=S.go, args=("consent",))

    tiles = [("r_telecom", "cell_tower", "Viễn thông", None), ("y_fun", "redeem", "Giải trí", None),
             ("g_bill", "receipt_long", "Hóa đơn", "bill"), ("g_save", "savings", "Tích lũy", None),
             ("r_loan", "payments", "Vay tiền mặt", None), ("r_guard", "shield", "Cảnh báo", "guard"),
             ("g_deposit", "account_balance", "Gửi tiết kiệm", None), ("n_all", "apps", "Xem tất cả", None)]
    for i in (0, 4):
        for col, (key, icon, label, act) in zip(st.columns(4), tiles[i:i + 4]):
            if act == "bill":
                fn, args = open_qr, (6,)
            elif act == "guard":
                fn, args = S.go, ("guard" if ss.enabled else "consent",)
            else:
                fn, args = soon, ()
            col.button(label, key=f"tile_{key}", icon=f":material/{icon}:", width="stretch", on_click=fn, args=args)


def open_qr(default: int = 0) -> None:
    if ss.locked:
        locked_toast()
        return
    ss.w_merchant = default
    S.go("qr")


def open_transfer() -> None:
    if ss.locked:
        locked_toast()
        return
    S.go("transfer")


def locked_toast() -> None:
    st.toast("Tài khoản đang tạm khóa. Hãy mở khóa trước.", icon=":material/lock:")
    S.go("home")


def nav() -> None:
    with st.container(key="nav"):
        c = st.columns([1, 1, 1, 1, 1], vertical_alignment="center")
        c[0].button("Chuyển tiền", key="nav_tr", icon=":material/currency_exchange:", width="stretch", on_click=open_transfer)
        c[1].button("Trang chủ", key="nav_home", icon=":material/home:", width="stretch", on_click=S.go, args=("home",))
        c[2].button("", key="nav_qr", icon=":material/qr_code_scanner:", width="stretch", help="Quét QR", on_click=open_qr)
        c[3].button("Lịch sử GD", key="nav_his", icon=":material/history:", width="stretch", on_click=S.go, args=("history",))
        c[4].button("Cảnh báo", key="nav_guard", icon=":material/shield:", width="stretch", on_click=S.go,
                    args=("guard" if ss.enabled else "consent",))


# ---------------------------- Thanh toán và chuyển tiền ---------------------- #
def qr(_res) -> None:
    header("Quét mã QR", "home", dark=True)
    i = ss.get("w_merchant", 0)
    img = segno.make("MO PHONG - KHONG PHAI MA THANH TOAN").svg_data_uri(scale=4, border=1)
    st.html(f'<div class="viewer"><div>QUÉT MÃ ĐỂ THANH TOÁN<img src="{img}" alt="Mã QR minh họa">'
            f'<span style="color:#1D1D22">{S.MERCHANTS[i][0].upper()}</span></div></div>')
    st.selectbox("Chọn đơn vị để mô phỏng việc quét mã", range(len(S.MERCHANTS)), key="w_merchant",
                 format_func=lambda k: f"{S.MERCHANTS[k][0]} · {S.MERCHANTS[k][1]}")
    st.button("Dùng mã này", type="primary", key="use_qr", width="stretch", on_click=S.pick_merchant)


def transfer(_res) -> None:
    header("Chuyển tiền", "home")
    st.html('<div class="card"><h4 style="margin:0">Chuyển tiền đến</h4></div>')
    a, b = st.columns(2)
    a.button("Số tài khoản", key="tile_r_acc", icon=":material/account_balance:", width="stretch", on_click=S.pick_recipient, args=(None,))
    b.button("Chuyển tiền AI", key="tile_n_ai", icon=":material/auto_awesome:", width="stretch", on_click=soon)
    st.html('<div class="card"><h4 style="margin:0">Người nhận gần đây</h4></div>')
    for i, (name, bank, acc) in enumerate(S.RECIPIENTS):
        st.button(f"**{name}**  \n{bank} · ••••{acc[-4:]}", key=f"rcp_{i}", width="stretch",
                  on_click=S.pick_recipient, args=(i,))


def form(_res) -> None:
    d = ss.draft
    is_tr = d["kind"] == "transfer"
    header("Chuyển đến số tài khoản" if is_tr else "Thanh toán QR", "transfer" if is_tr else "qr")
    if is_tr:
        st.selectbox("Ngân hàng nhận", ["Ngân hàng ABC", "Ngân hàng XYZ"], key="w_bank")
        st.text_input("Số tài khoản", key="w_account", max_chars=19, placeholder="Nhập số tài khoản giả định")
    else:
        st.html(f'<div class="card"><b>{escape(d["name"].upper())}</b><br><span class="muted">{d["merchant_type"]}</span><br>'
                f'{pill(NORMAL, "Thông tin lấy từ mã QR")}</div>')
    st.text_input("Số tiền (đồng)", key="w_amount", on_change=S.format_amount, max_chars=14, placeholder="0")
    st.text_input("Nội dung", key="w_note", max_chars=60)
    st.selectbox("Danh mục chi tiêu", VALID_CATEGORIES, key="w_category",
                 help="Điểm Z so sánh khoản này với các khoản cùng danh mục trước đó.")
    st.html(f'<div class="card">{rows([("Nguồn tiền", "Tiền di động"), ("Số dư khả dụng", vnd(ss.balance) + "đ"), ("Phí giao dịch", "Miễn phí")])}</div>')
    show_error()
    st.button("Tiếp tục" if is_tr else "Thanh toán", type="primary", key="submit", width="stretch", on_click=S.submit_form)


def otp(_res) -> None:
    d = ss.draft
    header("Xác nhận giao dịch", "form_back")
    st.html(f'<div class="card"><div class="muted center">Số tiền</div><div class="big">{vnd(d["amount"])}đ</div>'
            f'{rows([("Người nhận", d["name"]), ("Nội dung", d["note"] or "Không có")])}</div>')
    boxes = "".join(f'<span class="{"on" if i == len(ss.otp) else ""}">{"•" if i < len(ss.otp) else ""}</span>' for i in range(6))
    st.html(f'<div class="center"><b>Xác thực giao dịch</b><div class="otp">{boxes}</div>'
            f'<span class="muted">Mã mô phỏng: <b>{S.DEMO_OTP}</b>. Không nhập OTP thật.</span></div>')
    show_error()
    st.button("Xác thực bằng vân tay / Face ID", key="bio", icon=":material/fingerprint:", width="stretch", on_click=S.execute)
    with st.container(key="keypad"):
        for line in (("1", "2", "3"), ("4", "5", "6"), ("7", "8", "9"), ("", "0", "del")):
            for col, k in zip(st.columns(3), line):
                if k == "del":
                    col.button("", key="k_del", width="stretch", icon=":material/backspace:", help="Xóa", on_click=S.press_key, args=(k,))
                elif k:
                    col.button(k, key=f"k_{k}", width="stretch", on_click=S.press_key, args=(k,))


def receipt(tx) -> str:
    return rows([("Người nhận", tx["name"]), ("Danh mục", tx["category"]), ("Nội dung", tx["note"] or "Không có"),
                 ("Mã giao dịch", tx["transaction_id"]), ("Số dư khả dụng", vnd(ss.balance) + "đ")])


def result(_res) -> None:
    tx, r = ss.last_tx, ss.last
    status_bar()
    st.html(f'<div class="seal">{ms("check")}</div><div class="center"><b>Giao dịch thành công</b></div>'
            f'<div class="big">{vnd(tx["amount"])}đ</div><div class="center muted">{tx["timestamp"]:%H:%M · %d/%m/%Y}</div>')
    if r is not None and r["alert_status"] == CRITICAL:
        note("green", "verified_user", "Bạn đã xác thực, khoản tiền được mở giữ và cộng vào chi tiêu tháng.")
    elif r is not None and r["notify"]:
        is_alert = r["alert_status"] == ALERT
        tone = "amber" if is_alert or not r["crossed_limit"] else "red"
        note(tone, "error" if is_alert else "savings", escape(r["message"]))
        tid = tx["transaction_id"]
        if is_alert and tid not in ss.confirmed:
            a, b = st.columns(2)
            a.button("Đúng là tôi", key="me", width="stretch", on_click=S.answer_alert, args=(tid, True))
            b.button("Không phải tôi", key="notme", width="stretch", on_click=S.answer_alert, args=(tid, False),
                     help="Tạm khóa tài khoản ngay")
        elif is_alert:
            note("green", "check_circle", "Cảm ơn bạn đã xác nhận.")
    st.html(f'<div class="card">{receipt(tx)}</div>')
    a, b = st.columns(2)
    a.button("Lịch sử", key="to_his", width="stretch", on_click=S.go, args=("history",))
    b.button("Về trang chủ", key="to_home", type="primary", width="stretch", on_click=S.go, args=("home",))


def hold(_res) -> None:
    tx, r = ss.last_tx, ss.last
    status_bar()
    st.html(f'<div class="seal r">{ms("front_hand")}</div><div class="center"><b>Giao dịch đang được giữ</b></div>'
            f'<div class="big">{vnd(tx["amount"])}đ</div><div class="center muted">{tx["timestamp"]:%H:%M · %d/%m/%Y}</div>')
    note("red", "shield", f'Khoản này lấy đi <b>{pct(r["r_drain"], 0)} số dư</b> lúc <b>{tx["timestamp"]:%H:%M}</b>. '
         "Tiền chưa rời ví và chưa được tính vào chi tiêu.")
    st.html(f'<div class="card">{rows([("Người nhận", tx["name"]), ("Số dư trước giao dịch", vnd(tx["balance_before"]) + "đ"), ("Mã giao dịch", tx["transaction_id"])])}</div>')
    st.button("Là tôi, xác thực sinh trắc học", key="hold_me", type="primary", icon=":material/fingerprint:",
              width="stretch", on_click=S.release, args=(tx["transaction_id"],))
    st.button("Không phải tôi, khóa tài khoản", key="hold_no", icon=":material/lock:", width="stretch",
              on_click=S.reject, args=(tx["transaction_id"], tx["amount"]))
    st.button("Để sau", key="hold_later", type="tertiary", width="stretch", on_click=S.go, args=("home",))


# ------------------------------ Tính năng mới ------------------------------- #
def consent(_res) -> None:
    header("Cảnh báo & Ngân sách", "home")
    if ss.pending:
        note("blue", "play_circle", f"Kịch bản “{S.scenario_title(ss.pending)}” sẽ mở ngay sau khi bạn bật tính năng.")
    st.html(f'''<div class="card"><h4>Tính năng làm gì</h4>
    <div class="row"><b style="text-align:left">Giữ lại khoản rút gần hết ví lúc nửa đêm để bạn xác thực</b></div>
    <div class="row"><b style="text-align:left">Báo khi một khoản chi cao khác thường so với thói quen</b></div>
    <div class="row"><b style="text-align:left">Nhắc một lần khi chi tiêu chạm mốc 80% và 100% ngân sách</b></div></div>
    <div class="card"><h4>Dữ liệu được dùng</h4><span class="muted">Số tiền, thời điểm, danh mục, đơn vị nhận và số dư ngay trước giao dịch.
    Không dùng danh bạ, vị trí, quảng cáo hay xét vay. Bạn có thể tắt và rút đồng ý bất cứ lúc nào.</span></div>''')
    if "w_first_budget" not in ss:
        ss.w_first_budget = vnd(ss.params.monthly_budget)
    st.text_input("Hạn mức chi tiêu tháng (đồng)", key="w_first_budget")
    ok = st.checkbox("Tôi đồng ý cho xử lý dữ liệu giao dịch với mục đích nêu trên", key="w_consent")
    st.button("Bật tính năng", type="primary", key="enable", disabled=not ok, width="stretch", on_click=S.enable)


def open_notifications(res) -> pd.DataFrame:
    """Các cảnh báo bất thường chưa được người dùng trả lời."""
    if res is None or not ss.enabled:
        return pd.DataFrame()
    done = ss.confirmed | ss.rejected | ss.released | ss.cleared
    return res[res["alert_status"].isin([ALERT, CRITICAL]) & ~res["transaction_id"].isin(done)]


def guard(res) -> None:
    header("Cảnh báo & Ngân sách", "home")
    tab = st.segmented_control("Mục", ["Ngân sách", "Cảnh báo", "Cài đặt"], default="Ngân sách", key="w_guard_tab",
                               label_visibility="collapsed", width="stretch") or "Ngân sách"
    {"Ngân sách": guard_budget, "Cảnh báo": guard_alerts, "Cài đặt": guard_settings}[tab](res)


def short(x: float) -> str:
    """185000 -> '185k', 1250000 -> '1,3tr' để nhãn cột vừa màn hình."""
    return f"{x / 1e6:.1f}tr".replace(".", ",") if x >= 999_500 else f"{x / 1000:.0f}k" if x else "0"


def spending_chart(res) -> None:
    """Biểu đồ cột: mỗi ngày (7 ngày gần nhất) hoặc mỗi tuần trong tháng đã chi bao nhiêu."""
    paid, today = res[res["held"] == 0], ss.now.normalize()
    with st.container(key="chart_spend"):
        st.html("<b>Bạn đã chi bao nhiêu?</b>")
        mode = st.segmented_control("Khoảng thời gian", ["7 ngày qua", "Theo tuần"], default="7 ngày qua", key="w_chart",
                                    label_visibility="collapsed", width="stretch") or "7 ngày qua"
        if mode == "7 ngày qua":
            daily = paid.groupby(paid["timestamp"].dt.normalize())["amount"].sum()
            days = pd.date_range(today - pd.Timedelta(days=6), today)
            bars = [("Nay" if d == today else "CN" if d.weekday() == 6 else f"T{d.weekday() + 2}", f"{d:%d/%m}",
                     float(daily.get(d, 0))) for d in days]
            total = sum(b[2] for b in bars)
            foot = f"Tổng 7 ngày: <b>{vnd(total)}đ</b>, trung bình <b>{vnd(total / 7)}đ</b> mỗi ngày"
        else:
            cur = paid[paid["timestamp"].dt.to_period("M") == ss.now.to_period("M")]
            weekly = cur.groupby((cur["timestamp"].dt.day - 1) // 7)["amount"].sum()
            now_week = (ss.now.day - 1) // 7
            bars = [("Tuần này" if w == now_week else f"Tuần {w + 1}",
                     f"{w * 7 + 1}–{min(w * 7 + 7, ss.now.days_in_month)}/{ss.now.month}", float(weekly.get(w, 0)))
                    for w in range(now_week + 1)]
            foot = f"Tổng tháng này: <b>{vnd(sum(b[2] for b in bars))}đ</b>"
        top = max(max(b[2] for b in bars), 1)
        cols = "".join(f'<div class="c{" now" if i == len(bars) - 1 else ""}"><b>{short(v)}</b><i style="height:{v / top * 110:.0f}px"></i>'
                       f'<span>{name}<small>{sub}</small></span></div>' for i, (name, sub, v) in enumerate(bars))
        st.html(f'<div class="bars">{cols}</div><div class="muted center">{foot}</div>')


def guard_budget(res) -> None:
    m, p = S.month_view(res), ss.params
    st.html(f'<div class="card"><span class="muted">Đã chi tháng {ss.now.month}/{ss.now.year}</span><div class="bal"><b>{vnd(m["spent"])}đ</b>'
            f'<span>{pct(m["u"], 2)}</span></div>{meter(m["u"], p.warning_level)}'
            f'{rows([("Hạn mức", vnd(p.monthly_budget) + "đ"), ("Còn lại" if m["left"] >= 0 else "Đã vượt", vnd(abs(m["left"])) + "đ"), ("Số ngày còn lại", m["days_left"])])}</div>')
    if m["u"] >= 1:
        note("red", "error", "Bạn đã vượt ngân sách tháng. Hãy ưu tiên các khoản thiết yếu.")
    elif m["u"] >= p.warning_level:
        avg = m["spent"] / ss.now.day
        note("amber", "savings", f'Để giữ kế hoạch, mỗi ngày nên chi không quá <b>{vnd(m["per_day"])}đ</b>, trong khi đang chi khoảng {vnd(avg)}đ.')
    else:
        note("green", "check_circle", f'Bạn đang trong ngân sách. Có thể chi khoảng <b>{vnd(m["per_day"])}đ</b> mỗi ngày.')
    if res is not None:
        spending_chart(res)
    if m["rows"] is not None and len(m["rows"]):
        s = build_user_summary(m["rows"], p)
        bars = "".join(f'<div class="cat"><div class="l"><span>{r["category"]}</span><b>{vnd(r["spent"])}đ · {pct(r["spent"] / max(s["spent"].sum(), 1), 0)}</b></div>'
                       f'<div class="b"><i style="width:{r["spent"] / s["spent"].max() * 100:.0f}%"></i></div></div>'
                       for r in s.to_dict("records"))
        st.html(f'<div class="card"><h4>Tiền đã chi vào đâu</h4>{bars}</div>')


def guard_alerts(res) -> None:
    items = pd.DataFrame() if res is None else res[(res["notify"] == 1) & ~res["transaction_id"].isin(ss.cleared)].iloc[::-1]
    if items.empty:
        note("green", "check_circle", "Chưa có cảnh báo nào.")
        return
    for r in items.to_dict("records"):
        tid, status = r["transaction_id"], r["alert_status"]
        tone, icon = {CRITICAL: ("red", "front_hand"), ALERT: ("amber", "error")}.get(
            status, ("red", "savings") if r["crossed_limit"] else ("amber", "savings"))
        state = ("Bạn đã từ chối giao dịch này." if tid in ss.rejected else
                 "Bạn đã xác nhận là chính mình." if tid in ss.confirmed | ss.released else "")
        text = escape(r["message"]) if not (state and status == CRITICAL) else f'Khoản {vnd(r["amount"])}đ từng bị giữ.'
        note(tone, icon, f'<span class="muted">{r["timestamp"]:%H:%M · %d/%m} · {tid}</span><br>{text}'
             + (f"<br><b>{state}</b>" if state else ""))
        if state or status not in (ALERT, CRITICAL):
            continue
        a, b = st.columns(2)
        if status == CRITICAL:
            a.button("Xác thực", key=f"al_ok_{tid}", icon=":material/fingerprint:", width="stretch", on_click=S.release, args=(tid,))
            b.button("Không phải tôi", key=f"al_no_{tid}", width="stretch", on_click=S.reject, args=(tid, r["amount"]))
        else:
            a.button("Đúng là tôi", key=f"al_ok_{tid}", width="stretch", on_click=S.answer_alert, args=(tid, True))
            b.button("Không phải tôi", key=f"al_no_{tid}", width="stretch", on_click=S.answer_alert, args=(tid, False))


def guard_settings(res) -> None:
    p = ss.params
    if "w_budget" not in ss:
        ss.w_budget, ss.w_warning, ss.w_z = vnd(p.monthly_budget), round(p.warning_level * 100), p.z_threshold
    st.text_input("Hạn mức chi tiêu tháng (đồng)", key="w_budget")
    st.slider("Mốc cảnh báo Vàng (% hạn mức)", 50, 95, step=5, key="w_warning")
    st.select_slider("Độ nhạy cảnh báo khoản chi lạ", list(Z_OPTIONS), key="w_z", format_func=Z_OPTIONS.get)
    show_error()
    st.button("Lưu thay đổi", type="primary", key="save", width="stretch", on_click=S.request_auth, args=("save", "guard"))
    if ss.consent_at is not None:
        st.html(f'<div class="card"><h4>Dữ liệu của bạn</h4><span class="muted">Đồng ý lúc {ss.consent_at:%H:%M %d/%m/%Y}, phiên bản nội dung 1.0.</span></div>')
    if res is not None:
        log = res.loc[(res["notify"] == 1) & ~res["transaction_id"].isin(ss.cleared),
                      ["transaction_id", "timestamp", "category", "amount", "alert_status", "message"]]
        a, b = st.columns(2)
        a.download_button("Xuất CSV", log.to_csv(index=False).encode("utf-8-sig"), "lich_su_canh_bao.csv", "text/csv",
                          key="export", width="stretch")
        # Khoản đang giữ phải được xử lý, không xóa được khỏi danh sách
        ids = set(log.loc[log["alert_status"] != CRITICAL, "transaction_id"])
        b.button("Xóa lịch sử", key="clear", width="stretch", on_click=ss.cleared.update, args=(ids,))
    st.button("Tắt tính năng và rút đồng ý", key="disable", type="tertiary", width="stretch",
              on_click=S.request_auth, args=("disable", "guard"))


def auth(_res) -> None:
    action, back = ss.auth
    header("Xác thực lại", back)
    text = {"save": "Đổi hạn mức hoặc ngưỡng cảnh báo", "disable": "Tắt cảnh báo", "unlock": "Mở khóa tài khoản"}[action]
    st.html(f'<div class="center" style="padding:56px 10px 24px"><span class="ms" style="font-size:86px;color:#E4002B">fingerprint</span>'
            f'<p><b>{text}</b></p><span class="muted">Bước này ngăn người chiếm quyền tài khoản tự gỡ lớp bảo vệ. '
            'Bản mẫu chỉ mô phỏng, không thu thập sinh trắc học.</span></div>')
    st.button("Xác thực (mô phỏng)", type="primary", key="auth_ok", width="stretch", on_click=S.finish_auth)


def history(res) -> None:
    header("Lịch sử giao dịch", "home")
    if res is None:
        note("blue", "info", "Chưa có giao dịch nào.")
        return
    d = res
    if ss.enabled:
        pick = st.segmented_control("Lọc", ["Tất cả", "Có cảnh báo"], default="Tất cả", key="w_filter",
                                    label_visibility="collapsed", width="stretch")
        if pick == "Có cảnh báo":
            d = res[res["alert_status"].isin([ALERT, CRITICAL]) | (res["notify"] == 1)]
    html = []
    for r in d.iloc[::-1].head(30).to_dict("records"):
        name = r.get("name")
        name = r["merchant_type"] if not isinstance(name, str) else name
        tid = r["transaction_id"]
        extra, badge = "", ""
        if ss.enabled:
            z = "Chưa đủ 10 giao dịch" if pd.isna(r["z_score"]) else f"{r['z_score']:.2f}".replace(".", ",")
            extra = rows([("Điểm Z", z), ("Tỷ lệ rút số dư", pct(r["r_drain"])), ("Ngân sách sau giao dịch", pct(r["u_t"], 2))])
            if r["alert_status"] in (ALERT, CRITICAL):
                text = ("Đã hủy" if tid in ss.rejected else "Đã xác thực" if tid in ss.released else None) if r["alert_status"] == CRITICAL else None
                badge = pill(r["alert_status"], text)
            elif r["notify"]:
                badge = pill(WARNING, "Chạm mốc ngân sách")
        html.append(f'<details class="tx"><summary><span class="ic">{ms(CAT_ICON[r["category"]])}</span>'
                    f'<span class="m">{escape(name)}<small>{r["timestamp"]:%H:%M · %d/%m} · {r["category"]}</small>{badge}</span>'
                    f'<span class="a">-{vnd(r["amount"])}đ</span></summary><div class="x">{rows([("Mã giao dịch", tid)])}{extra}</div></details>')
    st.html("".join(html) + f'<div class="muted center">Hiển thị {min(len(d), 30)} trên {len(d)} giao dịch, chạm để xem chi tiết</div>')


SCREENS = {f.__name__: f for f in (home, qr, transfer, form, otp, result, hold, consent, guard, auth, history)}


def render() -> None:
    if ss.screen == "form_back":  # quay lại biểu mẫu, giữ nguyên dữ liệu đã nhập
        S.start_payment(**ss.draft)
    res = S.session_result()
    with st.container(key="phone"):
        with st.container(key=f"scr_{ss.screen}", height=760, border=False):
            SCREENS[ss.screen](res)
        if ss.screen in ("home", "guard", "history"):
            nav()
