# Checklist thao tác tay (Claude Code không làm được mấy bước này)

## A. Server — ĐÃ XONG 26/09/2026

Server là backend chung `server.py` ở **https://aiirob.aiilab.vn** (project Vercel `dulich`,
region sin1, Redis Upstash `dulich-kv` ở sin1). DNS Cloudflare zone `aiilab.vn`: CNAME `aiirob`
→ `cname.vercel-dns.com` (DNS only) + TXT `_vercel.aiilab.vn` để xác minh.

Trước khi cho học viên dùng: vào `/admin` → **Tài khoản** → tạo tài khoản (vai học viên / giáo viên)
cho từng người, gửi riêng tên đăng nhập + mật khẩu; cấp bài ở **Quyền truy cập**. (Mã học viên ở
Quyền truy cập vẫn dùng được, làm đường lui.) Tài khoản thử `hocvien`/`giaovien` trên production có
mật khẩu yếu cố ý — đổi trước khi đưa người thật vào.

## B. Trong ChatGPT — ĐÃ ĐĂNG KÝ 26/09; gói đang chạy 1.3.0 (upload 01/10), 1.3.1 chờ upload

App đã đăng ký: `asdk_app_6ab78213b2a08191b5157dd8caca432c`, tên plugin do ChatGPT tự đặt
`dev-6ab78213b2a08191b5157dd8caca432c`, tên hiển thị **AiiRob**. Các bước dưới là cho lần làm
lại (workspace mới, đăng ký lại) và cho việc cập nhật.

**Đăng ký lần đầu**
1. Bật developer mode: Settings → Security and login → Developer mode. Workspace chặn thì admin
   bật ở Workspace Settings → Permissions & Roles.
2. https://chatgpt.com/plugins → **+** → URL `https://aiirob.aiilab.vn/mcp`, chọn OAuth. Nếu được hỏi
   CIMD hay DCR: cả hai đều chạy. Redirect nhận `https://chatgpt.com/...` và loopback (Claude Code);
   tài khoản học viên bị chặn ở loopback lúc cấp mã.
3. Trình duyệt mở trang đăng nhập → tên đăng nhập + mật khẩu (hoặc mở phần gập "Có mã…" để nhập mã;
   gõ đủ 8 ký tự là hiện tên), hoặc bấm "Tiếp tục với tên …" nếu trình duyệt đã nhớ → quay về
   ChatGPT. Bài chọn trong cuộc trò chuyện; vai (học viên / giáo viên) theo tài khoản.
4. Lấy ID trên URL trang quản lý (dạng `plugin_asdk_app_…`) và **tên plugin** ChatGPT tự đặt
   (`GET /backend-api/ps/plugins/<id>`). Ghi cả hai vào `plugin/.app.json` và trường `name` của
   `plugin/plugin.json`, rồi `sh chatgpt/scripts/dong_goi_plugin.sh plugin_asdk_app_…`
   → `chatgpt/dist/luyen-noi-dulich.zip`.
5. Admin → Plugins → Add → Upload plugin → chọn file zip. (Hoặc plugin cá nhân → **Publish**.)
6. Chọn role được dùng; Installation policy **Available** hoặc **Installed**.
7. KHÔNG gửi lên Plugin Directory công khai.
8. Thử theo `test-prompts.md`, cả chat lẫn Voice (Settings → Voice → Live).

**Bản khoá kiến thức + hai vai — ĐÃ LÀM 01/10**: deploy, Refresh tools (25 tool), upload gói 1.3.0
(skill `hoc-theo-khoa` + `soan-khoa`). Còn treo: thử theo mục "Khoá kiến thức" của `test-prompts.md`
trên iOS và Voice (web đã thử).

**Gói 1.3.1 (03/10) — CHƯA upload**: chỉ đổi lời hai skill (mỗi phần một trang; `list_courses`,
`update_course_info`). `sh chatgpt/scripts/dong_goi_plugin.sh` → **Upload new version**; không cần
Refresh tools vì server không đổi tool.

**Vòng 2 bé 6 tuổi (03/10, #72 #73 #74) — server đổi tham số tool ⇒ PHẢI Refresh tools**: `check_answer` thêm
`answer` (bí danh `learner_said`, nay cả hai tuỳ chọn), `save_progress.idempotency_key` thành tuỳ chọn, kết quả
`start_lesson`/`check_answer` có field mới (`mo_buoi`, `bai_khac`, `goi_y`, `moi_noi_lai`, `loi_khop`, `khen`). Sau khi
deploy: Settings → Plugins → AiiRob → **Refresh tools**, rồi KIỂM `updated_at` ở
`GET /backend-api/aip/connectors/asdk_app_6ab78213b2a08191b5157dd8caca432c?include_actions=true` (lần bấm đầu có khi
không ăn); bỏ bước này thì ChatGPT vẫn dùng schema cũ (`learner_said` + `idempotency_key` bắt buộc). Không cần
upload lại plugin vì skill không đổi.

**Khi đổi thứ gì đó**
- **Đổi tool hay tham số tool ở server** (`mcp_hoc.py`, `mcp_soan.py`): deploy xong vào Settings →
  Plugins → AiiRob → **Refresh tools**, rồi KIỂM `updated_at` (lần bấm đầu có khi không ăn). ChatGPT chụp danh
  sách tool lúc đăng ký và không tự cập nhật; bỏ bước này thì model vẫn gọi tool cũ. Kiểm bằng
  `GET /backend-api/aip/connectors/asdk_app_6ab78213b2a08191b5157dd8caca432c?include_actions=true`.
- **Đổi skill, mô tả, icon** (`chatgpt/plugin/`): tăng `version` trong `plugin.json`, đóng gói
  lại, rồi **Upload new version**. Giữ nguyên `name` = `dev-6ab78…`.

## Nếu upload báo lỗi
- `Plugin upload name must match the existing plugin` → `name` trong `plugin.json` phải là tên
  plugin đang có (`dev-6ab78…`), không phải tên tự chọn.
- `category: "Education"` không hợp lệ → đổi thành `"Productivity"` trong `plugin/plugin.json`.
- Plugin hiện nhãn "Desktop only" → trong zip có `mcp.json`; script đóng gói đã chặn việc này.
