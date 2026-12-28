"""Hai biểu đồ dashboard (Hình 4 của báo cáo)."""
import altair as alt
import pandas as pd

from engine import ALERT, CRITICAL, Params, vnd

BLUE, AMBER, RED, INK, MUTED = "#2A78D6", "#F0A30A", "#D21F3C", "#1D1D22", "#6E6E78"
GROUPS = ["Không có cảnh báo bất thường", "Alert_Anomaly", "Critical_Block"]
X = alt.X("timestamp:T", title=None, axis=alt.Axis(format="%d/%m", grid=False, labelFlush=False))


def _style(chart, height):
    return (chart.properties(height=height, background="transparent")
            .configure_view(strokeWidth=0)
            .configure_axis(gridColor="#ECEBEF", domainColor="#C9C8CF", tickColor="#C9C8CF",
                            labelColor=MUTED, titleColor=MUTED, labelFontSize=12)
            .configure_legend(symbolSize=130, symbolStrokeWidth=0, labelColor=INK, labelFontSize=12, labelLimit=260))


def transactions_chart(res: pd.DataFrame, height=300):
    d = res[["timestamp", "transaction_id", "category", "amount", "alert_status", "z_score", "r_drain"]].copy()
    d["group"] = d["alert_status"].where(d["alert_status"].isin([ALERT, CRITICAL]), GROUPS[0])
    d["mark_size"] = d["group"].map(dict(zip(GROUPS, [45, 190, 220])))
    d["tien"] = d["amount"].map(lambda v: vnd(v) + "đ")
    ch = alt.Chart(d).mark_point(filled=True, stroke="#fff", strokeWidth=1, opacity=0.9).encode(
        x=X,
        y=alt.Y("amount:Q", title="Số tiền (đồng, thang log)", scale=alt.Scale(type="log"),
                axis=alt.Axis(values=[1e4, 1e5, 1e6, 1e7], labelExpr="replace(format(datum.value, ','), /,/g, '.')")),
        color=alt.Color("group:N", scale=alt.Scale(domain=GROUPS, range=[BLUE, AMBER, RED]),
                        legend=alt.Legend(title=None, orient="top")),
        shape=alt.Shape("group:N", scale=alt.Scale(domain=GROUPS, range=["circle", "triangle-up", "cross"]),
                        legend=alt.Legend(title=None, orient="top")),
        size=alt.Size("mark_size:Q", scale=None, legend=None),
        order=alt.Order("rank:Q"),
        tooltip=[alt.Tooltip("transaction_id:N", title="Mã GD"),
                 alt.Tooltip("timestamp:T", title="Thời điểm", format="%H:%M %d/%m"),
                 alt.Tooltip("category:N", title="Danh mục"), alt.Tooltip("tien:N", title="Số tiền"),
                 alt.Tooltip("alert_status:N", title="Nhãn"), alt.Tooltip("z_score:Q", title="Z", format=".2f"),
                 alt.Tooltip("r_drain:Q", title="R_drain", format=".1%")],
    ).transform_calculate(rank=f"indexof({GROUPS}, datum.group)")
    return _style(ch, height)


def budget_chart(res: pd.DataFrame, params: Params, height=280):
    d = res[["timestamp", "transaction_id", "u_t", "cum_spend", "crossed_warning", "crossed_limit"]].copy()
    d["luy_ke"] = d["cum_spend"].map(lambda v: vnd(v) + "đ")
    top = max(1.12, float(d["u_t"].max()) * 1.06)
    y = alt.Y("u_t:Q", title="% hạn mức tháng", scale=alt.Scale(domain=[0, top]), axis=alt.Axis(format=".0%", tickCount=6))
    tip = [alt.Tooltip("timestamp:T", title="Thời điểm", format="%H:%M %d/%m"),
           alt.Tooltip("transaction_id:N", title="Mã GD"),
           alt.Tooltip("luy_ke:N", title="Đã chi"), alt.Tooltip("u_t:Q", title="Uₜ", format=".2%")]
    line = alt.Chart(d).mark_line(color=BLUE, strokeWidth=2, interpolate="step-after").encode(x=X, y=y)
    marks = pd.DataFrame([{"v": params.warning_level, "t": f"Mốc Vàng {params.warning_level:.0%}", "c": AMBER},
                          {"v": 1.0, "t": "Mốc Đỏ 100%", "c": RED}])
    base = alt.Chart(marks)
    rules = base.mark_rule(strokeDash=[5, 4], strokeWidth=1.5).encode(y="v:Q", color=alt.Color("c:N", scale=None))
    labels = base.mark_text(align="left", dx=4, dy=-7, color=MUTED, fontSize=12).encode(y="v:Q", x=alt.value(0), text="t:N")
    layers = [rules, labels, line]
    for col, color in [("crossed_warning", AMBER), ("crossed_limit", RED)]:
        hit = d[d[col] == 1]
        if len(hit):
            layers.append(alt.Chart(hit).mark_point(filled=True, size=130, color=color, stroke=INK, strokeWidth=1.2,
                                                    opacity=1).encode(x=X, y=y, tooltip=tip))
    near = alt.selection_point(nearest=True, on="pointerover", fields=["timestamp"], empty=False)
    hover = alt.Chart(d).mark_point(size=80, filled=True, color=BLUE).encode(
        x=X, y=y, tooltip=tip, opacity=alt.condition(near, alt.value(1), alt.value(0))).add_params(near)
    return _style(alt.layer(*layers, hover), height)
