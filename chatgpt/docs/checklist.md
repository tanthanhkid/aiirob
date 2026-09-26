# Checklist thao tác tay (Claude Code không làm được mấy bước này)

## A. Deploy server — ĐÃ XONG 26/09/2026

Production: **https://aiirob.aiilab.vn** (project Vercel `dulich-chatgpt`, team tanthanhkids-projects).
DNS ở Cloudflare zone `aiilab.vn`: CNAME `aiirob` → `cname.vercel-dns.com` (DNS only, không proxy —
bật proxy cam là Vercel không cấp được chứng chỉ), và TXT `_vercel.aiilab.vn` để xác minh.
Redis: Upstash `dulich-chatgpt-kv` qua Vercel Marketplace. Đã smoke test trọn luồng CIMD + DCR.

Các bước gốc, giữ lại để dựng lại khi cần:
1. Chốt tên miền, ví dụ `aiirob.aiilab.vn` → trỏ DNS về Vercel.
2. Tạo project Vercel **riêng**, root = `chatgpt/` (repo gốc đã có project Vercel cho design system).
3. Nối Redis Upstash từ Vercel Marketplace vào project đó (bơm `KV_REST_API_URL`, `KV_REST_API_TOKEN`).
4. Đặt env: `BASE_URL=https://aiirob.aiilab.vn`, `BI_MAT` (`openssl rand -hex 32`), `MA_TRUY_CAP`, `TEN_TRO_LY`.
5. `.venv/bin/python chatgpt/xuat.py && cd chatgpt && vercel deploy --prod`.
6. Kiểm từ Internet:
   - `https://aiirob.aiilab.vn/healthz` → `ok`
   - `https://aiirob.aiilab.vn/.well-known/oauth-protected-resource` → JSON, `resource` = `…/mcp`
   - `POST https://aiirob.aiilab.vn/mcp` không token → `401` kèm `WWW-Authenticate`

## B. Trong ChatGPT (Thanh / admin workspace)
1. Bật developer mode: Settings → Security and login → Developer mode. Workspace chặn thì admin
   bật ở Workspace Settings → Permissions & Roles.
2. https://chatgpt.com/plugins → **+** → URL `https://aiirob.aiilab.vn/mcp`, chọn OAuth. Nếu được hỏi
   CIMD hay DCR: cả hai đều chạy; server chỉ nhận redirect về `https://chatgpt.com/...`.
3. Trình duyệt mở trang đăng nhập của mình → gõ tên, mã, chọn bài → quay về ChatGPT.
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
