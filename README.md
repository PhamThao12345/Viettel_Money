# Cảnh báo giao dịch bất thường & Kiểm soát ngân sách thông minh

Bản mẫu Streamlit cho bài tập lớn môn Công nghệ tài chính: tính năng đề xuất cho Viettel Money.

> Đây là bản mô phỏng phục vụ học tập, không phải ứng dụng chính thức của Viettel. Dữ liệu, tên người, tên cửa hàng
> và giao dịch đều là giả định. Ứng dụng không kết nối hệ thống thanh toán và không thu thập OTP hay sinh trắc học thật.



## Chạy trên máy

```bash
pip install -r requirements.txt
```

```bash
streamlit run app.py
```

## Đưa lên Streamlit Community Cloud

1. Đăng nhập <https://share.streamlit.io> bằng tài khoản GitHub.
2. Chọn **Create app**, chọn kho mã này, nhánh `main`, tệp chính `app.py`.
3. Bấm **Deploy**. Không cần khai báo secrets.

## Hai cách mở

- Địa chỉ thường: chỉ có giao diện ứng dụng. Mở bằng điện thoại thì tràn toàn màn hình.
- Thêm `?demo=1` vào cuối địa chỉ: hiện thêm kịch bản, dashboard, kiểm thử và dữ liệu.

## Cách trình diễn theo kịch bản

1. Mở địa chỉ có `?demo=1`. Ở tab **Trình diễn**, chọn một kịch bản, ví dụ *Rút cạn ví lúc 02:57*.
2. Lần đầu, điện thoại hiện màn hình đồng ý xử lý dữ liệu. Tích ô đồng ý và bấm **Bật tính năng**.
3. Bấm **Thanh toán** hoặc **Tiếp tục**, rồi nhập mã mô phỏng `123456` hoặc dùng vân tay giả lập.
4. Bảng bên phải hiện Z, R_drain, Uₜ và quy tắc đã khớp.

| Kịch bản | Ca kiểm thử | Nhãn |
|---|---|---|
| Giao dịch bình thường | TC01 | `Normal` |
| Khoản mua sắm cao bất thường | TC06 | `Alert_Anomaly` |
| Rút cạn ví lúc 02:57 | TC02a | `Critical_Block` |
| Chạm mốc 80% ngân sách | TC03a | `Warning_Budget` |
| Vượt 100% ngân sách | TC03b | `Warning_Budget` |
| Giao dịch đêm nhưng nhỏ | TC07 | `Normal` |

## Logic xử lý

| Chỉ số | Công thức |
|---|---|
| Điểm Z | `(ln Xᵢ − μₖ) / σₖ`, với μₖ, σₖ tính từ các giao dịch **trước đó** cùng danh mục, cần ít nhất 10 giao dịch |
| Tỷ lệ rút số dư | `R_drain = Xᵢ / số dư ngay trước giao dịch` |
| Ngân sách lũy kế | `Uₜ = Σ Xⱼ(1 − Hⱼ) / hạn mức tháng`, `Hⱼ = 1` nếu khoản đang bị giữ |

Giao dịch nhận nhãn của quy tắc đầu tiên thỏa mãn:

1. `Critical_Block`: R_drain ≥ 70% **và** trong khung 0h–5h. Giữ giao dịch, chờ xác thực.
2. `Alert_Anomaly`: Z > 2,5. Vẫn thực hiện, gửi thông báo kiểm tra.
3. `Warning_Budget`: Uₜ ≥ 80%. Chỉ gửi thông báo tại đúng giao dịch vượt mốc 80% hoặc 100%.
4. `Normal`: các trường hợp còn lại.

## Cấu trúc mã

| Tệp | Nội dung |
|---|---|
| `app.py` | Điểm khởi chạy, chọn chế độ hiển thị |
| `engine.py` | Lõi xử lý: làm sạch, ba chỉ số, phân loại, thông báo, đánh giá. Không phụ thuộc Streamlit |
| `data.py` | Đọc dữ liệu, khai báo kịch bản |
| `testcases.py` | 13 ca kiểm thử của báo cáo |
| `state.py` | Trạng thái phiên và luồng nghiệp vụ (thanh toán, giữ, mở giữ, khóa) |
| `phone.py` | Các màn hình điện thoại |
| `panels.py`, `charts.py` | Bảng điều khiển và biểu đồ |
| `styles.py` | CSS |
| `viettel_money_du_lieu_dau_vao.xlsx` | Dữ liệu mô phỏng: 313 dòng thô, 305 hợp lệ, 8 bản ghi lỗi |
| `tests/` | Kiểm thử lõi xử lý và luồng giao diện |

## Kiểm thử

```bash
pip install pytest
```

```bash
python -m pytest -q
```

## Quy ước và giới hạn của bản mẫu

- Số dư trên điện thoại là số dư khả dụng: khoản bị giữ được phong tỏa và hoàn lại khi người dùng chọn “Không phải tôi”.
- Khi người dùng xác thực, khoản bị giữ được cộng vào ngân sách nhưng vẫn mang nhãn `Critical_Block` để kiểm toán.
- “Quét QR” là chọn từ danh sách đơn vị giả định, không dùng camera.
- Đổi ngưỡng có hiệu lực ngay sau khi xác thực; bản thật cần thêm thời gian chờ và SMS như ma trận rủi ro đã nêu.
- Trạng thái nằm trong phiên trình duyệt; tải lại trang sẽ bắt đầu lại từ đầu.
