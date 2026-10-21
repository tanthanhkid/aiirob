# Plugin ChatGPT AiiRob — học theo khoá, bằng ngôn ngữ của học viên

Học viên mở ChatGPT (web, iOS, Android, cả Voice), kết nối plugin AiiRob bằng **tên đăng nhập + mật
khẩu** do admin cấp (mã học viên / mã lớp vẫn nhận, ở phần gập "Có mã…"). Giáo viên dùng **chính app
này** bằng tài khoản giáo viên (xem mục cuối). Hai loại khoá dùng chung một bộ tool:

- **Khoá kiến thức** (tài chính, y tế…): hệ thống giữ kịch bản, kiến thức gốc, điểm kiểm và quyền
  chuyển bước; ChatGPT dạy bằng ngôn ngữ học viên và dựng **trang học tương tác** (widget MCP Apps)
  từ bộ khối của phương pháp. Kiến trúc: mục "Khoá KIẾN THỨC" trong `CLAUDE.md`; hợp đồng widget:
  `docs/trang-hoc.md`.
- **Bài luyện nói** tiếng Anh theo câu mẫu, như trước.

Tiến độ dùng chung với trang web. Server là backend `server.py` ở gốc repo, chạy ở
**https://aiirob.aiilab.vn**; thư mục này chỉ giữ **gói plugin** để upload vào ChatGPT và tài liệu.

```
ChatGPT ── skill hoc-theo-khoa | soan-khoa ── gọi tool qua MCP, Bearer token (vai hv | gv)
   │            └─ widget ui://aiirob/hoc-v1.html (iframe) ── submit_checkpoint, report_content
   ▼
server.py ─ /authorize: tài khoản + mật khẩu | mã học viên | mã lớp | mã giáo viên | cookie nhớ người
          │             ─ OAuth tự làm (oauth.py)
          └ /mcp, /mcp-soan ── mcp_soan.mcp: 9 tool học (mcp_hoc.py) + 16 tool soạn (mcp_soan.py)
                               ── dao_dien · cong_kiem · cham_kt ── kho.py (Redis | du_lieu/)
```

## ⚠ 08/10/2026 (#153): máy chủ không có AI — plugin 1.5.0 (17/10: 1.5.1, SKILL.md điều hướng + khoá đang chọn), PHẢI Refresh tools

Máy chủ AiiRob không còn gọi LLM/TTS/STT nào; trang học giọng nói trên web đã gỡ. Thêm 5 tool học viên:

| tool | loại | làm gì |
|---|---|---|
| `select_course(lesson)` | ghi, idempotent | lưu khoá đang chọn (mã hoặc tên); `start_lesson` không tham số mở khoá này. Cùng hàm với trang web `/chon-khoa` |
| `start_review(lesson?)` | đọc | câu đến hạn ôn (Leitner), id đuôi `~on`; chấm bằng `check_answer`, lưu bằng `save_progress` (chỉ cập nhật Leitner, không đổi chỗ đang học) |
| `placement_start(restart?)` | ghi, idempotent | mở / tiếp bài xếp loại thích ứng; trạng thái lưu ở kho |
| `placement_answer(question_id, learner_said)` | ghi, idempotent | chấm khớp chuỗi (không LLM); gửi lại câu đã chấm thì trả câu hiện tại |
| `submit_session_review(lesson, criteria, comment, …)` | ghi, idempotent | AI của người dùng chấm buổi theo `rubric` (có trong `start_lesson`), server tính điểm có trọng số và lưu |

**Sau deploy phải làm trên ChatGPT** (phiên trợ lý, Chrome của Thanh): Settings → Plugins → AiiRob →
**Refresh tools** (kiểm `updated_at` qua `/backend-api/aip/connectors/<app id>?include_actions=true` — phải
thấy 31 tool), rồi **Upload new version** gói 1.5.0 (`sh chatgpt/scripts/dong_goi_plugin.sh`, skill
`hoc-theo-khoa` đổi). Không Refresh thì ChatGPT không thấy 5 tool mới.

## Việc chờ (master làm sau khi merge + deploy)

