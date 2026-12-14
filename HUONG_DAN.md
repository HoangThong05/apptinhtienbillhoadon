# Hướng dẫn: Supabase + Chatbot AI cho app Order Nhà Hàng

Bản này gộp cả hai việc vào một bộ code:

1. **Lưu order vào Supabase.** Streamlit Cloud xóa file trên máy chủ mỗi khi app khởi động lại, nên `history.csv` cũ bị mất. Supabase là database PostgreSQL miễn phí nằm ngoài nên dữ liệu được giữ lại.
2. **Chatbot AI miễn phí bằng Google Gemini:**
   - Trang **🤖 Trợ lý AI** cho khách: hỏi món, giá, gợi ý combo theo số người hoặc ngân sách, tính tạm tiền (có giảm 5% cho bill trên 1 triệu).
   - Tab **🤖 Hỏi AI về doanh thu** trong trang Admin: hỏi món bán chạy, doanh thu theo ngày, tháng, bàn, giờ.

Ngoài ra code đã sửa thêm mấy lỗi:
- Giờ lưu theo **giờ Việt Nam**. Máy chủ chạy giờ UTC nên code cũ ghi sai "khung giờ vàng" lệch 7 tiếng.
- Mật khẩu Admin không còn viết cứng trong code (`123456`) mà đọc từ Secrets.
- `st.set_page_config` được đưa lên làm lệnh đầu tiên, và `use_container_width` (sắp bị gỡ) được đổi thành `width="stretch"`.
- Nếu lưu lên Supabase bị lỗi, giỏ hàng vẫn được giữ để thanh toán lại.

## Các file

| File | Việc cần làm |
|---|---|
| `app.py` | Thay file cũ |
| `db.py` | File mới, phần đọc/ghi Supabase |
| `chatbot.py` | File mới, phần chatbot Gemini |
| `requirements.txt` | Thay file cũ |
| `create_table.sql` | Chạy một lần trong Supabase (Bước 2) |
| `.streamlit/secrets.toml.example` | Mẫu Secrets |
| `.gitignore` | Để không lỡ đưa `secrets.toml` lên GitHub |

---

## Bước 1. Tạo project Supabase
1. Vào https://supabase.com, bấm **Start your project** và đăng nhập bằng GitHub.
2. Bấm **New project**:
   - Đặt tên, ví dụ `order-nha-hang`.
   - Tạo Database password và lưu lại.
   - Region chọn **Southeast Asia (Singapore)**.
3. Dùng gói Free là đủ. Chờ 1–2 phút để project khởi tạo xong.

> Gói Free sẽ tạm dừng project nếu 7 ngày không có hoạt động. Khi đó bạn vào dashboard bấm **Restore**, dữ liệu vẫn còn nguyên.

## Bước 2. Tạo bảng
1. Mở **SQL Editor** → **New query**.
2. Dán toàn bộ nội dung `create_table.sql` rồi bấm **Run**. Thấy "Success" là xong.
3. Kiểm tra trong **Table Editor**: phải có bảng `order_history`.

Bảng đã bật RLS và không có policy nào. Vì vậy chỉ app (dùng secret key) mới đọc/ghi được, người ngoài không xem được doanh thu.

## Bước 3. Lấy URL và khóa Supabase
- **Project URL**: bấm **Connect** ở đầu trang (hoặc vào Project Settings → Data API), copy địa chỉ dạng `https://xxxx.supabase.co`.
- **Secret key**: vào Project Settings → **API Keys**, mục **Secret keys**, copy khóa `sb_secret_...`. Project cũ không có mục này thì dùng khóa **service_role** ở tab Legacy.

> Đừng dùng *publishable/anon key*: vì bảng đã bật RLS nên app sẽ báo lỗi `row-level security`.

## Bước 4. Lấy API key Gemini (miễn phí)
1. Mở https://aistudio.google.com/apikey và đăng nhập tài khoản Google.
2. Bấm **Create API key**, copy chuỗi bắt đầu bằng `AIza...`.

