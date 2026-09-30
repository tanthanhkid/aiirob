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

## Hiện trạng (soát 30/09/2026)

| thứ | trạng thái |
|---|---|
| Server | `https://aiirob.aiilab.vn`, project Vercel `dulich`. Bản deploy 28/09 10:44 = mã commit `f899676` (#35); các commit sau chỉ đổi gói plugin và tài liệu |
| App ChatGPT | `asdk_app_6ab78213b2a08191b5157dd8caca432c`, tên plugin `dev-6ab78213b2a08191b5157dd8caca432c`, hiển thị **AiiRob** |
| Gói plugin | `plugin.json` bản **1.1.0**; `dist/luyen-noi-dulich.zip` đóng 28/09, khớp từng file với `plugin/` |
| MCP server | tên `luyen-noi-dulich`, bản `0.3.0` (`mcp_hoc.py`); stateless, JSON response |
| Test | `test_chatgpt.py` 16/16 |
| Project cũ `dulich-chatgpt` | còn bản deploy trên Vercel từ trước khi gộp backend; không còn dùng |

Năm tool, đều gắn `securitySchemes` OAuth scope `hoc`:

| tool | loại | làm gì |
|---|---|---|
| `get_profile` | đọc | hồ sơ theo ID học viên (`openai/profile`) — một người học nhiều bài vẫn là một hồ sơ |
| `list_lessons` | đọc | bài đã xuất bản mà người này `co_quyen`, bài học gần nhất trước, kèm chỗ đang học |
| `start_lesson(lesson?)` | đọc | master prompt (10 khối ghép thành văn), `cach_day`, mọi nút, `vi_tri`. Bỏ `lesson` = bài gần nhất |
| `check_answer(lesson, node_id, learner_said)` | đọc | chấm theo luật `engine.Phien.khop_chuoi` (≥ 0,93 hoặc chứa nguyên câu), 0,80–0,93 là `gan_dung` |
| `save_progress(lesson, idempotency_key, attempts)` | ghi | server CHẤM LẠI từng lượt, con trỏ chỉ tiến, ghi `cach: "chatgpt"`; gọi lại cùng khoá thì không ghi đôi |

Mọi lời gọi kiểm lại mã còn hiệu lực (đổi mã ở /admin là ChatGPT bị đòi đăng nhập lại) và kiểm
`co_quyen` + đã xuất bản với bài được truyền vào.

## Đóng gói plugin

```sh
sh chatgpt/scripts/dong_goi_plugin.sh        # → chatgpt/dist/luyen-noi-dulich.zip
```

ID app đã ghi sẵn trong `plugin/.app.json`. Cập nhật gói thì tăng `version` rồi **Upload new
version**, giữ nguyên `name` = `dev-6ab78…` (khác tên là ChatGPT từ chối). Đăng ký lại server
thì truyền ID mới: `sh … plugin_asdk_app_…` (script tự bỏ `plugin_`), và sửa `name` theo tên
plugin mới. Đổi tool ở server thì phải bấm **Refresh tools** trong ChatGPT — xem
`docs/checklist.md`.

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
