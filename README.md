# dulich-mvp — học bằng giọng nói, trả lời gần tức thì bằng SUY ĐOÁN TRƯỚC

Super MVP chứng minh một concept: bot cầm lái bài học, nên khi bot vừa đọc câu yêu cầu
thì server đã **sinh sẵn và tổng hợp giọng sẵn** các câu đáp cho mọi phản ứng có thể của
người học (đúng / sai / lạc đề). Lúc người học nói xong, đường nóng chỉ còn
**STT → phân loại → phát audio đã có**. LLM và TTS không nằm trên đường chờ.

STT cũng không chờ: audio đẩy dần lên kênh Live **trong lúc đang nói**, chữ tạm về liên tục; hết
lượt thì chỉ còn ~300 ms cho chữ cuối, và nếu chữ tạm đã khớp câu mục tiêu thì trả lời ngay.
Đo 05/09: câu đúng ra tiếng **0–0,5 s** sau khi kết lượt (trước đó 1,8–2,3 s).

Ngoài dự đoán (`khac`) thì mới đi đường đầy đủ LLM → TTS, trả lời ngắn rồi lái về bài.

Các tầng đã thêm sau concept gốc (chi tiết, số đo và cạm bẫy ở `CLAUDE.md`):

- **22/09 — bài học không còn đóng cứng** (FRD `ALP-FRD-001`): sản phẩm, Master Prompt, sinh
  giáo trình, sửa tay, xuất bản; 8 giai đoạn buổi học, Placement Test, rubric, cảnh báo.
- **23/09 — cấu hình theo schema AiiLab**: ghim bản, 10 khối Master Prompt kế thừa L1/L2, luật
  rẽ nhánh (ôn bù), ngữ liệu.