> Gói miễn phí có giới hạn số lượt hỏi mỗi phút và mỗi ngày (xem trong AI Studio). Google cũng có thể dùng nội dung hỏi đáp của gói miễn phí để cải thiện sản phẩm. Vì vậy code chỉ gửi **số liệu tổng hợp**, không gửi từng giao dịch.

## Bước 5. Cập nhật code trên GitHub
Vào repo `apptinhtienbillhoadon` → **Add file** → **Upload files**. Kéo thả các file sau rồi bấm **Commit changes**:
- `app.py`, `db.py`, `chatbot.py`, `requirements.txt`, `create_table.sql`, `.gitignore`, `HUONG_DAN.md`

Nếu bạn dùng git trên máy:
```bash
git add app.py db.py chatbot.py requirements.txt create_table.sql .gitignore HUONG_DAN.md
git commit -m "Lưu order vào Supabase, thêm chatbot Gemini"
git push
```

## Bước 6. Khai báo Secrets trên Streamlit Cloud
1. Vào https://share.streamlit.io, chọn app → **⋮** → **Settings** → **Secrets**.
2. Dán nội dung sau (thay bằng giá trị thật) rồi bấm **Save**:
```toml
SUPABASE_URL = "https://xxxx.supabase.co"
SUPABASE_KEY = "sb_secret_..."
ADMIN_PASSWORD = "mat-khau-moi-cua-ban"
GEMINI_API_KEY = "AIza..."
```
3. App sẽ tự khởi động lại. Nếu không, bấm **Reboot app**.

## Bước 7. Kiểm tra
1. Trang **🍽️ Order**: thêm 1–2 món rồi bấm **💳 Thanh toán**. Thấy thông báo "Đã lưu lên Supabase" là được.
2. Vào Supabase → **Table Editor** → `order_history`: phải thấy các dòng vừa thêm.
3. Bấm **Reboot app** trên Streamlit, sau đó vào **🔑 Admin**: dữ liệu vẫn còn.
4. Trang **🤖 Trợ lý AI**: hỏi "4 người, 1 triệu nên gọi gì?".
5. Tab **🤖 Hỏi AI về doanh thu**: hỏi "Món nào bán chạy nhất?".

## Chạy thử trên máy (tùy chọn)
```bash
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # rồi điền giá trị thật
streamlit run app.py
```

## Lỗi thường gặp

| Lỗi | Cách sửa |
|---|---|
| `KeyError: 'SUPABASE_URL'` / `st.secrets has no key` | Chưa dán Secrets ở Bước 6, hoặc gõ sai tên |
| `Could not find the table 'public.order_history'` | Chưa chạy `create_table.sql` ở Bước 2 |
| `new row violates row-level security policy` | Đang dùng publishable/anon key, đổi sang secret key |
| `Invalid API key` (Supabase) | Copy thiếu ký tự, hoặc dán nhầm URL vào chỗ key |
| "Đã hết lượt hỏi miễn phí" | Gemini free bị giới hạn, đợi khoảng 1 phút rồi hỏi lại |
| "API key Gemini không hợp lệ" | Kiểm tra lại `GEMINI_API_KEY` |
| Lỗi model không tồn tại | Thêm dòng `GEMINI_MODEL = "gemini-2.5-flash"` vào Secrets |
| Không đăng nhập được Admin | Kiểm tra `ADMIN_PASSWORD` trong Secrets |
| Dữ liệu Admin chậm cập nhật | Dữ liệu được cache 30 giây, bấm **🔄 Tải lại dữ liệu** để xem ngay |

**Lưu ý:** dữ liệu cũ trong `history.csv` (nếu còn) không tự chuyển sang. Doanh thu lưu theo giá từng món như code cũ, chưa trừ phần giảm 5%.
