# Plugin ChatGPT — luyện nói theo bài đã chọn

Học viên mở ChatGPT (web, iOS, Android, cả Voice), kết nối plugin. Trang đăng nhập OAuth chỉ
hỏi **mã học viên** (admin cấp ở /admin → Quyền truy cập); trình duyệt đã từng mở link riêng
`/v/<mã>` hay học trên web thì chỉ còn một nút "Tiếp tục với tên …". Học bài nào thì chọn
**ngay trong cuộc trò chuyện** ("cho mình học bài khách sạn" → `list_lessons` + `start_lesson`),
không phải ngắt kết nối. ChatGPT dạy đúng bài: master prompt của sản phẩm, từng câu mẫu, chấm
nghiêm như bản giọng nói, và nhớ học tới đâu — **cùng tiến độ với trang web**.

Server không nằm ở thư mục này: nó là chính backend `server.py` ở gốc repo (route `/mcp`,
`/authorize`, `/token`, `/register`, `/.well-known/...`), đang chạy ở **https://aiirob.aiilab.vn**.
Thư mục này chỉ giữ **gói plugin** để upload vào ChatGPT và tài liệu.

```
ChatGPT ── skill luyen-noi (plugin/skills) ── gọi tool qua MCP, Bearer token của học viên
   │
   ▼
server.py ─ /authorize: mã học viên (hoặc cookie nhớ người) ─ OAuth tự làm (oauth.py), không trạng thái
          └ /mcp: list_lessons · start_lesson · check_answer · save_progress · get_profile (mcp_hoc.py)
                        │
                     kho.py ── Redis (Vercel) hoặc du_lieu/ (máy) ── CÙNG kho với trang web
```

**Concept suy đoán trước KHÔNG đi theo sang đây.** ChatGPT tự nghe, tự nghĩ, tự nói; không có
chỗ nào để sinh sẵn nhánh hay audio. Thứ đi theo là nội dung (master prompt, `muc_tieu`,
`chap_nhan`, `loi_thuong_gap`), luật chấm nghiêm, và luật ghim bản.

## Đóng gói plugin

```sh
sh chatgpt/scripts/dong_goi_plugin.sh        # → chatgpt/dist/luyen-noi-dulich.zip
```

ID app đã ghi sẵn trong `plugin/.app.json` (`asdk_app_6ab78213b2a08191b5157dd8caca432c`). Đăng
ký lại server trong ChatGPT thì truyền ID mới: `sh … plugin_asdk_app_…` (script tự bỏ `plugin_`).

## Thử trên máy

```sh
BASE_URL=http://localhost:8877 BI_MAT=$(openssl rand -hex 32) CHO_LOCALHOST=1 \
  .venv/bin/python server.py
```

`CHO_LOCALHOST=1` để MCP Inspector (redirect về localhost) được chấp nhận — **không bật trên
production**. Test: `.venv/bin/python -m pytest -q test_chatgpt.py` (đi trọn luồng OAuth như
ChatGPT rồi gọi MCP, kiểm tiến độ ghi vào đúng kho /admin đọc).

## Những gì cố ý chưa có

- **Chặn theo tên miền email của workspace Enterprise**: cần IdP thật (OIDC + UserInfo
  `email_verified`). Mã học viên không mang email.
- **Nộp Plugin Directory công khai**: cần danh tính đã xác minh trên OpenAI Platform, trang
  privacy/terms. Hiện chỉ dùng trong workspace hoặc developer mode.
