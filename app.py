"""Điểm khởi chạy Streamlit:  streamlit run app.py"""
import streamlit as st

from guard import panels, phone, state
from guard.styles import CSS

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
