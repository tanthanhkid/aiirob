# Plugin ChatGPT AiiRob — học theo khoá, bằng ngôn ngữ của học viên

Học viên mở ChatGPT (web, iOS, Android, cả Voice), kết nối plugin AiiRob bằng **mã học viên** hoặc
**mã lớp** (lần đầu). Hai loại khoá dùng chung một bộ tool:

- **Khoá kiến thức** (tài chính, y tế…): hệ thống giữ kịch bản, kiến thức gốc, điểm kiểm và quyền
  chuyển bước; ChatGPT dạy bằng ngôn ngữ học viên và dựng **trang học tương tác** (widget MCP Apps)
  từ bộ khối của phương pháp. Kiến trúc: mục "Khoá KIẾN THỨC" trong `CLAUDE.md`; hợp đồng widget:
  `docs/trang-hoc.md`.
- **Bài luyện nói** tiếng Anh theo câu mẫu, như trước.

Tiến độ dùng chung với trang web. Server là backend `server.py` ở gốc repo, chạy ở
**https://aiirob.aiilab.vn**; thư mục này chỉ giữ **gói plugin** để upload vào ChatGPT và tài liệu.

```
ChatGPT ── skill hoc-theo-khoa ── gọi tool qua MCP, Bearer token của học viên
   │            └─ widget ui://aiirob/hoc-v1.html (iframe) ── submit_checkpoint, report_content
   ▼
server.py ─ /authorize: mã học viên | mã lớp | cookie nhớ người ─ OAuth tự làm (oauth.py)
          └ /mcp (mcp_hoc.py) ── dao_dien · cong_kiem · cham_kt ── kho.py (Redis | du_lieu/)
```

## Hiện trạng (soát 30/09/2026)

| thứ | trạng thái |
|---|---|
| Server | `https://aiirob.aiilab.vn`, project Vercel `dulich`. Bản deploy 28/09 10:44 = mã commit `f899676` (#35); các commit sau chỉ đổi gói plugin và tài liệu |
| App ChatGPT | `asdk_app_6ab78213b2a08191b5157dd8caca432c`, tên plugin `dev-6ab78213b2a08191b5157dd8caca432c`, hiển thị **AiiRob** |
| Gói plugin | `plugin.json` bản **1.2.0** (skill `hoc-theo-khoa`) — **đã upload 01/10**, cùng lúc Refresh tools (ChatGPT nhận 9 tool). Thử thật: `list_lessons` ra 5 khoá; "dạy phần đầu Tài chính bằng tiếng Anh" → `render_page` dựng widget (iframe 768×3544) |
| MCP server | tên `luyen-noi-dulich`, bản `0.4.0` (`mcp_hoc.py`), 9 tool + tài nguyên widget; stateless, JSON response |
| Test | 254 test toàn repo; phần ChatGPT: `test_chatgpt.py`, `test_kien_thuc.py` (trọn luồng get_step → render_page → submit_checkpoint), `test_lop_admin_kt.py` |
| Project cũ `dulich-chatgpt` | còn bản deploy trên Vercel từ trước khi gộp backend; không còn dùng |

Chín tool, đều gắn `securitySchemes` OAuth scope `hoc`:

| tool | ai gọi | loại | làm gì |
|---|---|---|---|
| `get_profile` | ChatGPT | đọc | hồ sơ theo ID học viên |
| `list_lessons` | ChatGPT | đọc | khoá được học, kèm `kieu`, `linh_vuc`, ngôn ngữ đã duyệt, `ngon_ngu_ua_dung` |
| `start_lesson(lesson?, lang?)` | ChatGPT | đọc | chính sách + cách dạy; bài nói: mọi câu; khoá kiến thức: mục lục |
| `get_step(lesson, lang, node_id?)` | ChatGPT | đọc | phần server đang mở: kiến thức gốc, thuật ngữ, mô phỏng, điểm kiểm (không đáp án), phương pháp + khối được dùng, trang mẫu |
| `render_page(lesson, node_id, lang, blocks)` | ChatGPT | đọc, có UI | cổng kiểm trang → widget; sai thì trả danh sách lỗi để ChatGPT sửa |
| `submit_checkpoint` | widget | ghi | chấm theo mã, ghi tiến độ `cach: "chatgpt-ui"`, quyết bước kế |
| `report_content` | widget | ghi | học viên báo nội dung sai → hàng duyệt của admin |
| `check_answer` | ChatGPT | đọc | bài nói: khớp chuỗi; khoá kiến thức: hiểu câu trả lời gõ/nói rồi chấm theo mã. Không lưu |
| `save_progress` | ChatGPT | ghi | lưu loạt lượt đường chat/Voice (kèm `checkpoint_id`) và bằng chứng giảng lại |

`submit_checkpoint` và `report_content` có `_meta.ui.visibility = ["app"]`: ChatGPT không đưa chúng
cho model, chỉ widget gọi được. Mọi lời gọi kiểm lại mã còn hiệu lực và `co_quyen` + đã xuất bản.

## Giáo viên dùng chung app này (#42; thiết kế app riêng #40 đã bỏ)

Đăng nhập bằng **tài khoản + mật khẩu**; hệ thống tự nhận vai. Một bộ 25 tool cho cả hai vai, plugin
**1.3.0** có hai skill: `hoc-theo-khoa` (học) và `soan-khoa` (giáo viên soạn, thẩm định, xuất bản).
Đã upload + Refresh tools ngày 01/10. Claude Code vẫn nối `/mcp-soan` bằng khoá API.
Toàn bộ: `docs/giao-vien.md`.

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