- **#157 `finish_day` + ôn tập phụ (21/10/2026)**: `finish_day` thêm tham số tuỳ chọn `extra`, `start_lesson` trả thêm
  `goi.extra` ⇒ **Refresh tools** (kiểm `updated_at` như trên), rồi **Upload new version** plugin **1.7.1**
  (`sh chatgpt/scripts/dong_goi_plugin.sh`; SKILL `hoc-theo-khoa` thêm một câu về `extra`) và dựng lại gói nộp kho
  (`chatgpt/scripts/dong_goi_nop_kho.py`) nếu đang chờ duyệt. Chưa Refresh vẫn an toàn: ChatGPT gọi `finish_day` dạng cũ
  (không `extra`) thì máy chủ nhận ra buổi ôn tập phụ nhờ dấu `start_lesson(extra)` để lại, không đẩy ngày.

## Hiện trạng (soát 03/10/2026 — lịch sử)

| thứ | trạng thái |
|---|---|
| Server | `https://aiirob.aiilab.vn`, project Vercel `dulich`, deploy từ nhánh `main` (đã gồm khoá kiến thức, chế độ giáo viên #40, tài khoản #42) |
| App ChatGPT | `asdk_app_6ab78213b2a08191b5157dd8caca432c`, tên plugin `dev-6ab78213b2a08191b5157dd8caca432c`, hiển thị **AiiRob** |
| Gói plugin | `plugin.json` bản **1.4.0** (06/10, #143: chọn khoá theo tên, khuôn buổi S1–S8 trong cả hai SKILL.md; zip ở GitHub release `plugin-1.4.0`) — trước đó **1.3.2** (#123: `who_am_i` trả `goi_y` + `loi_mo`; skill/`defaultPrompt`/`longDescription` có câu kích hoạt chào hỏi «chào AiiRob», «cô ơi», «hi»; trước đó 1.3.1: skill dặn "mỗi phần một trang", `soan-khoa` thêm `list_courses`/`update_course_info`) — **đã upload 04/10** (menu ⋯ ở trang plugin → Upload new version) + Refresh tools (26 tool); thử thật: chat mới chỉ gõ «chào cô», KHÔNG @AiiRob, ChatGPT tự gọi `who_am_i` và đề xuất ngay. Đổi mô tả/outputSchema của `who_am_i` ⇒ phải Refresh tools; skill 1.3.2 phải upload lại tay. Lần thử thật trước đó (1.2.0): `list_lessons` ra 5 khoá; "dạy phần đầu Tài chính bằng tiếng Anh" → `render_page` dựng widget (iframe 768×3544) |
| MCP server | tên `aiirob`, bản `0.5.0` (`mcp_soan.mcp`), 26 tool (thêm `show_progress`, #121 — cần Refresh tools) + tài nguyên widget, phục vụ cả `/mcp` lẫn `/mcp-soan`; stateless, JSON response. `mcp_hoc.mcp` (`luyen-noi-dulich` 0.4.0) chỉ còn là nguồn tool |
| Test | 262 test toàn repo; phần ChatGPT: `test_chatgpt.py`, `test_kien_thuc.py` (trọn luồng get_step → render_page → submit_checkpoint), `test_soan_mcp.py`, `test_lop_admin_kt.py` |
| Project cũ `dulich-chatgpt` | còn bản deploy trên Vercel từ trước khi gộp backend; không còn dùng |

Chín tool học viên, gắn `securitySchemes` OAuth scope `hoc` (16 tool soạn bài mang scope `soan`, bảng
ở `docs/giao-vien.md`):

| tool | ai gọi | loại | làm gì |
|---|---|---|---|
| `get_profile` | ChatGPT | đọc | hồ sơ theo ID học viên |
| `list_lessons` | ChatGPT | đọc | khoá được học, kèm `kieu`, `linh_vuc`, ngôn ngữ đã duyệt, `ngon_ngu_ua_dung` |
| `start_lesson(lesson?, lang?)` | ChatGPT | đọc | chính sách + cách dạy; bài nói: mọi câu; khoá kiến thức: mục lục |
| `get_step(lesson, lang, node_id?)` | ChatGPT | đọc | phần server đang mở: kiến thức gốc, thuật ngữ, mô phỏng, điểm kiểm (không đáp án), phương pháp + khối được dùng, trang mẫu |
| `show_progress()` | học viên | đọc, có UI | trang hồ sơ tiến độ CỐ ĐỊNH (`widget/tien_do.html`, `ui://aiirob/tien-do-v2.html`), không tham số, danh tính từ token; "xem tiến độ", "con học tới đâu rồi" |
| `render_page(lesson, node_id, lang, blocks, again?)` | ChatGPT | đọc, có UI | cổng kiểm trang → widget; sai thì trả danh sách lỗi để ChatGPT sửa. Một nút + một phương pháp: một trang mỗi 15 phút, trừ khi `again=true` |
| `submit_checkpoint` | widget | ghi | chấm theo mã, ghi tiến độ `cach: "chatgpt-ui"`, quyết bước kế |
| `report_content` | widget | ghi | học viên báo nội dung sai → hàng duyệt của admin |
| `check_answer` | ChatGPT | đọc | bài nói: khớp chuỗi; khoá kiến thức: hiểu câu trả lời gõ/nói rồi chấm theo mã. Không lưu |
| `save_progress` | ChatGPT | ghi | lưu loạt lượt đường chat/Voice (kèm `checkpoint_id`) và bằng chứng giảng lại |

`submit_checkpoint` và `report_content` có `_meta.ui.visibility = ["app"]`: ChatGPT không đưa chúng
cho model, chỉ widget gọi được. Mọi lời gọi kiểm lại danh tính (tài khoản hoặc mã) còn hiệu lực
(`oauth.con_hieu_luc`) và `co_quyen` + đã xuất bản.

## Giáo viên dùng chung app này (#42; thiết kế app riêng #40 đã bỏ)

Đăng nhập bằng **tài khoản + mật khẩu**; hệ thống tự nhận vai. Một bộ 26 tool cho cả hai vai, plugin
**1.3.x** có hai skill: `hoc-theo-khoa` (học) và `soan-khoa` (giáo viên soạn, thẩm định, xuất bản).
Đã upload + Refresh tools ngày 01/10. Claude Code nối `/mcp-soan` bằng OAuth loopback hoặc khoá API
(tài khoản học viên bị chặn ở client loopback).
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
  `email_verified`). Tài khoản và mã học viên đều không mang email.
- **Nộp Plugin Directory công khai**: cần danh tính đã xác minh trên OpenAI Platform, trang
  privacy/terms. Hiện chỉ dùng trong workspace hoặc developer mode.

## Chủ động dẫn dắt khi người dùng chỉ chào (#123)

`who_am_i` trả thêm `goi_y` (1–3 việc xếp ưu tiên, tính từ dữ liệu thật trong `goi_y.py`; mỗi việc
`{viec, lesson, nhan}`) và `loi_mo` (câu chào + đề xuất số 1 dạng có/không, đúng xưng hô của bài liên quan nhất).

| vai | thứ tự ưu tiên của `viec` |
|---|---|
| học viên | `hoc_tiep` (phần N/M) > `on_tap` (câu đến hạn) > `bat_dau` (≤ 2 khoá chưa học) > `hoc_lai` (đã xong hết) > `xem_tien_do` |
| bé (bài `tre_em`) | đúng MỘT việc (số 1), vào thẳng bài; `loi_mo` «Chào Bé An! Cô với con học tiếp «…» nhé?» |
| giáo viên | `soan_khoa` (nháp trống / cần sửa) > `tham_dinh` > `xuat_ban` > `hoc_thu` > `soan_khoa` khoá mới; không có quyền soạn thì chỉ `hoc_thu` |
| không có bài / quyền rỗng | `goi_y = []`, `loi_mo` báo chưa có bài; `tiep_theo` dặn đừng gọi `start_lesson` |

Hướng dẫn server và hai SKILL.md: tin nhắn đầu là chào/mơ hồ → `who_am_i` → chào ngắn + hỏi `loi_mo`;
người dùng «ừ/ok/dạ/học đi» thì làm luôn (`start_lesson`…), không hỏi lại. Kiểm tay trên ChatGPT thật:
chat mới «@AiiRob chào cô» phải ra đề xuất cụ thể, «dạ» vào bài luôn (đã thử thật 04/10: đạt, kể cả không gõ @AiiRob).

## Chọn khoá theo tên + khuôn buổi 8 giai đoạn cho bài nói (Sprint 1, góp ý Khang 05/10)

Hợp đồng: `docs/khuon-buoi.md` (mục Nhóm C); lõi thuần: `khuon_buoi.py`.

**(a) Chọn khoá.** `start_lesson.lesson` nhận MÃ hoặc TÊN khoá (bỏ dấu, không phân biệt hoa thường, khớp chứa;
`loi_day.chon_khoa`). Nhiều khoá khớp → lỗi thường liệt kê các khoá khớp; không khớp → lỗi thường liệt kê TẤT CẢ
khoá được học. Mã đúng chính xác đi đường cũ (không liệt kê thêm mỗi lượt `check_answer`). `list_lessons` trả thêm
`so_buoi` / `buoi_hien_tai` (0 = chưa học; khoá kiến thức 0/0) và text đánh số ĐỦ mọi khoá: «1. Tên (mã) — buổi x/y».
Số buổi tính bằng cách đọc giáo trình đã ghim của học viên (`mcp_hoc.buoi_cua_bai`) chứ không ước từ `so_nut`:
`chia_buoi` phụ thuộc `chu_de` và giáo trình khai sẵn `giai_doan` (= một buổi), nên ceil(so_nut/4) sai đúng ở hai loại
đó; chỉ `list_lessons` đọc (vài khoá nói), `ds_bai` vẫn không đụng giáo trình.

**(b) Khuôn buổi.** `start_lesson` (bài nói) trả `nut` = các nút của MỘT buổi (`khuon_buoi.dung_buoi`, mỗi nút có
`giai_doan` S1..S8 và `vai`), `buoi` = `{so, tong, tu, den, het_khoa}`, `vi_tri` = 0, `ket` = lời kết khoá hoặc
«Xong buổi x/y!». `check_answer` chấm id buổi (`n04~kiem`, `chao`, `tu-moi`, `tong-ket`; `khuon_buoi.tim_nut`), báo
`node_id_ke`/`nut_ke` theo thứ tự buổi, `het_bai` = hết S8 (`het_khoa` nếu cũng hết khoá). Con trỏ phiên (#85) chỉ nhích
theo nút MỚI (id gốc trong `[buoi.tu, buoi.den)`); `luu_ngay` bật khi xong câu mới cuối của buổi (text: làm tiếp S7/S8 rồi
`save_progress`), khi ≥ 3 câu mới chưa lưu, và khi hết buổi. `save_progress` quy `n04~kiem` về `n04` (ghi lượt/Leitner
theo id gốc) nhưng bản sao ôn KHÔNG làm nhích tiến độ; nút tổng hợp bị bỏ hẳn; xong khoá chỉ khi tới cuối giáo trình gốc.
Buổi neo vào câu đạt cuối nếu còn câu chưa lưu (`mcp_hoc._neo`), nên save sớm ở câu mới cuối không làm S7/S8 nhảy sang buổi sau.
Khoá kiến thức không đổi.

**⚠ Refresh tools** (đổi mô tả/schema): `list_lessons` (mô tả + `so_buoi`, `buoi_hien_tai`), `start_lesson` (mô tả, `lesson` nhận
tên/mã, độ dài tối đa 80, output thêm `buoi` và `giai_doan`/`vai` ở mỗi nút), `check_answer` (mô tả, output thêm `het_khoa`, mô tả
`het_bai`/`luu_ngay`/`node_id_ke`), `save_progress` (mô tả), `who_am_i` (mô tả), và hướng dẫn server (`instructions`). Hai SKILL.md
đổi (chọn khoá, khuôn buổi) nên phải upload lại gói plugin bằng tay (tăng `version` trong `plugin.json`) rồi Refresh tools.
