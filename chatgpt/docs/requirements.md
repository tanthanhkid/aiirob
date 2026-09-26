# Yêu cầu — plugin ChatGPT luyện nói (chốt 26/09/2026)

| câu hỏi | trả lời |
|---|---|
| Làm gì | Truyền master prompt + toàn bộ bài học của MỘT sản phẩm vào ChatGPT để học viên luyện nói |
| Chọn sản phẩm ở đâu | Trên trang đăng nhập OAuth, cùng lúc với nhập tên + mã truy cập |
| Xác thực | Máy chủ OAuth 2.1 tự làm trong server (không Auth0, không IdP) |
| Ngôn ngữ server | Python, chung repo dulich-mvp; dùng `kho.py` lúc xuất ảnh chụp |
| Người dùng | Nhân viên trong workspace ChatGPT (publish trong workspace, không lên Directory công khai) |
| Hạ tầng | Vercel + tên miền riêng (**tên miền: chưa chốt**) |
| Nơi lưu tiến độ | Redis Upstash qua Vercel Marketplace (Vercel không ghi được file) |

Lệch so với file hướng dẫn gốc, và vì sao:

- **Python thay TypeScript**: Thanh chọn, để dùng lại `kho.py` (luật ghim bản, khối prompt).
- **Không Auth0, không mã mời riêng**: bước chọn sản phẩm thay cho bước nhập mã mời; mã truy cập
  dùng chung chặn người lạ. Hệ quả: không có `email_verified`, không chặn theo tên miền được.
- **Không có bộ tool mặc định** (quy định, ngày phép, ticket IT): plugin này chỉ dạy bài.
- **`.app.json` dùng `asdk_app_…`**, không phải `plugin_asdk_app_…` như file hướng dẫn ghi —
  theo mẫu thật `openai/plugins` (Notion, Linear). Script đóng gói tự bỏ tiền tố `plugin_`.
- **Chấm và lưu tách hai tool** để Voice không bị bắt bấm duyệt sau mỗi câu (xem `cong_cu.py`).
