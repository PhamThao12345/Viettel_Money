"""Bảng điều khiển bên phải: trình diễn, dashboard, kiểm thử, dữ liệu."""
from __future__ import annotations

from datetime import date

import pandas as pd
import streamlit as st

import state as S
from charts import budget_chart, transactions_chart
from data import SCENARIOS, load_raw
from engine import (ALERT, CRITICAL, NORMAL, WARNING, Params, build_user_summary, clean_transactions,
                     detect_anomalies_and_budget, evaluate_alerts, pct, sensitivity_analysis, vnd)
from phone import ms, pill
from testcases import run_test_cases

ss = st.session_state


def num(x, d=2) -> str:
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def tiles(items) -> None:
    st.html('<div class="kpis">' + "".join(
        f'<div class="metric"><small>{k}</small><b>{v}</b><small>{h}</small></div>' for k, v, h in items) + "</div>")


@st.cache_data(show_spinner=False)
def _tests():
    raw, clean, _ = S.dataset()
    return run_test_cases(raw), evaluate_alerts(detect_anomalies_and_budget(clean)), sensitivity_analysis(clean)


# --------------------------------- Trình diễn -------------------------------- #
def set_time() -> None:
    S.reset_clock(pd.Timestamp.combine(ss.w_date, ss.w_time))


def demo() -> None:
    st.markdown("Chọn một kịch bản. Đồng hồ sẽ quay về ngay trước giao dịch đó và biểu mẫu trên điện thoại được điền sẵn; "
                "bạn chỉ cần bấm **Thanh toán** rồi xác thực.")
    for i in (0, 3):
        for col, s in zip(st.columns(3), SCENARIOS[i:i + 3]):
            col.button(f"**{s['title']}**  \n{s['tc']} · {s['id']}", key=f"sc_{s['id']}", width="stretch",
                       on_click=S.start_scenario, args=(s["id"],))
    with st.expander("Tự đặt thời điểm mô phỏng"):
        st.caption("Lịch sử gồm mọi giao dịch trước thời điểm này. Đổi thời điểm sẽ xóa các giao dịch bạn vừa tạo.")
        a, b, c = st.columns([1, 1, 1], vertical_alignment="bottom")
        a.date_input("Ngày", value=S.DEFAULT_NOW.date(), min_value=date(2026, 11, 1), max_value=date(2026, 12, 31),
                     key="w_date", format="DD/MM/YYYY")
        b.time_input("Giờ", value=S.DEFAULT_NOW.time(), key="w_time", step=300)
        c.button("Áp dụng", key="apply_time", width="stretch", on_click=set_time)
    trace()


def trace() -> None:
    st.subheader("Bộ máy xử lý giao dịch vừa rồi", anchor=False)
    r, p = ss.last, ss.params
    if r is None:
        st.info("Thực hiện một giao dịch trên điện thoại (sau khi bật tính năng) để xem từng bước tính toán tại đây.",
                icon=":material/arrow_back:")
        return
    has_z = pd.notna(r["z_score"])
    counted = 0 if r["held"] else r["amount"]
    before = (r["cum_spend"] - counted) / p.monthly_budget
    tiles([
        ("Điểm Z so với thói quen", num(r["z_score"]) if has_z else "Chưa có",
         f"(ln {vnd(r['amount'])} − {num(r['mu'], 4)}) / {num(r['sigma'], 4)}<br>từ {r['n_hist']} khoản {r['category']} trước đó"
         if has_z else f"Mới có {r['n_hist']} khoản cùng danh mục, cần {p.min_history}"),
        ("Tỷ lệ rút số dư R_drain", pct(r["r_drain"], 2), f"{vnd(r['amount'])} / {vnd(r['balance_before'])}"),
        ("Ngân sách lũy kế Uₜ", pct(r["u_t"], 2),
         f"trước giao dịch: {pct(before, 2)}" + ("<br>khoản đang giữ không được cộng" if r["held"] else "")),
    ])
    night = bool(r["is_night"])
    checks = [
        (CRITICAL, f"R_drain ≥ {pct(p.drain_threshold, 0)} và trong khung 0h–5h",
         f"{pct(r['r_drain'])}, lúc {r['timestamp']:%H:%M}", r["r_drain"] >= p.drain_threshold and night),
        (ALERT, f"Z > {num(p.z_threshold, 1)}", f"Z = {num(r['z_score'])}" if has_z else "chưa đủ lịch sử", has_z and r["z_score"] > p.z_threshold),
        (WARNING, f"Uₜ ≥ {pct(p.warning_level, 0)}", f"Uₜ = {pct(r['u_t'], 2)}", r["u_t"] >= p.warning_level),
        (NORMAL, "Không thỏa quy tắc nào ở trên", "", True),
    ]
    html, matched = "", False
    for status, rule, val, ok in checks:
        hit = ok and not matched
        icon = "check_circle" if hit else "remove" if matched else "cancel"
        html += (f'<div class="rule {"hit" if hit else "skip" if matched else ""}">{ms(icon, "i")}<div class="g">{rule}'
                 f'<small>{"Không xét, đã khớp quy tắc trước" if matched else val}</small></div>{pill(status, status)}</div>')
        matched = matched or ok
    st.html(html)
    if r["message"]:
        st.markdown(f"**Thông báo gửi đi:** {r['message']}")
    else:
        st.markdown("**Không gửi thông báo.** Nhãn chỉ hiển thị trong lịch sử để tránh làm phiền.")


