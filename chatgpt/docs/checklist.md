# Checklist thao tác tay (Claude Code không làm được mấy bước này)

## A. Server — ĐÃ XONG 26/09/2026

Server là backend chung `server.py` ở **https://aiirob.aiilab.vn** (project Vercel `dulich`,
region sin1, Redis Upstash `dulich-kv` ở sin1). DNS Cloudflare zone `aiilab.vn`: CNAME `aiirob`
→ `cname.vercel-dns.com` (DNS only) + TXT `_vercel.aiilab.vn` để xác minh.

Trước khi cho học viên dùng: vào `/admin` → **Quyền truy cập** → **Mã học viên** → tạo mã cho
từng người, gửi riêng cho họ.

## B. Trong ChatGPT (Thanh / admin workspace)
1. Bật developer mode: Settings → Security and login → Developer mode. Workspace chặn thì admin
   bật ở Workspace Settings → Permissions & Roles.
2. https://chatgpt.com/plugins → **+** → URL `https://aiirob.aiilab.vn/mcp`, chọn OAuth. Nếu được hỏi
   CIMD hay DCR: cả hai đều chạy; server chỉ nhận redirect về `https://chatgpt.com/...`.
3. Trình duyệt mở trang đăng nhập → nhập mã học viên (gõ đủ 8 ký tự là hiện tên), hoặc bấm
   "Tiếp tục với tên …" nếu trình duyệt đã nhớ → quay về ChatGPT. Bài chọn trong cuộc trò chuyện.
4. Copy ID trên URL trang quản lý (dạng `plugin_asdk_app_…`) gửi Claude Code, hoặc tự chạy:
   `sh chatgpt/scripts/dong_goi_plugin.sh plugin_asdk_app_…` → `chatgpt/dist/luyen-noi-dulich.zip`.
5. Admin → Plugins → Add → Upload plugin → chọn file zip. (Hoặc plugin cá nhân → **Publish**.)
6. Chọn role được dùng; Installation policy **Available** hoặc **Installed**.
7. KHÔNG gửi lên Plugin Directory công khai.
8. Thử theo `test-prompts.md`, cả chat lẫn Voice (Settings → Voice → Live).
9. Đổi tool/metadata trên server thì vào trang plugin trên chatgpt.com/plugins bấm refresh.

## Nếu upload báo lỗi
- `category: "Education"` không hợp lệ → đổi thành `"Productivity"` trong `plugin/plugin.json`.
- Plugin hiện nhãn "Desktop only" → trong zip có `mcp.json`; script đóng gói đã chặn việc này.