- **26/09 — một backend trên Vercel** (`https://aiirob.aiilab.vn`), kho Redis, plugin ChatGPT
  qua MCP + OAuth; học viên có ID (#35).
- **30/09 — khoá KIẾN THỨC đa ngôn ngữ**: môn là kiến thức chuyên môn (tài chính, y tế…), ngôn ngữ
  là ngôn ngữ DẠY; ChatGPT dựng trang học tương tác (widget MCP Apps) theo kịch bản + phương pháp.
- **01/10 — chế độ giáo viên** (#40): giáo viên soạn khoá bằng ChatGPT / Claude Code của chính
  họ; `/admin` chỉ xem và chỉnh tay. **Một plugin, hai vai, tài khoản + mật khẩu** (#42).

```sh
python3.13 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest

.venv/bin/python server.py
#   học viên → http://127.0.0.1:8877/
#   admin    → http://127.0.0.1:8877/admin

.venv/bin/python server.py --lan     # mở ra cả mạng LAN (xem cảnh báo bên dưới)
```

**Mặc định chỉ máy này nghe được.** Chạy máy với kho file mà không đặt `ADMIN_MAT_KHAU` thì
`/admin` **mở không mật khẩu**, và `/ws-admin` có lệnh `xoa` không hoàn tác được — muốn người
khác trong mạng vào thì phải nêu rõ bằng `--lan` (server in cảnh báo nếu thiếu mật khẩu). Kho
Redis mà không có `ADMIN_MAT_KHAU` thì `/admin` đóng hẳn.

## Test

```sh
.venv/bin/python -m pytest -q        # 411 test, ~3 s, KHÔNG gọi API nào
node widget/test_bieu_thuc.mjs       # ngữ pháp biểu thức của widget, so chéo với bieu_thuc.py
```

`test_engine.py` thay `models.llm`, `models.jev_chon`, `models.tts` bằng hàm giả — cái đang
kiểm là **máy trạng thái** (cổng khớp chuỗi, chuyển nút, đếm lần sai, đường lui khi Jev
hỏng), không phải chất lượng model. Kịch bản nhiều lượt phải đi qua `kich_ban()`: gọi
`asyncio.run` nhiều lần là mỗi lượt một event loop mới, task `suy_doan` của lượt trước bị
huỷ và lượt sau chết với `CancelledError`. Các file test khác (`test_chatgpt.py`,
`test_soan_mcp.py`, `test_kien_thuc.py`, `test_lop_admin_kt.py`, …) đi qua MCP / ws-admin thật
bằng client của SDK, với kho đặt sang thư mục tạm.

## Ba vai

**Admin** (`/admin`, mật khẩu `ADMIN_MAT_KHAU`): sản phẩm, Master Prompt (10 khối, kế thừa nhóm
L1), soát và sửa tay từng nút / kịch bản, **Xuất bản**, hàng **Chờ duyệt** khoá của giáo viên,
nhóm L1, phương pháp học, học viên + quyền truy cập, lớp + giáo viên, tài khoản, sức khoẻ nút,
chấm oan, cảnh báo, duyệt trang ChatGPT đã dựng, xem thử widget. **Nút sinh/dịch bằng LLM của
server mặc định TẮT** (bật lại bằng `ADMIN_DUNG_LLM=1`): soạn bài là việc của giáo viên.

**Giáo viên**: soạn khoá qua MCP `/mcp-soan` (hoặc cùng plugin `/mcp` khi đăng nhập bằng tài khoản
giáo viên) từ ChatGPT / Claude Code; trang `/giao-vien` (chỉ đọc lớp + tạo khoá API cho Claude
Code). Chi tiết: `docs/giao-vien.md`.

**Học viên**:
- Web giọng nói (`/`): mở link riêng `/v/<mã>` (hoặc nhập mã học viên) → chọn bài luyện nói đã
  xuất bản → học hands-free. Có Hành trình của tôi, Ôn hôm nay, Placement Test. Web **không nhận
  khoá kiến thức** (engine cần `muc_tieu`).
- ChatGPT (plugin AiiRob): đăng nhập tài khoản + mật khẩu (hoặc mã), chọn bài trong trò chuyện;
  khoá kiến thức hiện thành trang học tương tác. Chi tiết: `chatgpt/README.md`, `docs/trang-hoc.md`.

Bài ở trạng thái `nhap` không tới học viên.

## Model

| chặng | model | đường |
|---|---|---|
| nghe dần (STT) | `gemini-3.5-transcribe-live` | Gemini Live, thẳng Google |
| phân loại | `typesafe/jev-1.13` (sau cổng khớp chuỗi); lui về `gemini-3.1-flash-lite` | OpenRouter / Google |
| sinh 3 nhánh (chạy ngầm) | `gemini-3.8-flash` | thẳng Google |
| câu hỏi ngoài dự đoán (`khac`) | `gemini-3.5-flash-lite` | thẳng Google |
| TTS | OpenAI `gpt-4o-mini-tts`, giọng `coral` | OpenAI |
| soạn / dịch khoá (chỉ khi `ADMIN_DUNG_LLM=1`) | `google/gemini-3.8-flash` | OpenRouter |

Sinh bài đi qua OpenRouter vì nó **nằm ngoài đường nóng**. Đường nóng hội thoại gọi thẳng Google
(nhanh hơn ~2×, đo ở `bench/`). Lúc học viên học khoá kiến thức, server **không gọi LLM nào**.

## File

| file | việc |
|---|---|
| `server.py` | backend DUY NHẤT, ứng dụng ASGI (Starlette): trang học viên, `/admin`, `/ws`, `/ws-admin`, `/mcp` + `/mcp-soan` + OAuth, `/giao-vien`. Chạy bằng uvicorn trên máy, hoặc trên Vercel qua `api/index.py` |
| `engine.py` | máy trạng thái bài luyện nói + suy đoán trước + phân loại; nhận giáo trình từ kho |
| `nghe.py` | kênh nghe DẦN qua Gemini Live: chữ tạm mỗi ~500 ms, chữ cuối ~320 ms sau khi hết audio |
| `models.py` | gọi API REST: `llm` (phân loại + sinh nhánh), `jev_chon`, `llm_soan` (OpenRouter), `tts` |
| `keys.py` | khoá API: env → `~/.voicelab-keys.env` → plist VoiceLab |
| `kho.py` | dữ liệu: sản phẩm, bản ghim, tiến độ, học viên + mã + quyền, tài khoản, giáo viên, lớp, nhóm L1, cảnh báo, trang đã dựng, cấu hình; `seed()` |
| `luu_tru.py` | tầng lưu dưới `kho.py`: file JSON (mặc định) hoặc Redis REST (`DULICH_KHO=redis`) |
| `soan.py` | Master Prompt → giáo trình luyện nói, kèm cổng kiểm `kiem()` |
| `khoi.py` | 10 khối Master Prompt, kế thừa L1 (nhóm) → L2 (sản phẩm); `HARD_CONSTRAINTS`/`SAFETY` khoá cứng (BR-05) |
| `luat.py` | luật rẽ nhánh; `CHEN_ON` quay lại nút đã có để ôn bù |
| `giai_doan.py` | máy trạng thái 8 giai đoạn buổi học; chỉ bật khi giáo trình khai `giai_doan` |
| `xep_loai.py` | Placement Test thích ứng: thang riêng cho trẻ em / người lớn (chỉ bài luyện nói), bắt đầu bậc giữa, lên/xuống theo kết quả |
| `so_lieu.py` | số đo sau buổi học: sức khoẻ nút, chấm oan, Hành trình, Ôn hôm nay |
| `kien_thuc.py` | schema kịch bản khoá kiến thức (bản 2) + cổng `kiem()`; chữ nhiều ngôn ngữ `{vi, en, …}` |
| `dao_dien.py` | đạo diễn khoá kiến thức: server quyết nút nào mở, qua nút khi nào, đổi phương pháp khi sai 2 lần |
| `cham_kt.py` | chấm điểm kiểm theo MÃ (độc lập ngôn ngữ); `hieu()` đọc câu nói ("chọn B", "11 triệu 236 nghìn") |
| `phuong_phap.py` | 8 phương pháp học mặc định; bản admin sửa trong kho thắng |
| `cong_kiem.py` | cổng kiểm trang `render_page` trước khi tới widget |
| `bieu_thuc.py` | máy tính biểu thức cho khối mô phỏng, cùng ngữ pháp với widget |
| `soan_kt.py` | LLM soạn kịch bản + dịch nháp (chỉ khi `ADMIN_DUNG_LLM=1`) |
| `admin_kt.py` | lệnh `/ws-admin` của khoá kiến thức, phương pháp, lớp, giáo viên, tài khoản, duyệt trang |
| `so_lieu_kt.py` | số đo khoá kiến thức theo phần / phương pháp / ngôn ngữ; tiến độ lớp |
| `tham_dinh.py` | thẩm định trước khi xuất bản: tiêu chí cố định + kiểm tự động, gắn phiên bản |
| `oauth.py`, `trang_oauth.py` | máy chủ OAuth 2.1 tự làm, không trạng thái (JWT ký `BI_MAT`): tài khoản + mật khẩu, hoặc mã học viên / lớp / giáo viên; khoá API giáo viên |
| `mcp_hoc.py` | tool học viên: `get_profile`, `list_lessons`, `start_lesson` (bài nói trả `mo_buoi` lời chào; không `lesson` thì chọn bài gần nhất, kèm `bai_khac`), `get_step`, `check_answer` (nhận `learner_said` hoặc `answer`; bài nói trả `goi_y`/`moi_noi_lai`/`loi_khop` khi sai, `khen` khi đúng), `save_progress` (`idempotency_key` tuỳ chọn) + tool app `render_page`, `submit_checkpoint`, `report_content`, `show_progress` (trang hồ sơ tiến độ `widget/tien_do.html`, #121) |
| `mcp_soan.py` | tool soạn bài (16 tool, bảng ở `docs/giao-vien.md`); server này mang cả tool học viên ⇒ bộ hợp nhất 26 tool phục vụ cả `/mcp` lẫn `/mcp-soan` |
| `trang_phu.py` | trang không JS: `/quyen-rieng-tu`, `/dieu-khoan`, `/giao-vien` |
| `hoc.html` (đường `/hoc`; đổi tên từ `index.html` vì Vercel tự phục vụ `index.html` tĩnh ở `/`) | trang học viên, hands-free: màn chọn bài, VAD năng lượng ở trình duyệt gác đường lên (đệm 400 ms trước lúc nhận ra tiếng), bịt mic khi bot phát, bấm vào bot để ngắt; nút giữ-để-nói là dự phòng; Hành trình, ôn tập, Placement Test |
| `admin.html` | trang quản trị (các tab liệt kê ở mục "Ba vai") |
| `tokens.css` | token Design System dùng chung cho học viên + admin (`docs/design-system/*.svg`) |
| `widget/hoc.html` | widget trang học MCP Apps MỘT file, URI `ui://aiirob/hoc-v1.html`; `host_gia.html` là host giả để thử ở máy, `mau_trang.json` là trang mẫu |
| `api/index.py`, `vercel.json` | lối vào Vercel (rewrite mọi đường về `api/index`, region `sin1`, `includeFiles`) |
| `giaotrinh.json` | ~10 nút bài tiếng Anh du lịch — chỉ là **hạt giống**, nạp thành sản phẩm `EN-DL` lần chạy đầu |
| `mau_kien_thuc/` | khoá kiến thức mẫu `TC-CB` (tài chính), `YT-01` (y tế) + nhóm `TC`/`YT`, nạp một lần |
| `du_lieu/` | kho file (khi không dùng Redis): `san_pham/`, `ban/`, `nhom/` trong git; `tien_do/`, `hoc_vien/`, `ma_moi/`, `tai_khoan/`, `trang/`… ngoài git |
| `chatgpt/` | gói plugin upload vào ChatGPT (skill, icon, `.app.json`) + tài liệu |
| `scripts/day_len_redis.py` | đẩy `du_lieu/` + `cache/` lên Redis khi dựng kho ở chỗ mới |
| `docs/` | `giao-vien.md` (chế độ giáo viên), `trang-hoc.md` (hợp đồng server ↔ widget), `design-system/` |
| `bench/` | đo model từng chặng, kết quả ở `bench/KET-QUA.md` |
| `log/phien-*.txt`, `log/admin-*.txt` | log từng bước của một phiên / của trang admin (tự sinh) |
| `cache/` | audio đã tổng hợp, khoá theo hash chữ (tự sinh) |

## Biến môi trường

| biến | ý |
|---|---|
| `OPENAI_API_KEY`, `GOOGLE_API_KEY`, `OPENROUTER_API_KEY` | khoá API; `keys.py` đọc env TRƯỚC hai file trên máy Thanh |
| `ADMIN_MAT_KHAU` | mật khẩu `/admin`. Kho Redis mà không đặt thì `/admin` đóng hẳn |
| `ADMIN_DUNG_LLM=1` | bật lại nút soạn/dịch bằng LLM của server (mặc định tắt) |
| `DULICH_KHO=redis` + `KV_REST_API_URL`/`KV_REST_API_TOKEN` (hoặc `UPSTASH_REDIS_REST_URL`/`_TOKEN`) | kho ở Redis. Không đặt = file JSON trong `du_lieu/` |
| `BASE_URL`, `BI_MAT` | OAuth + MCP. Thiếu một trong hai thì không có route `/mcp`, `/mcp-soan`, `/authorize`, `/giao-vien`… Đổi `BI_MAT` là mọi kết nối phải nối lại |
| `CHO_LOCALHOST=1` | cho redirect loopback trên `/mcp` (thử ở máy) |
| `TEN_TRO_LY` | tên trợ lý trên trang đăng nhập (mặc định `AiiRob`) |
| `CHO_TEN_TU_DO=1` | chế độ cũ tự khai tên thay cho mã học viên — chỉ để chạy máy / bench |
| `DULICH_DEM` | thư mục bộ đếm nguyên tử khi chạy kho file (mặc định `du_lieu/_dem`) |

## HTTP

Luôn có: `/` = `/gioi-thieu` (landing page tĩnh `gioi_thieu.html`; link cũ `/#ma=…` tự sang `/hoc`) · `/hoc` (trang học viên) · `/admin` · `/v/<mã>` (→ `/hoc#ma=<mã>`) · `POST /admin/dang-nhap` · `/admin/do`
(đo Redis/TTS/LLM từ chính chỗ chạy, cần đăng nhập admin) · `/admin/widget` · `/tokens.css` ·
`/healthz` · `/healthz/tep` (gói có widget + khoá mẫu không) · `/quyen-rieng-tu` · `/dieu-khoan` ·
WebSocket `/ws`, `/ws-admin`.

Khi có `BASE_URL` + `BI_MAT`: `/.well-known/oauth-protected-resource[/mcp|/mcp-soan]` ·
`/.well-known/oauth-authorization-server` · `POST /register` (DCR) · `/authorize` · `POST /ma/kiem`
· `POST /nho-ma` · `POST /token` · `/mcp` · `/mcp-soan` · `/giao-vien` · `POST /giao-vien/khoa-api`
· `/giao-vien/thoat`.

## Giao thức WebSocket học viên (`ws://127.0.0.1:8877/ws`)

Client → server:

| message | ý |
|---|---|
| `{"type":"ds_hoc","ma_moi":"ABCD-EFGH"}` | xin danh sách bài luyện nói **đã xuất bản** cho màn chọn (khoá kiến thức bị lọc ra). **Danh tính là mã học viên** do admin cấp; server trả kèm tên (`hoc_vien`). Mã sai → `can_ma`; sai 5 lần trên một kết nối → đóng với mã 4429 |
| `{"type":"hanh_trinh","ma_moi":"…"}` | xin Hành trình của tôi |
| `{"type":"xep_loai_mo","ma_moi":"…"}` / `{"type":"xep_loai_noi","text":"…"}` | mở Placement Test / trả lời một câu (chấm bằng đúng bộ chấm của bài học) |
| `{"type":"bat_dau","san_pham":"EN-NH","ma_moi":"…"}` | bắt đầu (hoặc bắt đầu lại) bài học; `"tiep":true` mở lại đúng nút đang học; `"noi_lai":true` khi trình duyệt tự nối lại sau khi bị cắt — server dựng lại phiên nhưng KHÔNG đọc lại câu yêu cầu, chỉ gửi `noi_lai`; `"on":true` mở buổi ôn chỉ gồm các nút đến hạn hôm nay (không đụng tiến độ bài chính) |
| **binary** | một KHỐI PCM16 mono 16 kHz thô (~85 ms), đẩy liên tục khi VAD báo có tiếng — server chuyển thẳng sang kênh nghe dần |
| `{"type":"het_noi"}` | kết lượt (VAD báo lặng hoặc thả nút). Chữ tạm đã khớp câu mục tiêu thì trả lời ngay, không chờ chữ cuối |
| `{"type":"huy_noi"}` | tiếng quá ngắn, bỏ lượt |
| `{"type":"bot_xong"}` | trình duyệt phát xong audio bot (+300 ms dư âm) → server bắt đầu đếm im lặng |
| `{"type":"ngat","giay":3.2}` | bấm vào bot đang nói: trình duyệt đã dừng phát, mở mic ngay; server chỉ ghi log và đếm im lặng lại |
| `{"type":"chu","text":"..."}` | gõ chữ thay cho nói (bỏ qua STT, để thử nhanh) |

Server → client:

| message | ý |
|---|---|
| `{"type":"ds_hoc","ds":[…],"hoc_vien":"…","siet":false,"xep_loai":true}` | danh sách bài; mỗi bài kèm `on_hom_nay`; `siet` = đang siết quyền; `xep_loai` = thang xếp loại của học viên này có ≥ 2 bậc (trang ẩn thẻ «Chưa biết bắt đầu từ đâu?» khi false; thiếu khoá = coi như true) |
| `{"type":"bot","text":"...","nut":"n03","muc_tieu":"I'd like a window seat, please.","nhanh":"mo_bai\|dung\|sai\|lac_de\|khac\|ho_tro\|tu_qua\|on_bu\|doi_cau\|nghe_lai"}` rồi **ngay sau đó một binary MP3** | bot nói; client phát MP3, bịt mic tới khi phát xong. `ho_tro` = bậc 2–3 của thang hỗ trợ khi bé kẹt (đọc chậm theo cụm, chữ tất định); `tu_qua` = kẹt `GIOI_HAN_KET` (4) lượt liên tiếp nên bot tự qua câu (lời "Không sao đâu bạn, mình học câu khác rồi quay lại sau nhé" + lời mở nút kế, nút bị đánh dấu ôn); `on_bu` = lượt vừa kích ôn bù: lời khen + lời mở của NÚT ÔN, và `nut` là nút ôn (không phải nút vừa chấm). **`muc_tieu`** (#64) = câu tiếng Anh học viên phải nói TIẾP THEO, để UI hiện thẻ lớn: có ở MỌI tin `bot` (`mo_bai`, `dung`, `sai`, `lac_de`, `khac`, `nhac`, `tam_nghi`, `ho_tro`, `tu_qua`, `on_bu`…); sau lượt `dung` là câu của nút kế (hoặc của nút ôn khi `on_bu`), hết bài thì `""`. Các `bot_them` nối sau không mang nó (cùng nút với `bot` đứng trước) |
| `{"type":"nguoi_tam","text":"..."}` | chữ nhận dạng TẠM, về mỗi ~500 ms trong lúc đang nói |
| `{"type":"nguoi","text":"..."}` | chữ cuối của lượt |
| `{"type":"do","stt_ms":340,"stt_cach":"chữ cuối","phan_loai_ms":0,"tong_ms":341,"nhanh":"dung","cach":"khop_chuoi\|llm\|du_phong","trung":true,"ket":0}` | số đo lượt vừa rồi, tính từ lúc KẾT LƯỢT; `nhanh` là nhãn phân loại; `trung` = có dùng audio sinh sẵn không; `ket` = số lượt không đúng liên tiếp ở nút (sai, lac_de, im lặng đã nhắc; 0 khi đúng) |
| `{"type":"trang_thai","text":"..."}` | dòng trạng thái ngắn (kể cả lời từ chối: chưa xuất bản, không có quyền, khoá kiến thức không học trên web…) |
| `bot` với `nhanh:"khac"` + MP3 (câu đệm "Để mình xem nào"), rồi nhiều `{"type":"bot_them","text":"..."}` + MP3, rồi `{"type":"bot_het"}` | đường đầy đủ: câu đệm phát ngay, câu trả lời tới nối sau từng câu; client xếp hàng phát liền, chỉ mở mic sau `bot_het` |
| `{"type":"nghe_xong"}` | chữ tạm đã khớp câu mục tiêu, server tự kết lượt — trình duyệt ngừng gửi, không gửi `het_noi` |
| `bot` với `nhanh:"nhac"` + MP3 | im 10 s sau khi bot nói xong: nhắc, đọc lại câu mục tiêu |
| `bot` với `nhanh:"tam_nghi"` + MP3, rồi `{"type":"tam_nghi"}` | im 30 s: đóng phiên, trình duyệt hiện nút "Mở phiên học mới" |
| `{"type":"ket_thuc"}` rồi `{"type":"diem","diem":{…}}` | hết bài; điểm rubric cuối buổi (có dẫn chứng trích nguyên văn) |
| `{"type":"buoi_khong_hop_le","vi_sao":"…"}` | bài có 8 giai đoạn mà buổi không qua S7 → không tính `xong` (BR-12) |
| `{"type":"on_tap","so_nut":3}` | đã mở buổi ôn, tiếp theo là `bot` mở bài |
| `{"type":"hanh_trinh",…}` | Hành trình của tôi (`so_lieu.hanh_trinh`) |
| `{"type":"xep_loai_hoi","text":"…","nut":…,"bac":…,"vong":…}` + MP3 / `{"type":"xep_loai_xong","ket_luan":{…}}` | câu Placement Test kế / kết luận (chỉ khuyến nghị, tin cậy < 0,6 thì gắn cờ rà soát) |
| `{"type":"can_ma","text":"…","sai":true}` | chưa có mã / mã không dùng được (thông điệp cố ý chung chung); IP sai nhiều lần thì chờ 15 phút |
| `{"type":"noi_lai","nut":"n03","muc_tieu":"…"}` | đã nối lại sau khi bị cắt; trình duyệt tiếp tục trạng thái mic đang có |

## Giao thức admin (`ws://127.0.0.1:8877/ws-admin`)

Admin đi qua WebSocket (lịch sử: thư viện `websockets` cũ không đọc được thân POST). Nay đã là
Starlette nhưng giữ giao thức để không phải viết lại `admin.html`. Khi có `ADMIN_MAT_KHAU`:
`/admin` hỏi mật khẩu → cookie `dulich_admin` HttpOnly SameSite=Strict, sống 12 giờ; WebSocket
thiếu cookie hoặc sai Origin bị đóng với mã 4401. Lỗi nào cũng trả `{"type":"loi","text":…}`.

**Sản phẩm luyện nói, học viên, số đo** (`server.Admin.xu_ly`):

| client → server | server → client |
|---|---|
| `{"type":"ds"}` | `{"type":"ds","ds":[…],"dung_llm":false}` — mọi sản phẩm; `dung_llm` = có hiện nút LLM không |
| `{"type":"doc","ma":"EN-NH"}` | `{"type":"doc","sp":{…}}` — kèm giáo trình |
| `{"type":"luu","sp":{ma,ten,master_prompt,so_nut,xung_ho,…},"moi":true}` | `da_luu` kèm `sp`. Mã 2–20 ký tự không dấu. `xung_ho` = `{bot, hoc_vien}` (1–3 chữ, ≤ 20 ký tự; ô trống = mình/bạn), sai thì `loi`; lưu một phần (không gửi `xung_ho`) thì giữ nguyên |
| `{"type":"sinh","ma":…}` | `dang` rồi `da_sinh` hoặc `loi`. **Tắt** trừ khi `ADMIN_DUNG_LLM=1`; khoá kiến thức chuyển sang `kt_sinh` |
| `{"type":"sua_nut","ma":…,"i":0,"nut":{…}}` hoặc `{"ten":…,"ket":…}` | `da_luu` hoặc `loi` |
| `{"type":"xuat_ban","ma":…,"bat":true}` | `da_luu` hoặc `loi` |
| `{"type":"xoa","ma":…}` | `ds` (kèm số bản ghi tiến độ đã xoá) |
| `{"type":"ham_nong","ma":…}` | `dang` rồi `da_luu` — tổng hợp giọng sẵn mọi lời mở + ngữ liệu |
| `luat_doc {ma}` / `luat_ghi {ma, ds}` | `luat {ma, ds, mac_dinh}` — luật rẽ nhánh của sản phẩm |
| `nhom_ds` / `nhom_doc {ma}` / `nhom_luu {nhom}` / `khoi_xem {ma}` | nhóm L1 và 10 khối Master Prompt (`khoi_xem` = kết quả ghép L1 + L2) |
| `tien_do` hoặc `tien_do {ma}` | `{"type":"tien_do","ds":[…]}` |
| `thu_mo {ma}` / `thu_noi {text}` | `thu_bot` — chạy thử bài còn nháp, không ghi tiến độ |
| `suc_khoe {ma}` | sức khoẻ từng nút theo bản |
| `cham_oan {ma}` / `chap_nhan_them {ma, nut, cau}` / `bo_qua_oan {ma, khoa}` | hàng chờ chấm oan; "chấp nhận" thêm câu vào `chap_nhan` của đúng một nút (qua `soan.kiem`) |
| `canh_bao_ds` / `canh_bao_dong {i, trang_thai}` / `nguong_ghi {nguong}` | `canh_bao_ds {ds, nguong}` |
| `hv_ds` | `{"type":"hv_ds","ds":[…],"san_pham":[…],"cau_hinh":{…}}` — mọi học viên kèm mã, quyền, tiến độ |
| `{"type":"hv_tao","ten":"Bé An","ghi_chu":"…","ep":false}` | `hv_ds` kèm `moi`; tên gần trùng người đã có (bỏ dấu, hoa thường) thì `hv_trung` — gửi lại với `ep:true` để vẫn tạo |
| `{"type":"hv_sua","hv":"<id>","ten":"…","ghi_chu":"…"}` | `hv_ds` — đổi tên không đụng mã, quyền, tiến độ |
| `{"type":"hv_doi_ma","hv":"<id>"}` | `hv_ds` kèm `moi` — mã cũ chết ngay |
| `{"type":"hv_trang_thai","hv":"<id>","trang_thai":"thu_hoi\|hoat_dong"}` | `hv_ds` |
| `{"type":"quyen_ghi","hv":"<id>","quyen":[…]}` | `hv_ds` — ID lạ thì `loi`, không tạo quyền mồ côi |
| `{"type":"siet_quyen","bat":true}` | `hv_ds` — bật/tắt cưỡng chế quyền |

**Khoá kiến thức, phương pháp, lớp, giáo viên, tài khoản, duyệt trang** (`admin_kt.py`, hợp đồng
đầy đủ ở docstring; tiền tố `kt_ pp_ lop_ gv_ tk_ trang_ bao_loi_`):

| nhóm | lệnh |
|---|---|
| khoá kiến thức | `kt_kich_ban_luu {ma, giaotrinh}` (sửa tay qua `kien_thuc.kiem`) · `kt_sinh` / `kt_dich` (tắt mặc định) · `kt_thieu_dich {ma, lang}` · `kt_duyet_ngon_ngu {ma, lang, duyet}` · `kt_xem_thu {ma, node_id, lang, pp?}` (trang dựng tự động, không LLM) · `kt_so_lieu {ma}` |
| chờ duyệt / thẩm định | `kt_cho_duyet` · `kt_tham_dinh {ma}` · `kt_tra_lai {ma, ly_do}` |
| phương pháp | `pp_ds` · `pp_ghi {pp}` · `pp_xoa {ma}` |
| lớp | `lop_ds` · `lop_tao {ten, bai, so_cho, han, giao_vien}` · `lop_sua {ma, …}` · `lop_hv {ma}` |
| giáo viên | `gv_tao {ten, quyen?}` · `gv_trang_thai` · `gv_quyen {ma, quyen[]}` · `gv_khoa_api {ma, nhan?}` (khoá hiện MỘT lần) · `gv_thu_hoi_api {ma, jti?}` |
| tài khoản (#42) | `tk_ds` · `tk_tao {ten_dang_nhap, mat_khau, vai, ten, quyen?, noi_voi?}` · `tk_doi_mk` (kết nối cũ chết) · `tk_trang_thai {…, "hoat_dong"\|"khoa"}` |
| duyệt trang | `trang_ds` (200 trang gần nhất) · `trang_doc {id}` · `bao_loi_ds` · `bao_loi_xong {trang}` |

`sua_nut`, `xuat_ban`, `chap_nhan_them` đều chạy qua `soan.kiem()` (khoá kiến thức: `kien_thuc.kiem()`)
— **sửa tay cũng không phá được giáo trình**, cùng một cổng chặn với lúc sinh.

## Định dạng giáo trình luyện nói (`giaotrinh.json`)

```json
{"ten": "Tiếng Anh du lịch — cơ bản",
 "nut": [
  {"id": "n01",
   "tinh_huong": "Sân bay — làm thủ tục",
   "bot": "Chào bạn! ... Hãy nói: I'd like a window seat, please.",
   "muc_tieu": "I'd like a window seat, please.",
   "chap_nhan": ["Window seat, please.", "Can I have a window seat?"],
   "loi_thuong_gap": ["quên 'please'", "nói 'window sit'"]}
 ]}
```

`bot` là câu bot đọc (tiếng Việt, câu mẫu tiếng Anh nằm trong đó). `muc_tieu` là câu tiếng
Anh đúng — **`bot` phải chứa NGUYÊN VĂN `muc_tieu`** (`soan.kiem()` chặn). `chap_nhan` là các
cách nói khác vẫn tính đúng. Nút có thể là "hãy nói câu này" hoặc "nhân viên hỏi X, bạn trả lời"
— miễn là câu đúng xác định được trước. Trường tuỳ chọn: `giai_doan` (S1–S8), `ngu_lieu`; cấp
sản phẩm có `luat`, `khoi`, `nhom`, `xung_ho`.

**Giọng bot theo sản phẩm** (#64) — trường của SẢN PHẨM, không phải của giáo trình (không nằm trong bản
ghim; đổi là có hiệu lực từ phiên kế):

```json
{"xung_ho": {"bot": "cô", "hoc_vien": "con"}}
```

Mặc định `{"bot":"mình","hoc_vien":"bạn"}` (giữ nguyên chữ và cache audio cũ). Dùng ở mọi câu cố định
(đổi câu, câu đệm, nhắc, tạm nghỉ, sai lần hai, đọc chậm, tự qua câu, ôn lại) và trong `prompt_sinh` /
`prompt_du_phong` / `prompt_phan_loai` / `soan.prompt_soan`. `prompt_sinh` và `prompt_du_phong` còn nhận
các khối L1+L2 đã ghép `ROLE`, `TONE`, `LANGUAGE_POLICY`, `HARD_CONSTRAINTS`, `SAFETY` (không `SCOPE`,
không `OUTPUT_CONTRACT`). `doi_tuong` hoặc khối ROLE/TONE/OBJECTIVE nói tới trẻ nhỏ (≤ 12 tuổi,
"bé", "trẻ em", "mầm non"…) thì lời khen/sửa do LLM sinh bị nhắc giữ ≤ 12 từ tiếng Việt. Admin sửa ở
màn sản phẩm luyện nói → thẻ **Xưng hô**.

Khoá kiến thức (`"kieu": "kien_thuc"`) dùng schema bản 2 ở `kien_thuc.py`: mỗi nút có `kien_thuc`,
`diem_kiem` (đáp án theo mã, không bao giờ rời server), `thuat_ngu`; chữ là `{vi, en, …}`, bản dịch
chỉ tới học viên khi admin duyệt ngôn ngữ đó. Mẫu: `mau_kien_thuc/TC-CB.json`.
