"""Điểm khởi chạy Streamlit:  streamlit run app.py"""
import streamlit as st

import panels
import phone
import state
from styles import CSS

# Giao diện thiết kế cho nền sáng; đặt tại đây phòng khi thiếu .streamlit/config.toml
for key, value in {"base": "light", "primaryColor": "#E4002B", "backgroundColor": "#F6F5F7",
                   "secondaryBackgroundColor": "#FFFFFF", "textColor": "#1D1D22"}.items():
    try:
        st._config.set_option(f"theme.{key}", value)
    except Exception:  # API nội bộ, có thể đổi ở phiên bản sau
        break

st.set_page_config(page_title="Cảnh báo & Ngân sách thông minh", page_icon=":material/shield:", layout="wide")
st.html(CSS)
state.init()

st.markdown("### Cảnh báo giao dịch bất thường & Kiểm soát ngân sách thông minh")
st.caption("Bản mẫu học tập mô phỏng tính năng đề xuất cho Viettel Money. Không phải ứng dụng chính thức; mọi dữ liệu, "
           "tên và giao dịch đều là giả định.")

left, right = st.columns([0.38, 0.62], gap="large")
with left:
    phone.render()
with right:
    panels.render()