# --------------------------------- Dashboard --------------------------------- #
def dashboard() -> None:
    sources = ["Cả tháng 11/2026", "Phiên đang trình diễn"] + (["File tải lên"] if ss.get("upload") is not None else [])
    src = st.segmented_control("Nguồn dữ liệu", sources, default=sources[0], key="w_src")
    src = src if src in sources else sources[0]
    if src == sources[0]:
        res = detect_anomalies_and_budget(S.dataset()[1], ss.params)
    elif src == sources[1]:
        res = S.session_result()
    else:
        res = detect_anomalies_and_budget(ss.upload, ss.params)
    if res is None:
        st.info("Chưa có giao dịch nào trước thời điểm mô phỏng.")
        return
    months = res["timestamp"].dt.to_period("M")
    if months.nunique() > 1:
        options = sorted(months.unique(), reverse=True)
        res = res[months == st.selectbox("Tháng", options, format_func=lambda m: f"{m.month}/{m.year}")]
    p = ss.params
    spent = res["cum_spend"].iloc[-1]
    held = res[res["held"] == 1]
    tiles([
        ("Đã chi", vnd(spent) + "đ", f"{pct(spent / p.monthly_budget)} của hạn mức {vnd(p.monthly_budget)}đ"),
        ("Đang bị giữ", vnd(held["amount"].sum()) + "đ", f"{len(held)} giao dịch chờ xác thực"),
        ("Cần kiểm tra", int((res["alert_status"] == ALERT).sum()), "giao dịch Alert_Anomaly"),
        ("Thông báo đã gửi", int(res["notify"].sum()), f"trên {len(res)} giao dịch"),
    ])
    st.markdown("**Từng giao dịch và các điểm bất thường**")
    st.altair_chart(transactions_chart(res), width="stretch")
    st.markdown("**Tiến độ sử dụng ngân sách tháng**")
    st.altair_chart(budget_chart(res, p), width="stretch")
    st.markdown("**Chi tiêu theo danh mục**")
    s = build_user_summary(res, p)
    table = pd.DataFrame({"Danh mục": s["category"], "Số giao dịch": s["count"], "Đã chi (đồng)": s["spent"].map(vnd),
                          "% hạn mức tháng": s["share"].map(pct)})
    table.loc[len(table)] = ["Tổng cộng", s["count"].sum(), vnd(s["spent"].sum()), pct(s["share"].sum())]
    st.dataframe(table, hide_index=True, width="stretch")
    st.markdown("**Thông báo đã gửi**")
    n = res[res["notify"] == 1]
    st.dataframe(pd.DataFrame({"Mã GD": n["transaction_id"], "Thời điểm": n["timestamp"].dt.strftime("%d/%m %H:%M"),
                               "Nhãn": n["alert_status"], "Nội dung": n["message"]}), hide_index=True, width="stretch")
    st.caption("Dashboard dùng hạn mức và ngưỡng đang đặt trên điện thoại.")


