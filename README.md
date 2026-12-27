# dulich-mvp (AiiRob) — học qua AI của chính người học, máy chủ không tốn token AI

**Từ 08/10/2026 (#153): máy chủ KHÔNG gọi AI nào** — không LLM, không TTS, không STT, không khoá API
trả phí. Các con (học sinh từ 13 tuổi) học bằng ChatGPT / Claude… của gia đình qua MCP (`/mcp`, plugin AiiRob); giáo viên
soạn bằng AI của họ qua `/mcp-soan`. Web chỉ còn: landing, trang phụ huynh, `/admin` (soạn tay,
duyệt, tiến độ — không nút gọi AI), `/giao-vien`. Máy chủ giữ nội dung, chấm khớp chuỗi / chấm theo
mã, tiến độ, Leitner, quyền.

Lịch sử: đây từng là super MVP "suy đoán trước" — bot giọng nói trên web sinh sẵn 3 nhánh đáp + TTS
trong lúc đọc câu yêu cầu, STT dần qua Gemini Live (đo 05/09: câu đúng ra tiếng 0–0,5 s). Toàn bộ
đường đó (`engine.py`, `nghe.py`, `models.py`, `keys.py`, `/hoc`, `/ws`, `bench/`, `cache/`) đã gỡ ở
#153; số đo và cạm bẫy cũ còn trong `CLAUDE.md` làm tài liệu lịch sử.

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
#   trang chủ → http://127.0.0.1:8877/
#   admin     → http://127.0.0.1:8877/admin

.venv/bin/python server.py --lan     # mở ra cả mạng LAN (xem cảnh báo bên dưới)
```

**Mặc định chỉ máy này nghe được.** Chạy máy với kho file mà không đặt `ADMIN_MAT_KHAU` thì
`/admin` **mở không mật khẩu**, và `/ws-admin` có lệnh `xoa` không hoàn tác được — muốn người
khác trong mạng vào thì phải nêu rõ bằng `--lan` (server in cảnh báo nếu thiếu mật khẩu). Kho
Redis mà không có `ADMIN_MAT_KHAU` thì `/admin` đóng hẳn.

## Test

```sh
.venv/bin/python -m pytest -q        # chưa tới 1 phút, KHÔNG gọi API nào
node widget/test_bieu_thuc.mjs       # ngữ pháp biểu thức của widget, so chéo với bieu_thuc.py
```

Các file test (`test_chatgpt.py`, `test_soan_mcp.py`, `test_kien_thuc.py`, `test_lop_admin_kt.py`, …)
đi qua MCP / ws-admin thật bằng client của SDK, với kho đặt sang thư mục tạm. CI chạy ở mọi PR: [docs/CI.md](docs/CI.md).

## Ba vai

**Admin** (`/admin`, mật khẩu `ADMIN_MAT_KHAU`): sản phẩm, Master Prompt (10 khối, kế thừa nhóm
L1), soát và sửa tay từng nút / kịch bản, **Xuất bản**, hàng **Chờ duyệt** khoá của giáo viên,
nhóm L1, phương pháp học, học viên + quyền truy cập, lớp + giáo viên, tài khoản, sức khoẻ nút,
chấm oan, cảnh báo, duyệt trang ChatGPT đã dựng, xem thử widget. **Không có nút nào gọi AI** (#153;
Sinh bài, Hâm nóng, Chạy thử, Dịch LLM, `/admin/do` đã gỡ): soạn bài là việc của giáo viên.

**Giáo viên**: soạn khoá qua MCP `/mcp-soan` (hoặc cùng plugin `/mcp` khi đăng nhập bằng tài khoản
giáo viên) từ ChatGPT / Claude Code; trang `/giao-vien` (chỉ đọc lớp + tạo khoá API cho Claude
Code). Chi tiết: `docs/giao-vien.md`.

**Phụ huynh và các con** (Thanh 18/10 tối: không còn vai Học viên):
- Phụ huynh tự đăng ký (email/SĐT + mật khẩu, Google, Facebook — `/dang-nhap` hoặc ngay màn kết nối ChatGPT/Claude),
  thêm tên các con (mỗi con một hồ sơ, không đăng nhập), nhập mã lớp cho từng con ở `/phu-huynh`. Đầu mỗi cuộc trò
  chuyện `choose_learner` hiện thẻ tên để con bấm chọn. Chọn khoá trong trò chuyện (`select_course`) hoặc ở `/phu-huynh`; học bài nói
  (`start_lesson` → `check_answer` → `save_progress`), ôn câu đến hạn (`start_review`), xếp loại
  (`placement_start` / `placement_answer`), AI tự chấm buổi theo rubric rồi nộp (`submit_session_review`);
  khoá kiến thức hiện thành trang học tương tác. Chi tiết: `chatgpt/README.md`, `docs/trang-hoc.md`.

Bài ở trạng thái `nhap` không tới người học.

## Không gọi AI

Máy chủ không có khoá API nào và không gọi mạng ra nhà cung cấp AI. Chấm bài nói = khớp chuỗi
(`mcp_hoc.cham`, ngưỡng 0,93 + biến thể `chap_nhan`); khoá kiến thức = chấm theo mã (`cham_kt`); xếp
loại = cùng luật khớp chuỗi; nhận xét cuối buổi = AI của người dùng chấm theo rubric rồi nộp. httpx chỉ
còn dùng cho Redis REST và đọc CIMD của OAuth.

## File

| file | việc |
|---|---|
| `server.py` | backend DUY NHẤT, ứng dụng ASGI (Starlette): landing, `/dang-nhap`, `/phu-huynh`, `/admin` + `/ws-admin`, `/mcp` + `/mcp-soan` + OAuth, `/giao-vien`. Chạy bằng uvicorn trên máy, hoặc trên Vercel qua `api/index.py` |
| `ca_tinh.py` | hàm THUẦN tách từ `engine.py` cũ: `chuan` (chuẩn hoá để khớp chuỗi), xưng hô, nhận diện khoá trẻ em, `ca_tinh_tu_sp`, `RUBRIC_MAC_DINH` |
| `kho.py` | dữ liệu: sản phẩm, bản ghim, tiến độ, học viên + mã + quyền, tài khoản, giáo viên, lớp, nhóm L1, cảnh báo, trang đã dựng, cấu hình; `seed()` |
| `luu_tru.py` | tầng lưu dưới `kho.py`: file JSON (mặc định) hoặc Redis REST (`DULICH_KHO=redis`) |
| `soan.py` | hướng dẫn soạn giáo trình luyện nói (`huong_dan_soan`, cho AI của giáo viên) + cổng kiểm `kiem()` |
| `khoi.py` | 10 khối Master Prompt, kế thừa L1 (nhóm) → L2 (sản phẩm); `HARD_CONSTRAINTS`/`SAFETY` khoá cứng (BR-05) |
| `luat.py` | luật rẽ nhánh admin sửa ở /admin (phiên giọng nói dùng nó đã gỡ, #153) |
| `giai_doan.py` | máy trạng thái 8 giai đoạn buổi học; chỉ bật khi giáo trình khai `giai_doan` |
| `xep_loai.py` | Placement Test thích ứng: thang riêng cho trẻ em / người lớn (chỉ bài luyện nói), bắt đầu bậc giữa, lên/xuống theo kết quả; chạy qua MCP, trạng thái lưu ở kho |
| `so_lieu.py` | số đo sau buổi học: sức khoẻ nút, chấm oan, Hành trình, Ôn hôm nay |
| `kien_thuc.py` | schema kịch bản khoá kiến thức (bản 2) + cổng `kiem()`; chữ nhiều ngôn ngữ `{vi, en, …}` |
| `dao_dien.py` | đạo diễn khoá kiến thức: server quyết nút nào mở, qua nút khi nào, đổi phương pháp khi sai 2 lần |
| `cham_kt.py` | chấm điểm kiểm theo MÃ (độc lập ngôn ngữ); `hieu()` đọc câu nói ("chọn B", "11 triệu 236 nghìn") |
| `phuong_phap.py` | 8 phương pháp học mặc định; bản admin sửa trong kho thắng |
| `cong_kiem.py` | cổng kiểm trang `render_page` trước khi tới widget |
| `bieu_thuc.py` | máy tính biểu thức cho khối mô phỏng, cùng ngữ pháp với widget |
| `soan_kt.py` | hướng dẫn soạn kịch bản kiến thức (`huong_dan_soan`) + bảng chuỗi phải dịch (`can_dich`, `_dat`, `luat_dich`) — không gọi LLM |
| `admin_kt.py` | lệnh `/ws-admin` của khoá kiến thức, phương pháp, lớp, giáo viên, tài khoản, duyệt trang |
| `so_lieu_kt.py` | số đo khoá kiến thức theo phần / phương pháp / ngôn ngữ; tiến độ lớp |
| `tham_dinh.py` | thẩm định trước khi xuất bản: tiêu chí cố định + kiểm tự động, gắn phiên bản |
| `oauth.py`, `trang_oauth.py` | máy chủ OAuth 2.1 tự làm, không trạng thái (JWT ký `BI_MAT`): email/SĐT/tên đăng nhập + mật khẩu, đăng ký phụ huynh, mã giáo viên; khoá API giáo viên (Google/Facebook: `dang_nhap_mxh.py`) |
| `dang_ky_email.py` | đăng ký phụ huynh bằng email + mã 6 số gửi qua SMTP/SES, dùng bởi `api_m.py` (#293) |
| `mcp_hoc.py` | tool học: `choose_learner` (thẻ chọn con, widget `widget/chon_con.html`), `get_profile`, `list_lessons`, `start_lesson` (bài nói trả `mo_buoi` lời chào; không `lesson` thì chọn bài gần nhất, kèm `bai_khac`), `get_step`, `check_answer` (nhận `learner_said` hoặc `answer`; bài nói trả `goi_y`/`moi_noi_lai`/`loi_khop` khi sai, `khen` khi đúng), `save_progress` (`idempotency_key` tuỳ chọn) + tool app `render_page`, `submit_checkpoint`, `report_content`, `show_progress` (trang hồ sơ tiến độ `widget/tien_do.html`, #121) |
| `mcp_soan.py` | tool soạn bài (16 tool, bảng ở `docs/giao-vien.md`); server này mang cả tool học viên ⇒ bộ hợp nhất 26 tool phục vụ cả `/mcp` lẫn `/mcp-soan` |
| `trang_phu.py` | trang không JS: `/quyen-rieng-tu`, `/dieu-khoan`, `/giao-vien` |
| `admin.html` | trang quản trị (các tab liệt kê ở mục "Ba vai") |
| `tokens.css` | token Design System dùng chung cho học viên + admin (`docs/design-system/*.svg`) |
| `widget/hoc.html` | widget trang học MCP Apps MỘT file, URI `ui://aiirob/hoc-v1.html`; `host_gia.html` là host giả để thử ở máy, `mau_trang.json` là trang mẫu |
| `api/index.py`, `vercel.json` | lối vào Vercel (rewrite mọi đường về `api/index`, region `sin1`, `includeFiles`) |
| `giaotrinh.json` | ~10 nút bài tiếng Anh du lịch — chỉ là **hạt giống**, nạp thành sản phẩm `EN-DL` lần chạy đầu |
| `mau_kien_thuc/` | khoá kiến thức mẫu `TC-CB` (tài chính), `YT-01` (y tế) + nhóm `TC`/`YT`, nạp một lần |
| `du_lieu/` | kho file (khi không dùng Redis): `san_pham/`, `ban/`, `nhom/` trong git; `tien_do/`, `hoc_vien/`, `ma_moi/`, `tai_khoan/`, `trang/`… ngoài git |
| `chatgpt/` | gói plugin upload vào ChatGPT (skill, icon, `.app.json`) + tài liệu |
| `scripts/day_len_redis.py` | đẩy `du_lieu/` lên Redis khi dựng kho ở chỗ mới |
| `docs/` | `giao-vien.md` (chế độ giáo viên), `trang-hoc.md` (hợp đồng server ↔ widget), `design-system/` |
| `log/admin-*.txt` | log của trang admin khi chạy máy (tự sinh) |

## Biến môi trường

| biến | ý |
|---|---|
| `ADMIN_MAT_KHAU` | mật khẩu `/admin`. Kho Redis mà không đặt thì `/admin` đóng hẳn |
| `DULICH_KHO=redis` + `KV_REST_API_URL`/`KV_REST_API_TOKEN` (hoặc `UPSTASH_REDIS_REST_URL`/`_TOKEN`) | kho ở Redis. Không đặt = file JSON trong `du_lieu/` |
| `BASE_URL`, `BI_MAT` | OAuth + MCP. Thiếu một trong hai thì không có route `/mcp`, `/mcp-soan`, `/authorize`, `/giao-vien`… Đổi `BI_MAT` là mọi kết nối phải nối lại |
| `CHO_LOCALHOST=1` | cho redirect loopback trên `/mcp` (thử ở máy) |
| `TEN_TRO_LY` | tên trợ lý trên trang đăng nhập (mặc định `AiiRob`) |
| `DULICH_DEM` | thư mục bộ đếm nguyên tử khi chạy kho file (mặc định `du_lieu/_dem`) |
| `AIIROB_WEBHOOK_SECRET` | bật webhook sang AiiGrow (app thưởng của Ba Mẹ, `aiigrow_webhook.py`). **Bắt buộc ở CẢ HAI bên** — AiiRob (dulich-mvp) và AiiGrow — **cùng một giá trị** (AiiGrow thiếu thì trả 503). Đặt bằng `printf %s "$KHOA" \| vercel env add AIIROB_WEBHOOK_SECRET production`, KHÔNG dùng `echo` (thêm `\n` cuối ⇒ AiiGrow so chữ ký sai, mọi webhook 401). Không đặt = không gửi gì |
| `AIIGROW_WEBHOOK_URL` | tuỳ chọn, mặc định **prod** `https://aiigrow.aiilab.vn/api/aiirob` |
| `AIVE_API_KEY` + `GIONG_NOI_BAT=1` | giọng nói AIVE trong trang học của app (`giong_noi.py`, #228): TTS `T1` + STT `S1`, không LLM. Thiếu một trong hai = TẮT (mặc định). Tuỳ chọn: `AIVE_BASE_URL`, `GIONG_NOI_TOI_DA_CHU` (300), `GIONG_NOI_DOC_NGAY` (200), `GIONG_NOI_NGHE_NGAY` (400), `GIONG_NOI_DOC_IP_NGAY` (3000), `GIONG_NOI_NGHE_IP_NGAY` (3000), `GIONG_NOI_DOC_TONG_NGAY` (3000), `GIONG_NOI_NGHE_TONG_NGAY` (20000) — xem `docs/MOBILE.md`. Nói chuyện với Rob (#246): `NOI_CHUYEN_HOI_NGAY` lượt hỏi Rob L1 / con / ngày (20 trên production, 999 nơi khác) — `docs/HOC-TRONG-APP.md` |
| `SMTP_HOST`, `SMTP_PORT` (587, STARTTLS), `SMTP_USER`, `SMTP_PASS`, `MAIL_FROM` | thư mã xác nhận đăng ký (`dang_ky_email.py`, #293) qua SES. Thiếu host/user/pass thì `dang-ky/gui-ma` trả 503. `MAIL_FROM` mặc định `AiiRob <no-reply@aiilab.vn>` |
| `AIIGROW_WEBHOOK_TIMEOUT` | tuỳ chọn, giây mỗi lượt gửi (mặc định 2, kẹp 0,5–10; connect tối đa 1). Lỗi mạng / 5xx thử lại đúng 1 lần trong ngân sách timeout + 1 s |

> ⚠️ Chỉ đặt `AIIROB_WEBHOOK_SECRET` ở môi trường **Production**. URL mặc định trỏ prod AiiGrow, nên Preview hay máy dev nào có khoá cũng sẽ cộng điểm thật cho con. Muốn thử thì đặt thêm `AIIGROW_WEBHOOK_URL` trỏ bản thử của AiiGrow.

## HTTP

Luôn có: `/` = `/gioi-thieu` (landing page tĩnh `gioi_thieu.html`) · `/hoc`, `/v/<mã>` (link cũ của trang
học giọng nói đã gỡ → 302 về `/phu-huynh`, hoặc `/` khi không có OAuth) · `/admin` · `POST /admin/dang-nhap` ·
`/admin/widget` · `/tokens.css` · `/healthz` · `/healthz/tep` (gói có widget + khoá mẫu không) ·
`/quyen-rieng-tu` · `/dieu-khoan` · WebSocket `/ws-admin`.

Khi có `BASE_URL` + `BI_MAT`: `/.well-known/oauth-protected-resource[/mcp|/mcp-soan]` ·
`/.well-known/oauth-authorization-server` · `POST /register` (DCR) · `/authorize` (đăng nhập + đăng ký phụ huynh) · `/dang-nhap`
· `/dang-nhap/google|facebook[/ve]` (bật theo env) · `/phu-huynh` · `/chon-khoa` (chuyển về `/phu-huynh`) · `POST /token` · `/mcp` · `/mcp-soan` · `/giao-vien` · `POST /giao-vien/khoa-api`
· `/giao-vien/thoat`.

## Giao thức admin (`ws://127.0.0.1:8877/ws-admin`)

Admin đi qua WebSocket (lịch sử: thư viện `websockets` cũ không đọc được thân POST). Nay đã là
Starlette nhưng giữ giao thức để không phải viết lại `admin.html`. Khi có `ADMIN_MAT_KHAU`:
`/admin` hỏi mật khẩu → cookie `dulich_admin` HttpOnly SameSite=Strict, sống 12 giờ; WebSocket
thiếu cookie hoặc sai Origin bị đóng với mã 4401. Lỗi nào cũng trả `{"type":"loi","text":…}`.

**Sản phẩm luyện nói, học viên, số đo** (`server.Admin.xu_ly`):

| client → server | server → client |
|---|---|
| `{"type":"ds"}` | `{"type":"ds","ds":[…]}` — mọi sản phẩm |
| `{"type":"doc","ma":"EN-NH"}` | `{"type":"doc","sp":{…}}` — kèm giáo trình |
| `{"type":"luu","sp":{ma,ten,master_prompt,so_nut,xung_ho,…},"moi":true}` | `da_luu` kèm `sp`. Mã 2–20 ký tự không dấu. `xung_ho` = `{bot, hoc_vien}` (1–3 chữ, ≤ 20 ký tự; ô trống = mình/bạn), sai thì `loi`; lưu một phần (không gửi `xung_ho`) thì giữ nguyên |
| `sinh`, `ham_nong`, `thu_mo`, `thu_noi` | `loi` — lệnh gọi AI cũ, gỡ #153 |
| `{"type":"sua_nut","ma":…,"i":0,"nut":{…}}` hoặc `{"ten":…,"ket":…}` | `da_luu` hoặc `loi` |
| `{"type":"xuat_ban","ma":…,"bat":true}` | `da_luu` hoặc `loi` |
| `{"type":"xoa","ma":…}` | `ds` (kèm số bản ghi tiến độ đã xoá) |
| `luat_doc {ma}` / `luat_ghi {ma, ds}` | `luat {ma, ds, mac_dinh}` — luật rẽ nhánh của sản phẩm |
| `nhom_ds` / `nhom_doc {ma}` / `nhom_luu {nhom}` / `khoi_xem {ma}` | nhóm L1 và 10 khối Master Prompt (`khoi_xem` = kết quả ghép L1 + L2) |
| `tien_do` hoặc `tien_do {ma}` | `{"type":"tien_do","ds":[…]}` |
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
| khoá kiến thức | `kt_kich_ban_luu {ma, giaotrinh}` (sửa tay qua `kien_thuc.kiem`) · `kt_sinh` / `kt_dich` (trả `loi`, gỡ #153) · `kt_thieu_dich {ma, lang}` · `kt_duyet_ngon_ngu {ma, lang, duyet}` · `kt_xem_thu {ma, node_id, lang, pp?}` (trang dựng tự động, không LLM) · `kt_so_lieu {ma}` |
| chờ duyệt / thẩm định | `kt_cho_duyet` · `kt_tham_dinh {ma}` · `kt_tra_lai {ma, ly_do}` |
| phương pháp | `pp_ds` · `pp_ghi {pp}` · `pp_xoa {ma}` |
| lớp | `lop_ds` · `lop_tao {ten, bai, so_cho, han, giao_vien}` · `lop_sua {ma, …}` · `lop_hv {ma}` |
| giáo viên | `gv_tao {ten, quyen?}` · `gv_trang_thai` · `gv_quyen {ma, quyen[]}` · `gv_khoa_api {ma, nhan?}` (khoá hiện MỘT lần) · `gv_thu_hoi_api {ma, jti?}` |
| tài khoản (#42) | `tk_ds` · `tk_tao {ten_dang_nhap, mat_khau, vai, ten, quyen?, noi_voi?}` · `tk_doi_mk` (kết nối cũ chết) · `tk_trang_thai {…, "hoat_dong"\|"khoa"}` |
| duyệt trang | `trang_ds` (200 trang gần nhất) · `trang_doc {id}` · `bao_loi_ds` · `bao_loi_xong {trang}` |

`sua_nut`, `xuat_ban`, `chap_nhan_them` đều chạy qua `soan.kiem()` (khoá kiến thức: `kien_thuc.kiem()`)
— **sửa tay cũng không phá được giáo trình**, cùng một cổng chặn với MCP soạn bài.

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
không `OUTPUT_CONTRACT`). `doi_tuong` hoặc khối ROLE/TONE/OBJECTIVE nói tới người học nhỏ tuổi (
"bé", "trẻ em", "mầm non"…) thì lời khen/sửa do LLM sinh bị nhắc giữ ≤ 12 từ tiếng Việt. Admin sửa ở
màn sản phẩm luyện nói → thẻ **Xưng hô**.

Khoá kiến thức (`"kieu": "kien_thuc"`) dùng schema bản 2 ở `kien_thuc.py`: mỗi nút có `kien_thuc`,
`diem_kiem` (đáp án theo mã, không bao giờ rời server), `thuat_ngu`; chữ là `{vi, en, …}`, bản dịch
chỉ tới học viên khi admin duyệt ngôn ngữ đó. Mẫu: `mau_kien_thuc/TC-CB.json`.
