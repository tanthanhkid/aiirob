# Yêu cầu — plugin ChatGPT luyện nói (chốt 26/09/2026, soát lại theo mã 30/09)

| câu hỏi | trả lời |
|---|---|
| Làm gì | Truyền master prompt + toàn bộ bài học của sản phẩm học viên chọn vào ChatGPT để luyện nói |
| Chọn sản phẩm ở đâu | **Trong cuộc trò chuyện** — tham số `lesson` của tool (`list_lessons` → `start_lesson`). Trang đăng nhập OAuth chỉ hỏi mã học viên (#35, 28/09). Bản 26/09 chọn bài ở trang đăng nhập và chốt bài vào token: đổi bài phải ngắt kết nối plugin |
| Xác thực | Máy chủ OAuth 2.1 tự làm trong server (không Auth0, không IdP); danh tính = **ID học viên** (`kho.tao_hv`), đăng nhập bằng mã admin cấp (1 người = 1 mã, không hết hạn; đổi mã là mã cũ chết, tiến độ giữ nguyên). Token mang ID + dấu băm mã, mỗi lần gọi tool kiểm lại mã còn hiệu lực |
| Ngôn ngữ server | Python, chung repo dulich-mvp; dùng `kho.py` lúc xuất ảnh chụp |
| Người dùng | Nhân viên trong workspace ChatGPT (publish trong workspace, không lên Directory công khai) |
| Hạ tầng | MỘT backend (`server.py`) trên Vercel, tên miền `aiirob.aiilab.vn`; viết để chuyển đi đâu cũng chỉ đổi biến môi trường |
| Nơi lưu | `kho.py` qua `luu_tru.py`: Redis Upstash (sin1) trên Vercel, file JSON khi chạy máy — web và ChatGPT chung một kho |

Lệch so với file hướng dẫn gốc, và vì sao:

- **Python thay TypeScript**: Thanh chọn, để dùng lại `kho.py` (luật ghim bản, khối prompt).
- **Không Auth0**: mã học viên do /admin cấp thay cho IdP. Hệ quả: không có `email_verified`,
  không chặn theo tên miền workspace được.
- **Không có bộ tool mặc định** (quy định, ngày phép, ticket IT): plugin này chỉ dạy bài.
- **`.app.json` dùng `asdk_app_…`**, không phải `plugin_asdk_app_…` như file hướng dẫn ghi —
  theo mẫu thật `openai/plugins` (Notion, Linear). Script đóng gói tự bỏ tiền tố `plugin_`.
- **Chấm và lưu tách hai tool** để Voice không bị bắt bấm duyệt sau mỗi câu (xem docstring `mcp_hoc.py`).
