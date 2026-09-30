# Checklist thao tác tay (Claude Code không làm được mấy bước này)

## A. Server — ĐÃ XONG 26/09/2026

Server là backend chung `server.py` ở **https://aiirob.aiilab.vn** (project Vercel `dulich`,
region sin1, Redis Upstash `dulich-kv` ở sin1). DNS Cloudflare zone `aiilab.vn`: CNAME `aiirob`
→ `cname.vercel-dns.com` (DNS only) + TXT `_vercel.aiilab.vn` để xác minh.

Trước khi cho học viên dùng: vào `/admin` → **Quyền truy cập** → **Mã học viên** → tạo mã cho
từng người, gửi riêng cho họ.

## B. Trong ChatGPT — ĐÃ ĐĂNG KÝ 26/09; gói 1.1.0 đóng 28/09

App đã đăng ký: `asdk_app_6ab78213b2a08191b5157dd8caca432c`, tên plugin do ChatGPT tự đặt
`dev-6ab78213b2a08191b5157dd8caca432c`, tên hiển thị **AiiRob**. Các bước dưới là cho lần làm
lại (workspace mới, đăng ký lại) và cho việc cập nhật.

**Đăng ký lần đầu**
1. Bật developer mode: Settings → Security and login → Developer mode. Workspace chặn thì admin
   bật ở Workspace Settings → Permissions & Roles.
2. https://chatgpt.com/plugins → **+** → URL `https://aiirob.aiilab.vn/mcp`, chọn OAuth. Nếu được hỏi
   CIMD hay DCR: cả hai đều chạy; server chỉ nhận redirect về `https://chatgpt.com/...`.
3. Trình duyệt mở trang đăng nhập → nhập mã học viên (gõ đủ 8 ký tự là hiện tên), hoặc bấm
   "Tiếp tục với tên …" nếu trình duyệt đã nhớ → quay về ChatGPT. Bài chọn trong cuộc trò chuyện.
4. Lấy ID trên URL trang quản lý (dạng `plugin_asdk_app_…`) và **tên plugin** ChatGPT tự đặt
   (`GET /backend-api/ps/plugins/<id>`). Ghi cả hai vào `plugin/.app.json` và trường `name` của
   `plugin/plugin.json`, rồi `sh chatgpt/scripts/dong_goi_plugin.sh plugin_asdk_app_…`
   → `chatgpt/dist/luyen-noi-dulich.zip`.
5. Admin → Plugins → Add → Upload plugin → chọn file zip. (Hoặc plugin cá nhân → **Publish**.)
6. Chọn role được dùng; Installation policy **Available** hoặc **Installed**.
7. KHÔNG gửi lên Plugin Directory công khai.
8. Thử theo `test-prompts.md`, cả chat lẫn Voice (Settings → Voice → Live).

**Việc còn phải làm cho bản khoá kiến thức (30/09)**
1. Deploy nhánh `hoc-kien-thuc` lên Vercel.
2. Settings → Plugins → AiiRob → **Refresh tools**: tool mới `get_step`, `render_page`, `submit_checkpoint`,
   `report_content`, tham số mới ở `start_lesson`, `check_answer`, `save_progress`.
3. **Upload new version** gói 1.2.0 (`chatgpt/dist/luyen-noi-dulich.zip`, skill `hoc-theo-khoa`).
4. Thử theo mục "Khoá kiến thức" của `test-prompts.md`, cả web, iOS và Voice.

**Khi đổi thứ gì đó**
- **Đổi tool hay tham số tool ở server** (`mcp_hoc.py`): deploy xong vào Settings → Plugins →
  AiiRob → **Refresh tools**. ChatGPT chụp danh sách tool lúc đăng ký và không tự cập nhật; bỏ
  bước này thì model vẫn gọi tool cũ. Kiểm bằng
  `GET /backend-api/aip/connectors/asdk_app_6ab78213b2a08191b5157dd8caca432c?include_actions=true`.
- **Đổi skill, mô tả, icon** (`chatgpt/plugin/`): tăng `version` trong `plugin.json`, đóng gói
  lại, rồi **Upload new version**. Giữ nguyên `name` = `dev-6ab78…`.

## Nếu upload báo lỗi
- `Plugin upload name must match the existing plugin` → `name` trong `plugin.json` phải là tên
  plugin đang có (`dev-6ab78…`), không phải tên tự chọn.
- `category: "Education"` không hợp lệ → đổi thành `"Productivity"` trong `plugin/plugin.json`.
- Plugin hiện nhãn "Desktop only" → trong zip có `mcp.json`; script đóng gói đã chặn việc này.