# ---------------------------------- Kiểm thử --------------------------------- #
def tests() -> None:
    cases, m, sens = _tests()
    passed = int((cases["Kết quả"] == "Đạt").sum())
    tiles([
        ("Ca kiểm thử đạt", f"{passed}/{len(cases)}", "chạy lại từ dữ liệu gốc"),
        ("Recall", pct(m["recall"], 0), f"{m['tp']}/{m['n_pos']} giao dịch bất thường; mục tiêu ≥ 80%"),
        ("Cảnh báo giả", pct(m["fpr"]), f"{m['fp']}/{m['n_neg']} giao dịch bình thường; mục tiêu < 5%"),
        ("Số tiền được giữ", vnd(m["held_amount"]) + "đ", f"{m['held_count']} giao dịch rút cạn ban đêm"),
    ])
    st.dataframe(cases[["Mã", "Mô tả", "Kết quả", "Thực tế", "Kỳ vọng", "Đầu vào"]], hide_index=True, width="stretch", height=492,
                 column_config={"Mã": st.column_config.TextColumn(width=60), "Mô tả": st.column_config.TextColumn(width=215),
                                "Kết quả": st.column_config.TextColumn(width=70), "Thực tế": st.column_config.TextColumn(width=235)})
    st.markdown("**Độ nhạy của ngưỡng Z**")
    st.dataframe(sens, hide_index=True, width="stretch")
    st.caption("Tab này luôn dùng tham số mặc định của báo cáo, không phụ thuộc cài đặt trên điện thoại.")


# ----------------------------------- Dữ liệu --------------------------------- #
def data() -> None:
    raw, clean, errors = S.dataset()
    file = st.file_uploader("Phân tích file của bạn (Excel hoặc CSV)", type=["xlsx", "csv"],
                            help="Cần các cột: transaction_id, timestamp, category, amount, balance_before")
    ss.upload = None
    if file is not None:
        try:
            raw = load_raw(file)
            clean, errors = clean_transactions(raw, ss.params)
            if clean.empty:
                raise ValueError("Không còn giao dịch hợp lệ sau khi làm sạch.")
            ss.upload = clean
            st.success("Đã xử lý xong. Mở tab Dashboard và chọn nguồn “File tải lên” để xem biểu đồ.")
        except Exception as e:  # file người dùng có thể hỏng theo nhiều cách
            st.error(f"Không đọc được file: {e}")
            return
    tiles([("Dòng dữ liệu thô", len(raw), ""), ("Giao dịch hợp lệ", len(clean), "đưa vào tính toán"),
           ("Bản ghi lỗi", len(errors), "tách riêng, giữ lý do")])
    st.markdown("**Nhật ký bản ghi lỗi**")
    e = errors[["transaction_id", "timestamp", "category", "amount", "balance_before", "error_type"]]
    st.dataframe(e, hide_index=True, width="stretch")
    st.markdown("**Kết quả từng giao dịch**")
    res = detect_anomalies_and_budget(clean, ss.params)
    cols = ["transaction_id", "timestamp", "category", "amount", "balance_before", "z_score", "r_drain", "cum_spend",
            "u_t", "alert_status", "budget_level", "message"]
    st.dataframe(res[cols], hide_index=True, width="stretch", height=360, column_config={
        "z_score": st.column_config.NumberColumn(format="%.2f"),
        "r_drain": st.column_config.NumberColumn(format="percent"), "u_t": st.column_config.NumberColumn(format="percent")})
    st.download_button("Tải kết quả (CSV)", res.to_csv(index=False).encode("utf-8-sig"), "ket_qua_canh_bao.csv", "text/csv")


def render() -> None:
    names = ["Trình diễn", "Dashboard", "Kiểm thử", "Dữ liệu"]
    tabs = dict(zip(names, st.tabs(names)))
    # Chạy tab Dữ liệu trước để file vừa tải lên có ngay trong nguồn của Dashboard
    for name, fn in (("Dữ liệu", data), ("Trình diễn", demo), ("Dashboard", dashboard), ("Kiểm thử", tests)):
        with tabs[name]:
            fn()
