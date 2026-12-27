# CLAUDE.md — dulich-mvp

`README.md` mô tả kiến trúc, giao thức WebSocket và định dạng `giaotrinh.json` — **đọc nó
trước**. File này chỉ ghi những gì KHÔNG suy ra được từ mã: số đo, cạm bẫy đã cắn, và ranh
giới của dự án.

**App di động phụ huynh (Expo, `mobile/`) + API `/api/m/*` (`api_m.py`): xem `docs/MOBILE.md`.**

Repo đã đẩy: `github.com/tanthanhkid/dulich-mvp` (private), nhánh `main`.

## ⚠ Từ 08/10/2026 (#153): AiiRob CHỈ MCP — máy chủ KHÔNG gọi AI nào (trừ BỐN ngoại lệ ghi ở mục này)

**Ngoại lệ duy nhất (Thanh 20/10/2026 17:2x):** tính năng *AI đánh giá/summary* cho phụ huynh — máy chủ gọi AI, CHỈ gói Premium,
model rẻ (Gemini Flash-Lite/Haiku), giới hạn lượt/tháng, env `AI_PROVIDER`/`AI_API_KEY`; thiếu env thì ẩn. Chi tiết `docs/MOBILE.md`.
Dữ liệu gửi AI chỉ là SỐ LIỆU theo danh sách trắng (`ai_danh_gia._diem_an_toan`: tổng, đạt, điểm từng tiêu chí, ngày) — KHÔNG gửi chữ tự do
(`dut_ket` lời con tự đúc kết, `dan_chung`, `nhan_xet`); lượt GIỮ trước khi gọi (kiểm + trừ trong `luu_tru.khoa`), gọi hỏng thì trả lại (Codex P1 #177).

**Ngoại lệ 2 — HỌC NGAY TRONG APP (Thanh 20/10/2026 21:1x):** *"đường học qua ChatGPT plugin/MCP khó bán → xây trang học ngay trong
app phụ huynh"*. Trọng tâm học chuyển vào app (`mobile/…/tre/[id]/hoc.tsx`, API `GET/POST /api/m/con/:id/hoc*`); MCP VẪN GIỮ nhưng là
đường phụ ("Học cùng ChatGPT/Claude"). Chấm KHÔNG gọi AI (`hoc_app.py` tái dùng `mcp_hoc._nop`/`cham_kt`/`loi_day`, chung tiến độ với MCP).
Gia sư Rob (`gia_su.py`) do MÁY CHỦ gọi LLM: env `LLM_API_KEY`/`LLM_PROVIDER`/`LLM_MODEL`/`LLM_BASE_URL`, thiếu khoá thì GIẢ LẬP
(`giaLap:true`), giới hạn lượt/gia đình/tháng (`GIA_SU_LUOT_FREE` 20, `GIA_SU_LUOT_PREMIUM` 300), log token+USD mỗi lượt, không gửi tên
thật của con, không gửi đáp án. Đặc tả + chi phí: `docs/HOC-TRONG-APP.md`. Với người dùng không nhắc chữ "MCP", không dùng chữ "trainer".

Thanh 08/10: *"aiirob chỉ có giao diện mcp với AI, web ko có giao diện học, chỉ cho chọn giáo trình ở
trên giao diện web thôi … tôi sẽ không bao giờ tốn API token gì ở trên web của tôi hết mà toàn bộ thông
qua AI của người sử dụng thôi"*. Kế hoạch: vault `AiiLab/AiiRob - chỉ MCP, không tốn token AI.md`.

- **ĐÃ GỠ**: `engine.py` (phiên giọng nói, suy đoán trước, phân loại Jev/Gemini, TTS, chấm rubric bằng
  LLM), `nghe.py` (Gemini Live), `models.py`, `keys.py`, `hoc.html`, route `/hoc` `/ws` `/admin/do`,
  Placement Test trên web, nút Sinh bài / Hâm nóng / Chạy thử / Dịch LLM ở /admin, `soan.sinh`,
  `soan_kt.sinh/dich`, `bench/`, `cache/*.mp3`. Biến `OPENAI_API_KEY`, `GOOGLE_API_KEY`,
  `OPENROUTER_API_KEY`, `ADMIN_DUNG_LLM` không còn tác dụng — đã gỡ khỏi Vercel.
- **Còn**: hàm thuần ở `ca_tinh.py` (`chuan`, xưng hô, nhận diện trẻ em, `RUBRIC_MAC_DINH`); chấm khớp
  chuỗi `mcp_hoc.cham`; khuôn buổi; Leitner; widget ChatGPT (`widget/hoc.html`, `widget/tien_do.html`);
  /admin + /giao-vien (soạn tay, duyệt, tiến độ). `soan.huong_dan_soan` / `soan_kt.huong_dan_soan` là
  CHỮ hướng dẫn trả cho AI của giáo viên (`get_authoring_guide`), không phải prompt máy chủ gọi.
- **Đừng thêm lại** bất cứ lệnh gọi nhà cung cấp AI nào ở máy chủ. Cần "thông minh" thì để AI của người
  dùng làm rồi NỘP qua tool MCP (mẫu: `submit_session_review` — AI tự chấm rubric, server chỉ cộng điểm
  và lưu). Kiểm: `git grep -n -i "generativelanguage\|openrouter\|gemini\|tts(\|_API_KEY"` trên mã chạy = 0
  (chữ `openai/…` còn lại là khoá metadata của ChatGPT Apps SDK, không phải gọi API).
- Mọi mục bên dưới nói về `/hoc`, `/ws`, Gemini, TTS, Jev, `bench/`, `ADMIN_DUNG_LLM` là **tài liệu lịch
  sử** — giữ để hiểu quyết định cũ, không còn đúng với mã.

**Ngoại lệ 3 — GIỌNG NÓI AIVE (Thanh 15/12/2026, #228):** đọc to (TTS `T1`) + nghe bé nói (STT `S1`) trong trang học của app,
`giong_noi.py`. CHỈ giọng (LLM `L1` ở ngoại lệ 4). Khoá `AIVE_API_KEY` chỉ ở máy chủ; cờ `GIONG_NOI_BAT` mặc định TẮT; trần lượt/gia đình/ngày +
cache TTS theo hash câu; chỉ đọc chữ của bài đang học (app gửi `nguon`, không gửi câu). Chi tiết `docs/MOBILE.md` mục «Giọng nói AIVE». (Lệnh `git grep … _API_KEY` bên dưới giờ ra thêm `AIVE_API_KEY` — đúng.)

**Ngoại lệ 4 — TRÒ CHUYỆN AI Ở S6 VÀ KHOÁ GÓI (16/12/2026, #235):** `hoi_thoai.py` gọi LLM AIVE `L1`, CHỈ gia đình Premium (`ai_danh_gia.la_premium`,
kiểm ở máy chủ mỗi lượt), chỉ trong app. Không Premium / cờ `HOI_THOAI_BAT` tắt (mặc định) ⇒ S6 và gói y như cũ. Dùng lại `AIVE_API_KEY`, không thêm
nhà cung cấp. **S1–S5, S7–S8 vẫn khớp chuỗi + Leitner; đường MCP không đổi.** Đừng phá:
- Xong S6 = máy chủ đếm đủ 3 lượt ĐẠT, có cổng tất định (`_loc`) đứng sau L1 — lời học viên không tự chấm đạt được. Ghi một lượt `dung` của câu gốc,
  `cach: "app-hoi-thoai"`; bản sao S6 KHÔNG nâng hộp Leitner trừ khi có nói đúng câu mẫu.
- Luôn có lối đi khi L1 hỏng: luyện câu mẫu qua `tra-loi`, hoặc Bỏ qua.
- App gửi `khoa` mỗi câu; gọi L1 NGOÀI khoá kho (khoá tự hết sau 30 s), chỗ giữ `cho` hết sau 60 s > 2 × timeout L1. Nâng timeout thì nâng `HAN_CHO`.
- Giọng đọc chỉ theo `tinId` đã lưu của đúng con — đừng thêm đường nhận chữ từ app.
- #318: `giao_vien.py` (Rob giảng khi con bí / hỏi / sai, mọi gói) cũng gọi `L1`, chung khoá và cờ. Rob giảng chứ không chấm; cổng tất định sau L1 không được bỏ;
  đổi prompt thì chạy lại `scripts/thu_giao_vien.py` với L1 thật.
- #244: `hoi_tiep.py` (Rob hỏi thêm theo ý con trong «Nói chuyện với Rob», mọi gói) và `dong_vai.py` (gợi ý tình huống S6, Premium) cũng gọi `L1`, chung khoá, cờ và trần.
  Lượt của con phải được ghi xong TRƯỚC khi gọi; hỏng thì câu soạn sẵn / tình huống của bài đứng nguyên, không gọi lại.
- Giữ `thinking` bật: tắt thì nhanh gần gấp đôi nhưng từng chen chữ Hán vào câu tiếng Việt. Chi tiết, số đo: `docs/HOC-TRONG-APP.md`.

## Đây là super MVP chứng minh MỘT concept

Concept: **suy đoán trước**. Bot cầm lái bài học, nên trong lúc bot đang đọc câu yêu cầu,
server đã sinh sẵn 3 nhánh đáp (`dung` / `sai` / `lac_de`, cộng `sai2` theo mẫu) **và tổng
hợp giọng sẵn** cho cả bốn. Lúc người học nói xong, đường nóng chỉ còn **STT + phân loại** —
LLM sinh lời và TTS đã nằm ngoài đường chờ.

STT cũng không nằm trọn trên đường chờ: audio đẩy dần lên kênh Gemini Live **trong lúc đang
nói**, nên hết lượt chỉ còn chờ chữ cuối — mà chữ tạm khớp câu mục tiêu thì **không chờ gì
cả** (`KHOP_TAM`).

**Tách hẳn khỏi `xiaozhi-esp32` và `VoiceDemo/server`. Đừng ghép vội.** Đây là chỗ để thử
concept cho rẻ; ghép vào `bridge.py` khi concept chưa chốt là kéo theo cả máy trạng thái
mạch, giáo trình SQLite và gác cổng vào một thứ còn đang đổi mỗi giờ.

## Tầng POC: admin soạn Master Prompt → hệ thống sinh bài (22/09/2026)

Bài học **không còn đóng cứng trong `giaotrinh.json`**. Admin viết Master Prompt, `soan.py`
gọi LLM sinh ra giáo trình đúng schema cũ, sửa tay được, xuất bản; học viên chọn bài. Concept
suy đoán trước **không đổi một dòng nào** — nó chỉ chuyển từ một bài cố định sang bài bất kỳ.

- `kho.py` — `du_lieu/san_pham/<ma>.json` và `du_lieu/tien_do/<hv>__<ma>.json`. Lần chạy đầu
  `seed()` nạp `giaotrinh.json` thành sản phẩm `EN-DL` đã xuất bản, nên bài soạn tay không mất.
- **Sinh bài qua OpenRouter** (`google/gemini-3.8-flash`), đường nóng vẫn gọi thẳng Google.
  Cố ý: OpenRouter chậm hơn ~2× nhưng sinh bài là admin bấm nút rồi ngồi chờ, **không nằm
  trên đường nóng**. Đo 22/09: một lệnh JSON ngắn 3,2 s; sinh 5 nút đầy đủ **18,8 s**.
- **`soan.kiem()` là cổng chặn, không phải thủ tục cho có.** Luật sống còn: `bot` phải CHỨA
  NGUYÊN VĂN `muc_tieu`. Không có nó thì bot vẫn chạy, nhưng 4 audio sinh sẵn chẳng dẫn đi
  đâu và người học không biết phải nói gì — hỏng theo kiểu im lặng, chỉ thấy chậm. `sua_nut`
  và `xuat_ban` chạy qua cùng cổng này, nên **sửa tay cũng không phá được**.
- `sinh` lại thì sản phẩm **về `nhap`**, phải xuất bản lại. Học viên chỉ thấy bản `xuat_ban`.

**Admin đi qua WebSocket `/ws-admin`, không phải REST** — `websockets.http11.Request` chỉ có
`path/headers/method/protocol`, **không có `body`**. Thư viện không đọc thân request, nên POST
vô dụng; master prompt dài vài nghìn chữ nên query string cũng không xong.

`an_toan()` gắn băm khi tên bị lọc: "Bé An" và "Bê Ăn" đều về `B-An` nếu chỉ lọc ASCII, hai
người sẽ đè tiến độ của nhau mà không báo gì.

## Tầng cấu hình theo schema AiiLab (23/09/2026)

Gói `csdl_seedData` (ALP-SCHEMA-001, Postgres, 20 bảng nhóm A) được lấy làm **tầng trên**
của `kho.py`, không phải bản thay thế. Lý do nằm ở một số đo: grep cả gói tìm
`expected_answer` / `target_sentence` / `correct_answer` ra **0 kết quả**. Schema giả định
một bot ỨNG BIẾN (`stage_transition_rules` đếm lượt, `off_topic_budget_turns`,
`min_student_speech_ratio`); POC giả định bot ĐỌC KỊCH BẢN, mỗi nút một `muc_tieu` biết
trước. **Bỏ `muc_tieu` là mất `KHOP_TAM`, mất `audio SINH SẴN`, mất 0 ms** — cái giá đó
không nằm ở đâu trong tài liệu vì tài liệu chưa bao giờ giả định có thứ đó.

Cũng đừng kỳ vọng seed cắm vào là có bài: `session_stages.content` của seed là
`'Configured content for S3 — topic: Family Members'`. Nó chứng minh schema round-trip,
không chứa nội dung dạy được.

Bốn thứ đã lấy:

- **Ghim bản** (`enrollments.pinned_config`). Xuất bản = chụp ảnh bất biến vào
  `du_lieu/ban/<ma>__<n>.json` **rồi mới** tăng `ban` — ngược thứ tự thì có một khoảnh khắc
  sản phẩm khai `ban = 3` mà chưa có bản 3. Tiến độ ghim số bản tới khi học xong. Sản phẩm
  cũ chưa có `ban` được chụp thành bản 1 ở lần đọc đầu.
- **10 khối Master Prompt** (`khoi.py`) với `INHERIT`/`OVERRIDE`/`LOCK`. **BR-05**:
  `HARD_CONSTRAINTS` và `SAFETY` bắt buộc `LOCK`, cấp sản phẩm ghi đè thì bị bỏ qua **kèm
  một dòng nói rõ** — nuốt im lặng thì admin tưởng mình vừa đổi được luật an toàn. Master
  prompt dạng chuỗi cũ vào khối `SCOPE`; cố ý KHÔNG cắt văn xuôi thành 10 khối bằng máy.
- **Luật rẽ nhánh** (`luat.py`). `CHEN_ON` **quay lại một nút đã có**, không dựng nút mới:
  `Phien.nhanh` đánh khoá theo CHỈ SỐ nên chèn giữa `nut_ds` là mọi nhánh sinh sẵn trỏ nhầm
  nút. Quay lại còn được thêm: 4 audio nút cũ đã trong cache nên ôn bù ra tiếng ngay.
- **Ngữ liệu** (`ngu_lieu` mỗi nút) + nút **Hâm nóng cache**. Đo EN-NH: 3 câu mới 3792 ms,
  lần hai 2 ms.

Hai bẫy đã cắn khi làm, cả hai do test bắt chứ không phải nhìn ra:

- **`cau_ke` của nút ôn bù đọc lời mở nút BÊN CẠNH** trong khi hệ thống nhảy về chỗ khác:
  bot mời nói câu 2 xong lại hỏi câu 3. Người học nghe thấy ngay, log trông bình thường.
  Sửa bằng `_ke_ghi_de`, và sinh lại nhánh ngay lúc người học còn nghe lời khen ⇒ vẫn 0 ms.
- **Trần lặp đếm nhầm trục.** Đếm theo nút VỪA XONG thì mỗi nút chỉ kích được một lần trong
  đời, trần không bao giờ chạm tới — có mặt trong mã mà vô tác dụng, tệ hơn không có vì nhìn
  vào tưởng đã được bảo vệ. Phải đếm theo nút ĐƯỢC CHÈN.

Ba thứ cố ý KHÔNG lấy: Postgres (JSON soi bằng mắt được là lý do `kho.py` tồn tại), bộ
versioning đầy đủ (~10 bảng cho quy trình duyệt nhiều người; admin đang là một người), và
`session_stages` làm đơn vị điều khiển (`giai_doan.py` gán giai đoạn cho TỪNG NÚT, mịn hơn;
schema trả quyền quyết định lại cho bot — đúng thứ FR-BOT-020 cấm).

## Số đo sau buổi học (`so_lieu.py`, #33)

Bốn thứ, **không cái nào nằm trên đường nóng**: sức khoẻ từng nút (A1), hàng chờ chấm oan
(A2), Hành trình của tôi (B1), Ôn hôm nay (B2).

- **Nguồn là `du_lieu/tien_do/*.json`, KHÔNG phải `log/`.** Log là văn bản cho người soi,
  đổi chữ một dòng `self.log` là số liệu vỡ lặng lẽ. Vì vậy mỗi lượt nay ghi thêm `ban`,
  `cach` (có `tin cậy` của Jev), `on_bu`, `on_tap`. Lượt cũ không có `ban` được quy về bản
  đang ghim trong tiến độ.
- **Hàng chờ chấm oan** = lượt `sai`/`lac_de` giống câu mẫu 0,80–0,93 (trên 0,93 khớp chuỗi
  đã tha), hoặc Jev tin < 0,60. "Chấp nhận" thêm vào `chap_nhan` của **đúng một nút**, đi qua
  `soan.kiem` như `sua_nut`. "Sai thật" ghi vào `du_lieu/cham_oan_bo_qua.json`.
- **Buổi ôn (`bat_dau` + `on:true`) KHÔNG đụng `nut_i`/`xong` của bài chính.** Chỉ số nút
  trong giáo trình rút gọn không phải chỉ số của bài; ghi vào là mở lại bài chính nhảy sai
  chỗ. Buổi ôn cũng không chấm rubric, bỏ `giai_doan` (không thì BR-12 báo "thiếu S7" oan),
  và đặt `"luat": []` — **danh sách rỗng, không phải thiếu khoá**: thiếu khoá thì `BoLuat`
  lấy `LUAT_MAC_DINH` và chèn ôn bù vào buổi ôn.

## Máy trạng thái 8 giai đoạn — BẬT THEO GIÁO TRÌNH, không bật toàn cục

`giai_doan.py` dựng khuôn mẫu S1→S8 của FRD (mục 3.5.2, 5.4). Nhưng nó **chỉ bật khi giáo
trình thật có khai trường `giai_doan`** (`giai_doan.co_giai_doan()`): `giaotrinh.json` và mọi
bài sinh trước 22/09 là chuỗi nút phẳng, bật bộ điều phối cho chúng chỉ tạo **một giai đoạn
S5 dài** — thêm mã mà không thêm gì, lại thêm chỗ để hỏng.

Ba luật cứng, và đó là toàn bộ lý do module tồn tại:
- **Bot không tự quyết nhảy giai đoạn** — `DieuPhoi.xong_nut()` quyết, `Phien` chỉ hỏi.
- **S7 không bao giờ bị cắt.** Hết `LUOT_TOI_DA_BUOI` (14) thì cắt S3/S6, chừa chỗ cho S7.
- **BR-12**: buổi không qua S7 → `hop_le()` False → **không đánh dấu `xong`**, bắn cảnh báo
  AL-B11, gửi `buoi_khong_hop_le` cho client.

**Quyết định về S6, chỗ đáng tranh luận nhất:** FRD định nghĩa S6 là *giao tiếp tự do*, tức
**không có câu đúng biết trước** — mà mất cái đó là mất luôn cơ chế suy đoán trước, tức đánh
đổi cả concept cho một giai đoạn. POC giữ S6 ở dạng "tình huống mở hơn nhưng vẫn có `muc_tieu`".
Đã đo sau khi bật: câu đúng vẫn **TỔNG 0 ms**, audio vẫn `SINH SẴN`. Bản thật phải quyết lại
chỗ này, và ghi rõ nó đánh đổi gì.

`soan.py` gán giai đoạn khi sinh bài, và `kiem()` chặn hai lỗi mới: giai đoạn **đảo thứ tự**
(bộ điều phối đi tuần tự nên đảo là kẹt), và **thiếu S7** khi đã khai giai đoạn.

## Một backend, đặt trên Vercel (26/09/2026)

Thanh chốt: **chỉ một backend, nằm trên Vercel, viết sao cho chuyển đi đâu cũng được.**
`server.py` là một ứng dụng ASGI (Starlette) phục vụ cùng lúc trang học viên, `/admin`, `/ws`,
`/ws-admin`, và `/mcp` + OAuth cho plugin ChatGPT. Chạy máy bằng uvicorn, lên Vercel qua
`api/index.py`. Chuyển chỗ = đổi biến môi trường, không đổi mã.

**Production: https://aiirob.aiilab.vn** — project Vercel `dulich` (team tanthanhkids-projects,
gói **Hobby**), region `sin1`. DNS ở Cloudflare zone `aiilab.vn`: CNAME `aiirob` →
`cname.vercel-dns.com`, **DNS only** (bật proxy cam là Vercel không cấp được chứng chỉ).

| biến | ý |
|---|---|
| `DULICH_KHO=redis` + `KV_REST_API_URL/TOKEN` | kho ở Redis (Upstash `dulich-kv`, **sin1**). Không đặt = file JSON như cũ |
| ~~`OPENAI_API_KEY`, `GOOGLE_API_KEY`, `OPENROUTER_API_KEY`~~ | gỡ #153 — máy chủ không còn khoá AI |
| `ADMIN_MAT_KHAU` | mật khẩu /admin. Kho Redis mà không đặt thì /admin ĐÓNG hẳn |
| `BASE_URL`, `BI_MAT` | OAuth cho ChatGPT. Thiếu thì không có route `/mcp` |
| ~~`ADMIN_DUNG_LLM=1`~~ | gỡ #153 (nút LLM ở /admin đã xoá hẳn). Bảng biến đầy đủ: `README.md` |

Đo từ trong Vercel: `GET /admin/do` (cần đăng nhập admin) — Redis, TTS, LLM từ chính chỗ chạy.
Số đo 26/09 sau khi dời Redis về sin1: Redis 2 ms, mở bài 364 ms, câu đúng **TỔNG 0 ms** với
nhịp người thật (script trả lời sau 8 s thì `CHO` ~460 ms — xem bẫy "bộ đo trả lời TỨC THÌ").

**Danh tính = học viên có ID** (`kho.tao_hv`, bảng Học viên ở /admin → Quyền truy cập, #35):
`hoc_vien/<id>.json` = {id, ten, ma, trang_thai}. Quyền và tiến độ khoá theo **ID, không theo
tên**; tên chỉ để hiển thị. Một người đúng một mã (mã là một trường), `ma_moi/<MÃ>.json` chỉ là
chỉ mục mã → ID. Đổi mã thì mã cũ chết, tiến độ ở nguyên. Trang web và ChatGPT dùng CÙNG mã,
CÙNG tiến độ — học câu 1 trên web thì mở ChatGPT nó học tiếp câu 2. Mã chỉ trả lời "đây là ai";
được học bài nào vẫn do `co_quyen`. `du_lieu/hoc_vien/` và `du_lieu/ma_moi/` ngoài git: chứa mã.

Vì sao có ID (28/09): trước đó khoá là **cái tên admin gõ tay ở ba chỗ riêng** — lúc tạo mã,
lúc cấp quyền, và thành tên file tiến độ. "Be An" ở một chỗ, "Bé An" ở chỗ khác là hai người:
mã vẫn vào được, tiến độ cũ và quyền không đi theo, không một dòng lỗi. Dữ liệu thật đã lệch
đúng kiểu đó (5 người có tiến độ mà không có quyền, 2 người ngược lại). Người cũ được chuyển
bằng `kho.chuyen_hv()` với **ID = `an_toan(tên)` = tên file đang có**, nên không đổi tên file
nào; chạy một lần trong `seed()` (cờ `du_lieu/_chuyen_hv.json`) vì quét hết tiến độ ở mỗi lần
khởi động lạnh là đọc cả lịch sử lượt. Tiến độ ghi trước đó còn mang TÊN trong trường
`hoc_vien` — `ds_td` quy về ID bằng `an_toan`, đừng đọc trường đó như ID.

Link riêng `/v/<mã>` chuyển về `/hoc#ma=<mã>` (04/10: `/` là landing page, trang học ở `/hoc`; landing tự đẩy link cũ `/#ma=` sang `/hoc`) (trang học tự điền rồi xoá khỏi thanh địa chỉ). Mã
đúng thì trình duyệt được đặt cookie `dulich_hv` (JWT ID + dấu băm mã, không mang mã), nên lần
kết nối ChatGPT trên cùng trình duyệt chỉ còn nút "Tiếp tục". **Chưa đo**: trình duyệt đăng nhập
trong app ChatGPT iOS/Android có dùng chung cookie với Safari/Chrome không — không thì học viên
gõ mã một lần, có `/ma/kiem` hiện tên ngay khi gõ đủ 8 ký tự.

Cạm bẫy đã cắn khi dời lên:

- **Redis "ở Singapore" mà PING 220 ms.** Tra IP endpoint Upstash ra Singapore, nhưng đó chỉ
  là cửa vào gần nhất: `metadata.primaryRegion` là **iad1** — Vercel tạo theo region mặc định.
  Mỗi thao tác kho 220 ms ⇒ mở bài 4 s, câu đúng 15 s. Tạo Redis phải `-m primaryRegion=sin1`,
  và kiểm bằng API `v1/storage/stores`, **đừng suy region từ IP**.
- **httpx log INFO in nguyên URL, mà Gemini nhận khoá qua `?key=`** ⇒ khoá API nằm trong log
  Vercel. Trên máy không lộ vì logging chưa bật INFO. Nay khoá đi header `x-goog-api-key` (cả
  REST lẫn Live), và `server.py` chặn logger `httpx`/`httpcore` ở WARNING.
- **Hobby cắt WebSocket sau 300 s.** Trình duyệt tự nối lại (giãn 1→15 s) và gửi `bat_dau` +
  `tiep` + `noi_lai`: server dựng lại phiên nhưng KHÔNG đọc lại câu yêu cầu. Trước đây nối lại
  gửi `tiep:false` ⇒ mở lại từ **nút 0** — ít gặp khi chạy máy, gặp mỗi 5 phút trên Vercel.
- **Vào qua `api/index.py` + rewrite trong `vercel.json`.** Để Vercel tự dò thì preset "Other"
  không nhận: build READY mà mọi đường 404. Deploy xong chờ vài giây mới curl — alias chưa lan
  cũng trả đúng trang 404 đó.
- **`sys.argv` đọc lúc import làm vỡ mọi nơi nhập module** (pytest `-q` thành số cổng). Đọc
  trong `main()`.
- `kho.py` KHÔNG gọi thẳng `Path.exists/read_text/unlink/glob` nữa — đi qua `_co/_doc/_xoa/_ds`,
  vì ở Redis đường dẫn chỉ là tên khoá. Liệt kê thư mục dùng tập chỉ mục `dl-idx:<thư mục>`
  và `_doc_het` (một lệnh MGET) — đọc từng tệp là N vòng mạng mỗi lần mở bảng Tiến độ.

Plugin ChatGPT (gói ở `chatgpt/`, chi tiết `chatgpt/README.md`):

- **Concept suy đoán trước không đi theo**: ChatGPT tự nghe/nghĩ/nói. Đi theo là nội dung, luật
  chấm nghiêm (`mcp_hoc.cham` = luật `engine.Phien.khop_chuoi`, test so hai bên) và luật ghim bản.
- **Đăng nhập chỉ hỏi "ai", bài là tham số `lesson` của tool** (#35). Trước đó bài bị chốt
  trong token ở bước OAuth thứ hai: đổi bài = ngắt kết nối plugin, và `get_profile` lấy id từ
  `tên|bài` nên một người học hai bài thành hai hồ sơ. Tham số do model điền nhưng không mở cửa
  nào: mỗi lần gọi server kiểm lại `co_quyen` + đã xuất bản. Bài sai/không được học là lỗi THƯỜNG
  (gọi `list_lessons`), chỉ lỗi danh tính mới kèm thách thức đăng nhập lại.
- **OAuth tự làm, không trạng thái**: client_id DCR, cookie nhớ người, mã, token đều là JWT ký
  `BI_MAT`. Đổi `BI_MAT` là mọi kết nối ChatGPT phải nối lại. Khai
  `authorization_response_iss_parameter_supported` thì mọi phản hồi `/authorize`, kể cả lỗi, phải
  có `iss`. Header `WWW-Authenticate` phải ASCII (chữ có dấu làm Starlette nổ lúc trả 401).
- **`.app.json` dùng `asdk_app_…`**, không phải `plugin_asdk_app_…` trên URL ChatGPT (mẫu thật
  `openai/plugins`). ID đã đăng ký: `asdk_app_6ab78213b2a08191b5157dd8caca432c`.
- **ChatGPT chụp danh sách tool lúc đăng ký app và KHÔNG tự cập nhật.** Thêm tool hay đổi tham
  số ở server thì phải vào Settings → Plugins → AiiRob → **Refresh tools**. Không làm thì model
  vẫn gọi tool cũ và còn nói thẳng "AiiRob chưa có công cụ xem danh sách bài" (28/09, khi thêm
  `list_lessons`). Kiểm bằng `GET /backend-api/aip/connectors/<app id>?include_actions=true`.
- **Upload new version đòi tên gói TRÙNG tên plugin đã đăng ký**: `dev-6ab78213b2a08191b5157dd8caca432c`
  (ChatGPT tự đặt khi tạo app ở developer mode), không phải tên mình chọn. Sai tên thì báo
  `Plugin upload name must match the existing plugin`. Tên hiển thị trên ChatGPT là "AiiRob".
- **Chấm (`check_answer`, tool ĐỌC) tách khỏi lưu (`save_progress`, tool GHI)**: tool ghi có thể bị
  đòi bấm duyệt, mà Voice không duyệt bằng giọng được.
- SDK `mcp` 2.x có hai nhánh giao thức (handshake ≤ 2025-11-25 và 2026-07-28 không trạng thái);
  test đi cả hai bằng client của SDK. `/mcp` dựng session manager TRONG từng request — serverless
  không bảo đảm lifespan.

## Khoá KIẾN THỨC đa ngôn ngữ (30/09/2026, nhánh `hoc-kien-thuc`)

Thanh chốt hướng: **môn học là kiến thức chuyên môn (tài chính, y tế…), ngôn ngữ là ngôn ngữ DẠY**,
không phải ngôn ngữ cần học. Phương pháp học cấu hình được trên hệ thống; ChatGPT đọc kịch bản +
phương pháp rồi tự dựng trang học tương tác (widget MCP Apps), nhưng không ra khỏi kịch bản. Luyện
nói tiếng Anh chỉ còn là MỘT phương pháp (`luyen_noi`), chạy như cũ. Kế hoạch có bản thử bấm được:
https://claude.ai/artifact/KbJ3MjJcuXQu2ST2tqGRSp. Hợp đồng server ↔ widget: `docs/trang-hoc.md`.

**Chia việc, và đó là toàn bộ thiết kế:** hệ thống quyết HỌC GÌ, KHI NÀO (`dao_dien.py`: nút nào
mở, qua nút khi nào, đổi phương pháp khi sai 2 lần liền); ChatGPT quyết DẠY THẾ NÀO (ghép trang từ
bộ khối của phương pháp). Server không gọi LLM khi học viên đang học.

| module | việc |
|---|---|
| `kien_thuc.py` | schema kịch bản bản 2 + cổng `kiem()`; chữ nhiều ngôn ngữ `{vi, en}` |
| `cham_kt.py` | chấm điểm kiểm theo MÃ (độc lập ngôn ngữ); `hieu()` đọc "chọn B", "11 triệu 236 nghìn" |
| `phuong_phap.py` | 8 phương pháp trong mã; bản admin sửa trong kho thắng |
| `cong_kiem.py` | cổng kiểm trang `render_page` |
| `soan_kt.py` | LLM soạn kịch bản từ master prompt + TÀI LIỆU NGUỒN; dịch nháp phần phải duyệt |
| `admin_kt.py` | lệnh /ws-admin mới (hợp đồng ở docstring) |
| `so_lieu_kt.py` | số đo theo phần / phương pháp / ngôn ngữ, gắn cờ `it_mau` dưới 5 |
| `widget/hoc.html` | widget MỘT file, URI `ui://aiirob/hoc-v1.html` (URI là khoá cache của ChatGPT) |
| `widget/tien_do.html` | trang tiến độ cố định (#121), URI `ui://aiirob/tien-do-v2.html`, tool `show_progress`; thử bằng `host_gia.html?widget=tien_do` + `mau_tien_do.json`. File widget mới phải khai tên riêng trong `vercel.json` `includeFiles`, và tool app mới phải thêm vào tập loại trừ ở `mcp_soan.py` (không thì trùng tool) |

Luật đã khoá bằng test:

- **Đáp án điểm kiểm không bao giờ xuống widget, cũng không tới ChatGPT.** Trang chỉ mang `ref`,
  server điền đề. Test soi khoá `"dap_an":` — đừng soi chuỗi con `dap_an`, `nhieu_dap_an` khớp nhầm.
- **Bản dịch chỉ tới học viên khi admin DUYỆT** (`ngon_ngu_ho_tro`). LLM dịch nháp nằm sẵn trong
  kịch bản vẫn bị bỏ qua. Điểm kiểm ở ngôn ngữ chưa duyệt: `chan` (ẩn — khoá y tế) hoặc `hien_nguon`
  (hiện đề đã duyệt bằng tiếng gốc). KHÔNG BAO GIỜ để ChatGPT tự dịch đề rồi chấm theo bản đó.
- Cổng trang chặn được: khối lạc phương pháp, nút chưa mở, `nguon` sai, đáp án số chép vào lời giảng,
  bài luyện trùng số điểm kiểm, mô phỏng tự chế. **Không** chặn được từng câu giải thích sai kiến thức
  — giảm bằng lưu mọi trang (`du_lieu/trang/`), hàng báo lỗi, admin duyệt mẫu.
- Mô phỏng: công thức do admin khai, ChatGPT chỉ tham chiếu `ref`. `bieu_thuc.py` và widget cùng MỘT
  ngữ pháp (`-2^2 = -4`), so chéo 32/32 ca bằng `node widget/test_bieu_thuc.mjs`.
- Web giọng nói không nhận khoá kiến thức (engine cần `muc_tieu`).

Login (L1–L5): refresh token xoay vòng theo họ `fam` (dùng lại quá 60 s ân hạn → thu hồi cả họ);
mã lớp tự đăng ký ở trang OAuth (chỗ đếm nguyên tử); `/giao-vien` chỉ đọc, không hiện mã học viên;
nhớ `ngon_ngu` học viên; `/quyen-rieng-tu`, `/dieu-khoan` viết theo đúng dữ liệu mã đang lưu.

Số đo 30/09 (`google/gemini-3.8-flash` qua OpenRouter): **soạn** khoá 3 nút BHXH tự nguyện từ tài
liệu nguồn **36 s, đạt ngay lần đầu**; **dịch** 71 chuỗi vi→ja **41 s, ~$0,028** (4.724/6.899 token
là token nghĩ). Cùng prompt dịch có lần về RỖNG (finish STOP, 0 ký tự) → `dich` thử lại một lần.

Bẫy cắn hôm nay:

- **`import server` chạy `tao_app()` → `kho.seed()` vào kho THẬT** trước khi test kịp đổi đường dẫn.
  Bốn fixture cũ chỉ đổi `DU_LIEU/SAN_PHAM/TIEN_DO` nên seed ghi nhóm TC/YT ra `du_lieu/nhom/`. Fixture
  phải đổi đủ `DU_LIEU, SAN_PHAM, TIEN_DO, BAN, NHOM`; đường dẫn mới trong `kho` thì viết thành HÀM
  của `DU_LIEU` (như `_trang_dir()`), đừng thành hằng lúc import.
- **`includeFiles` mẫu `*.html` không đi vào thư mục con** (glob không có `**` — SUY RA từ luật glob,
  kiểm lại sau deploy bằng `resources/read` của widget) → `widget/hoc.html`, `mau_kien_thuc/*.json`
  khai tên riêng trong `vercel.json`.
- **Widget không dùng `<form>`**: host có thể dựng iframe thiếu `allow-forms`, submit bị chặn im lặng.
- **Test gửi lệnh ws-admin lạ không tiền tố → treo vĩnh viễn**: nhánh lệnh cũ không trả lời lệnh lạ,
  `receive_json` chờ mãi, pytest không có timeout.
- **ChatGPT chưa thử thật** (widget trong Voice / iOS, tool ghi từ widget có bị đòi duyệt không,
  `client_supports_apps` trên `/mcp` stateless). Thiết kế đã chừa đường lui cho cả ba — xem kế hoạch.

## Chế độ giáo viên: soạn bài bằng LLM của giáo viên (01/10/2026, #40)

Thanh chốt: **giáo viên soạn khoá bằng ChatGPT / Claude Code của chính họ**, server không tốn token
OpenRouter; **/admin chỉ để xem và chỉnh tay** (nút sinh/dịch LLM tắt, bật lại `ADMIN_DUNG_LLM=1`).
Chi tiết, bảng tool, luật: `docs/giao-vien.md`.

- **Cửa `/mcp-soan`** (`mcp_soan.py`), phạm vi OAuth `soan`. ⚠ Thiết kế #40 ban đầu (đăng nhập bằng
  MÃ GIÁO VIÊN, app ChatGPT RIÊNG, token `aud` khác nhau không mở chéo được) **đã bị #42 thay**: nay
  `oauth.xac_thuc` nhận access token của cả hai `aud`, `/mcp` và `/mcp-soan` cùng phục vụ bộ 26 tool,
  vai trong token quyết tool nào chạy. `/mcp-soan` chỉ còn là cửa cho Claude Code.
- **Claude Code**: OAuth qua redirect loopback (tài khoản HỌC VIÊN bị chặn lúc cấp mã, `_cap_code`) hoặc **khoá API**
  (`typ=gv_api`, chỉ lưu `jti` để thu hồi; tạo ở `/giao-vien` hoặc /admin).
- **Giáo viên có `id`** (`giao_vien_id/<id>` → mã): token không được mang chính mã, mà file giáo viên
  khoá theo mã. Bản ghi cũ được vá id + quyền ở lần đọc đầu (`_bao_dam_gv`).
- **Quyền** `soan, dich, duyet_dich, xuat_ban, sua_tat_ca`; mặc định `soan, dich`. Sửa được = khoá mình
  tạo (`tac_gia`) hoặc có `sua_tat_ca`. Không `xuat_ban` ⇒ `publish_course` vào hàng chờ `cho_duyet`.
- **Thẩm định** (`tham_dinh.py`): bộ tiêu chí CỐ ĐỊNH (6 bắt buộc), gắn PHIÊN BẢN = băm bản chiếu về
  ngôn ngữ nguồn — sửa một chữ là thẩm định cũ hết hạn, thêm bản dịch thì không. Kiểm tự động chạy
  lại lúc xuất bản.
  Tiêu chí theo LOẠI khoá (#112): `TIEU_CHI` (kiến thức) vs `TIEU_CHI_NOI` (luyện nói: câu mẫu nguyên văn trong bot, câu mẫu đúng, `chap_nhan`, `loi_thuong_gap`, an toàn, hợp đối tượng 6 bắt buộc); `tieu_chi_cua(sp)` chọn, `kiem_tu_dong` cũng theo loại (nói: lỗi = `soan.kiem`, cảnh báo = bot dài cho bé, thiếu xung_ho, thiếu chap_nhan…). Server KHÔNG biết thẩm định có ở cuộc trò chuyện mới không — đỡ bằng hàng chờ admin.
- **Xưng hô qua MCP (#111)**: `create_course` / `update_course_info` nhận `address` {bot, learner} → lưu `xung_ho` {bot, hoc_vien}, kiểm bằng ĐÚNG `engine.chuan_xung_ho` như /admin. Khoá cho bé: đặt `audience` + `address` (cô/con), không thì mở buổi «Chào bạn! Mình là…». Đổi schema ⇒ Refresh tools.
- **Học thử**: tool học viên gắn thêm vào `/mcp-soan` với `NGUOI.thu` = id giáo viên, học viên
  `thu-<id>`; học bản SỐNG của khoá nháp, số bản giả `10^7 + băm`. `so_lieu*.py` bỏ qua `thu-*`.
- Gắn tool học viên vào server thứ hai: `MCPServer(tools=[Tool…], extensions=[mcp_hoc.apps])` —
  object `Apps` dùng lại được cho nhiều server; KHÔNG chép lại các tool của apps (đã có trong
  `_tool_manager` của server đầu, chép là trùng).

Bẫy cắn hôm nay:

- **LLM lưu lại kịch bản chỉ gửi chữ tiếng nguồn ⇒ xoá sạch bản dịch.** `giu_ban_dich` giữ bản dịch
  ở chữ nguồn KHÔNG đổi (ghép theo `id`, thuật ngữ theo `goc`); ngôn ngữ đã duyệt mà thiếu phần mới thì
  rút duyệt và báo.
- **Đặt lại tiến độ học thử bằng `_td_rong()` trơn thì mất `hoc_vien`/`san_pham`** — bản ghi vẫn chạy
  nhưng bảng Tiến độ và số đo không gom được. Ghi kèm hai khoá đó.
- `mau_trang` của `get_step` có `"dap_an"` của bài luyện TRONG trang (khối `dien_khuyet`) — không phải
  lộ đáp án điểm kiểm. Test soi `"dap_an":` phải soi trong `nut`, đừng soi cả gói.

## Một plugin, hai vai, tài khoản + mật khẩu (01/10/2026, #42)

- Màn `/authorize` hỏi tên đăng nhập + mật khẩu; tài khoản (`du_lieu/tai_khoan/`) trỏ tới học viên
  (`hv`) hoặc giáo viên (`gv`) sẵn có — tiến độ theo ID nên đổi kiểu đăng nhập không mất gì.
- Token kiểu tài khoản mang `tk` + `mm` = HMAC(BI_MAT, tên + BẢN BĂM mật khẩu) ⇒ đổi mật khẩu là kết
  nối cũ chết. Mọi chỗ kiểm danh tính đi qua `oauth.con_hieu_luc(payload)` (ba kiểu: tài khoản, mã
  giáo viên, mã học viên) — thêm kiểu thứ tư thì sửa ĐÚNG chỗ đó.
- `/mcp` dùng server `mcp_soan.mcp` (bộ tool hợp nhất, 26 tool) cho cả hai vai: ChatGPT chụp danh sách
  tool lúc đăng ký nên danh sách phải CỐ ĐỊNH, không đổi theo người. Vai quyết tool nào chạy được.
- Tool soạn bài gọi bởi học viên trả lỗi THƯỜNG, không kèm thách thức đăng nhập: kèm thách thức thì
  ChatGPT mở lại trang đăng nhập, học viên đăng nhập lại vẫn là học viên — vòng lặp.
- Danh tính sai giờ bị chặn NGAY Ở CỬA (401 + `invalid_token`), không đợi tới trong tool.
- **Dựng lại trang sau mỗi câu trả lời** (gặp thật khi giáo viên học thử): câu đúng mà nút chưa xong
  từng trả `o_lai` ⇒ ChatGPT "giảng lại" bằng trang mới, học viên nộp lại câu đã đạt. Nay `lam_tiep`,
  hướng dẫn "mỗi nút một trang", và `render_page` chặn trang thứ hai cùng nút + phương pháp 15 phút
  (`again=true` để vượt). Đổi tham số tool là phải bấm Refresh tools — bấm xong KIỂM `updated_at`
  qua `/backend-api/aip/connectors/<id>`: lần bấm đầu có khi không ăn.
- **Bộ đếm sai có HAI trần, đừng gộp** (#146, 06/10): đường MÃ (mã học viên, mã lớp) trần IP
  `SAI_MA_IP` = 20 mã sai KHÁC nhau / 15 phút — cả lớp ngồi sau một NAT, và một lần gõ nhầm từng bị
  đếm 3 lần (`/ma/kiem` lúc gõ, `/authorize`, `/ma/kiem` lần nữa khi trang lỗi tải lại với mã cũ) nên
  sai 2 lần là khoá cả lớp. Đường MẬT KHẨU giữ trần 5 ở khoá riêng `tk-ip:` + trần 5 theo tài khoản.
  Lượt sửa đầu dùng chung trần 20 cho cả hai ⇒ dò "một mật khẩu, nhiều tài khoản" nhanh gấp 4; agent
  kiểm độc lập bắt được, test không. Lượt vào lớp bị từ chối vì đủ chỗ đếm ở `lop_tu_choi`, không
  nằm trong `lop_cho`.
- Log Vercel KHÔNG có tên tool; soi hành vi ChatGPT bằng dữ liệu đã lưu (`kho.trang_gan_day`, tiến độ).
- Tài khoản thử trên production: `hocvien/hocvien`, `giaovien/giaovien` (giáo viên có soan, dich,
  duyet_dich, xuat_ban). Mật khẩu yếu cố ý để test — đổi trước khi đưa người thật vào.
- Tạo dữ liệu production từ máy: `vercel env pull` trả RỖNG cho biến sensitive (BI_MAT, ADMIN_MAT_KHAU);
  KV token thì có ⇒ ghi thẳng Redis bằng `kho` (`DULICH_KHO=redis`), việc cần BI_MAT thì đi qua trang
  web thật.

## Bé 6 tuổi (03/10/2026, nhánh `be-6-tuoi`, #62 #63 #64)

Chạy thử như học viên 6 tuổi trên production lộ ba lỗi cùng một gốc: engine viết cho người lớn.

- **Ôn bù (#62): quyết TRƯỚC khi chọn audio.** Nhánh `dung` sinh sẵn đã ghép lời mở nút i+1; `_re_nhanh`
  cũ chạy SAU khi audio đã chọn nên lượt kích ôn bù phát lời nút i+1 rồi nhảy về nút ôn (nghe câu B,
  bị chấm câu A). Nay `_hoi_on` (quyết, đếm trần) chạy trước, lượt kích phát `cau_on_bu` + `mo_bai` của
  nút ôn (ghép hai MP3 đã có, 0 ms), `_ap_on` làm nốt sau khi con trỏ nhích. Chấm điều kiện trên
  `lich_su + [lượt đang xử lý]` vì lượt chưa ghi (`tong_ms` chỉ biết sau khi chọn audio). **Sau `doi_cau`
  không ôn bù nữa** (xin bỏ câu mà bị kéo ngược về chính nó là làm ngược lời xin, và cũng đọc nhầm nút).
- **Thang hỗ trợ (#63)**: `Phien.ket` đếm lượt KHÔNG đúng liên tiếp ở nút — `sai`, `lac_de`, và mỗi lần
  `nhac()` (im lặng); `khac`/`nghe_lai` không tính (bé hỏi / xin nghe lại là đang tham gia). Bậc 1 như
  cũ, bậc 2–3 `cau_cham`/`cau_cham2` (đọc chậm theo cụm 2–3 từ, **chữ tất định, không LLM**, sinh sẵn
  cùng các nhánh nên vẫn 0 ms; `sai` giữ `sai2` ở bậc 2), `GIOI_HAN_KET`=4 thì tự qua câu bằng đường
  `doi_cau` (`_ghep_qua_nut`), ghi nút vào Leitner như một lần `sai` + cảnh báo `al_b06`, và **không** ôn
  bù ngược về nút vừa bỏ. «không biết / khó quá / I dont know / dạ» nhận bằng `la_can_giup` (luật tất
  định, chỉ câu ≤ 7 từ và không phải câu hỏi) — **không thêm nhãn mới**: mỗi nhãn mới phải sửa
  `NHAN`, so_lieu, admin.html (`NHAN_SK`), hoc.html và bảng 3 chữ đầu. Vẫn là `lac_de`, nhưng đi thẳng bậc
  đọc chậm. Prompt và `TIEU_CHI` đã sửa cùng lúc: `doi_cau` chỉ khi CHỦ ĐỘNG xin đổi (cũ ghi «chán, khó»
  nên «khó quá» vừa là doi_cau vừa là lac_de tuỳ đường chấm).
- **Giọng bot (#64)**: `xung_ho` {bot, hoc_vien} là trường SẢN PHẨM (mặc định mình/bạn). Mọi câu cố định
  là hàm của `xh` (`cau_doi_cau`, `cau_nhac`, …); bản mặc định phải GIỮ NGUYÊN từng chữ (có test) vì cache
  audio khoá theo chữ. `Phien` đọc sản phẩm từ kho MỘT lần lúc khởi tạo (`ca_tinh_tu_sp`), phiên chạy
  thử truyền `ca_tinh` vào. Khối vào prompt chỉ ROLE/TONE/LANGUAGE_POLICY/HARD_CONSTRAINTS/SAFETY.
  `muc_tieu` có trong mọi tin `bot` và `noi_lai` (README).
- **Ậm ừ và thông tin cá nhân (#81)**: ChatGPT thật khen bé chỉ nói «dạ» và không ổn định dặn «đừng nói địa chỉ».
  `loi_day.quy_tac_uu_tien` thêm mục `0b` vào `cach_day` của `start_lesson` (và một câu nhắc trong tóm tắt): luật
  AN TOÀN (không nhắc lại, không hỏi thêm, một câu dặn nhẹ) áp mọi bài nói, luật ậm ừ (không khen, không
  `check_answer`) chỉ cho sản phẩm trẻ em. Sửa ở server vì skill phải upload tay.

Bẫy đã cắn:

- **`cum[-2] += cum.pop()` nổ IndexError**: Python tính chỉ số đích SAU khi `pop()` chạy. Tách ra hai dòng.
- **`nhac()` cũng đếm vào thang**, nên test «sai rồi sai → bậc 2 là `sai2`» có `nhac` đứng trước thì ra `cham2`.
  Test kiểu này gọi `nhac`/`tam_nghi` SAU các lượt.
- **Test nhiều lượt vẫn phải chung MỘT event loop** (`kich_ban`): helper dựng tình huống phải là coroutine,
  gọi `kich_ban` hai lần là CancelledError ở task `suy_doan`.
- **`ham_nong` có thêm lời tất định** (đổi câu, tự qua câu, ôn bù, hai bậc đọc chậm) và nay khử trùng chữ —
  hai nút cùng câu mẫu từng bắn hai TTS song song cho một chữ. Test cũ đếm số câu phải sửa theo.
- **Lời cố định cho bé ≤ 12 từ tiếng Việt MỖI lời** (không kể câu mẫu tiếng Anh) — có test đếm, thêm ví dụ
  «Gần được rồi! Cô đọc lại nhé… Con thử nói cả câu nào» là vượt (13).
- **Đổi `xung_ho` không đổi bản ghim** (nó là trường sản phẩm, không nằm trong ảnh chụp giáo trình), nên có
  hiệu lực ngay từ phiên kế, kể cả học viên đang học dở. Lời mở nút (`bot`) là chữ của giáo trình đã soạn:
  soạn lại bài mới đổi giọng ở đó (`soan.prompt_soan` nhận `xung_ho`).
- **Chưa đo trên người thật**: ngưỡng `GIOI_HAN_KET`=4 và danh sách cụm «không biết» là suy ra từ log chạy thử,
  chưa kiểm với STT giọng bé. Phải xem log `PHAN_LOAI … can_giup` và `TRA_LOI … tu_qua` vài buổi rồi chỉnh.
- **Vòng 2 ChatGPT thật (03/10, #72 #73 #74) — sửa Ở SERVER, vì skill phải upload lại tay**:
  · **#72 mở buổi**: `start_lesson` (bài nói) trả `mo_buoi` (câu chào nói sẵn, theo `xung_ho` + `la_tre_em`: lần đầu
    «Chào con! Cô là cô AiiRob nè.», học tiếp «Chào con! Mình học tiếp câu 8 nhé.») + `kieu_mo_buoi`
    (`lan_dau`/`hoc_tiep`/`hoc_lai`); cũng nằm ở đầu `cach_day` («0. BƯỚC 0…») và đầu text kết quả, vì ChatGPT
    hay bỏ qua field phụ. Chữ ở `loi_day.py` (tất định, không LLM).
  · **#73 chấm**: `check_answer` (bài nói) khi `sai` trả `goi_y` (so TỪNG TỪ với dạng gần nhất trong `muc_tieu`/`chap_nhan`:
    «Con nói «ken», câu đúng là «cat» — nhớ tiếng t ở cuối.» / «còn thiếu «please»» / «nói thừa «um»»), `moi_noi_lai`
    («Con nói lại câu này nhé: A cat.» — ChatGPT phải KẾT lượt bằng câu này, không bằng nghĩa từ) và `loi_khop`
    (mục `loi_thuong_gap` có nhắc đúng từ đang sai; so từ, không so nghĩa); khi `dung` trả `khen` (8 mẫu xoay theo chỉ số
    nút nên hai câu liền nhau khác lời, có chèn từ cuối của câu mẫu). Tất cả theo `xung_ho`, ≤ 12 từ Việt (có test).
  · **#74 bớt vòng gọi hỏng** (mỗi vòng ~13 s với Voice): `check_answer` nhận `answer` làm bí danh của `learner_said` (cả hai
    đều tuỳ chọn ở schema; thiếu cả hai → lỗi thường nói rõ); `save_progress.idempotency_key` tuỳ chọn — thiếu thì server
    sinh `auto-<băm(bài, lượt, bằng chứng, ô 5 phút)>`, nên gửi lại y nguyên trong 5 phút là `trung_lap`, học lại sau đó vẫn
    lưu; `start_lesson` không `lesson` chọn bài ĐANG HỌC gần nhất, chưa học thì bài ĐÃ XUẤT BẢN mới nhất rồi mới nháp (cả học
    thử) và trả `bai_khac` (mã + tên các bài còn lại) nên không cần `list_lessons`. **Đổi tham số tool ⇒ Refresh tools
    trong ChatGPT, rồi kiểm `updated_at`** (checklist B).
  · **#77 `save_progress.attempts[]` cũng nhận `answer`**: ChatGPT sau #74 gửi `{node_id, answer, result}` và tự chặn vì schema
    phần tử chỉ có `learner_said`. `LuotNoi` nay `extra="ignore"` (schema không có `additionalProperties:false`, nên `result` thừa
    được bỏ qua), `learner_said`/`answer` đều tuỳ chọn ở schema, validator gộp (learner_said thắng, `answer` về None để khoá
    tự sinh không phụ thuộc dùng tên nào), thiếu cả hai → lỗi. Đổi schema ⇒ Refresh tools.
- **#79 (vòng 3 ChatGPT thật)**: `check_answer.node_id` TUỲ CHỌN — thiếu thì server lấy nút hiện tại trong tiến độ (`_vi_tri` bài nói / `dao_dien.vi_tri` khoá kiến thức; cùng chỗ `start_lesson` báo, học thử cũng vậy, không lộ đáp án; khoá kiến thức vẫn cần `checkpoint_id`). `loi_day._KHEN` không được có từ chuyên môn (phát âm, âm cuối, ngữ pháp, chuẩn) — khối TONE của bài trẻ em cấm; có test quét mọi mẫu.
- **#83 bé bỏ đi giữa buổi không mất tiến độ**: `check_answer` vẫn là tool ĐỌC, nhưng với bài nói, khi `dung` nó trả
  `luu_ngay` (đúng khi có ≥3 câu đạt chưa lưu — tính `i+1 - nut_i` đã lưu nên tự reset sau `save_progress` — hoặc vừa
  qua câu cuối) kèm «LƯU NGAY: gọi save_progress … từ câu X đến câu Y». `cach_day` luật 6 bảo lưu theo `luu_ngay`.
  Chạy cả học thử; khoá kiến thức không đổi. Đổi schema ⇒ Refresh tools.
- **#87 lượt sai cũng phải lưu**: sau #83 ChatGPT thật chỉ gửi lượt ĐÚNG vào `save_progress` (đọc «các lượt chưa lưu» thành «các lượt đúng»), mất lượt sai mà `so_lieu` (sức khoẻ nút, hàng đợi chấm oan, lỗi hay gặp) cần. Chỉ đổi chữ, không thêm ghi: text `LƯU NGAY`, `cach_day` luật 6, mô tả `save_progress`/`attempts`/`luu_ngay` đều nói «MỌI lượt chưa lưu, KỂ CẢ lượt sai, đúng nguyên lời bé, theo thứ tự». Đổi mô tả ⇒ Refresh tools.

- **Bẫy #79 + #83 (#85): `check_answer` không `node_id` mặc định theo `nut_i` ĐÃ LƯU, mà `nut_i` chỉ nhích khi `save_progress`.** ChatGPT thật bỏ `node_id` và không lưu giữa các câu ⇒ bé đúng 3 lần vẫn bị chấm câu 1, `luu_ngay` không bao giờ bật. Test #79 không bắt được vì có `save_progress` chen giữa. Nay có con trỏ phiên `kho.doc_con_tro/ghi_con_tro` (`du_lieu/con_tro/<hv>__<bài>.json` = `{i, ban, luc}`, hạn 12 giờ, khác bản thì bỏ, ghi duy nhất khi `check_answer` chấm `dung`, không phải tiến độ): nút mặc định = `max(nut_i, con trỏ)`, `luu_ngay` = con trỏ − `nut_i` ≥ 3 hoặc hết bài; kết quả báo `node_id_ke` + câu "Lượt sau truyền node_id=…". `save_progress` đặt lại con trỏ (hết bài → 0). Test chuỗi bài nói phải có ca KHÔNG `node_id` + KHÔNG save.
- **Bẫy #114: con trỏ phiên (#85) phải bị xoá ở MỌI đường đặt lại, không thì `max(nut_i, con trỏ)` đưa người học về câu cũ dù tiến độ đã về 0.** Dùng `kho.xoa_con_tro(hv, ma)`; hiện gọi ở `start_preview(reset)` (mcp_soan.py), web `bat_dau` không `tiep` (server.py; nhánh `on` ôn tập KHÔNG xoá vì không đụng bài chính) và `kho.xoa_sp` (qua `xoa_con_tro_sp`, mọi học viên của khoá). Hoàn thành bài vẫn tự đặt 0; khác `ban` thì `doc_con_tro` đã bỏ. Thêm đường nào ghi lại `_td_rong()` / xoá tiến độ thì thêm lời gọi này và một test chuỗi check_answer → đặt lại → start_lesson về n01.

## Chủ động dẫn dắt khi chỉ chào (#123)

`who_am_i` trả `goi_y` + `loi_mo` (`goi_y.py`, schema `goi_y.WhoAmI` → có `outputSchema`). Tính từ dữ liệu thật,
tái dùng `mcp_hoc.ds_bai` + `kho.den_han_on` (không dựng lại thống kê của `tien_do_cua`). Thứ tự và luật: bảng ở
`chatgpt/README.md`. Bé = bài liên quan nhất có `engine.ca_tinh_tu_sp(...)["tre_em"]` ⇒ ĐÚNG một gợi ý.
Giáo viên không `soan`/`sua_tat_ca` thì không bao giờ có việc soạn. Hướng dẫn server (`mcp_hoc.HUONG_DAN`,
`mcp_soan.HUONG_DAN`) và hai SKILL.md dặn: chào/mơ hồ → `who_am_i` → hỏi `loi_mo`; «ừ/ok/dạ» → làm luôn.
Đổi mô tả/outputSchema ⇒ Refresh tools; plugin 1.3.2 phải upload tay. Test: `test_goi_y.py`.

## Khuôn buổi 8 giai đoạn + chọn khoá theo tên (06/10/2026, góp ý Khang, #142)

Khang (coach AiiLab) dùng thử: khoá du lịch học HẾT 10 câu trong một lần, không gợi nhớ, không ôn sau chủ đề, không đọc lại
từ mẫu; trong chat khó chọn khoá. Hợp đồng: `docs/khuon-buoi.md`. Tài liệu kiểm thử theo màn hình: `docs/sprint1-mo-ta-man-hinh.md`.

- **Giáo trình đã xuất bản KHÔNG bị sửa** (bản ghim, cache audio khoá theo chữ). `khuon_buoi.dung_buoi` dựng «giáo trình buổi»
  lúc MỞ PHIÊN (ngoài đường nóng): S1 chào → S2 gợi nhớ câu cuối buổi trước → S3 câu đến hạn ôn → S4 đọc từ mẫu rồi đọc lại →
  S5 ≤ `SO_MOI`=4 câu mới → S6 tình huống mở (người lớn) → S7 ôn lại chủ đề → S8 tổng kết. Cùng schema giáo trình, nên
  `Phien` + `DieuPhoi` + suy đoán trước chạy y nguyên. Giáo trình đã khai `giai_doan` (khoá B1–B2) = một buổi, giữ nguyên.
- Id trong buổi: nút mới giữ id gốc, bản sao ôn `<id>~<vai>`, nút tổng hợp `chao`/`tu-moi`/`tong-ket`. **Ghi lượt và Leitner
  theo `khuon_buoi.id_ghi`** (bản sao → id gốc); nút tổng hợp không vào Leitner. Mọi chỗ mới đọc `luot["nut"]` phải chịu được id này.
- Tiến độ: `nut_i = vi_tri_goc` (câu MỚI đầu tiên chưa qua), `xong` chỉ khi hết buổi VÀ `buoi.het_khoa`. Buổi đang dở nằm ở
  `td["buoi_dang"]` (gt buổi + chỉ số `dp.nut_hien_tai()`), nên Vercel cắt WS 300 s thì `tiep`/`noi_lai` vào đúng nút
  (`DieuPhoi.nhay_toi`). `buoi_dang` lệch `nut_i` (MCP `save_progress` ghi chen) thì dựng lại buổi.
- **S3 không còn bị bỏ theo `den_han_on`**: khuôn chỉ đưa nút S3 khi có câu đến hạn; khoá soạn sẵn có nút S3 là nội dung thật.
- MCP: `start_lesson.lesson` nhận MÃ hoặc TÊN (`loi_day.chon_khoa`, bỏ dấu, khớp chứa); `list_lessons` liệt kê đủ khoá + «buổi x/y»;
  `start_lesson` bài nói trả nút của BUỔI; `check_answer` chấm id buổi qua `khuon_buoi.tim_nut`, con trỏ #85 chỉ nhích theo nút
  mới; `luu_ngay` ở câu mới cuối buổi. Đổi schema ⇒ Refresh tools + upload lại plugin (SKILL.md đổi).
- `prompt_cham(..., tre_em)`: nhận xét cuối buổi gửi phụ huynh (bé) hay gửi thẳng người học (người lớn).
- Khoá B1–B2: `EN-W-B1B2`, `EN-W-B1B2-02`, `EN-W-B1B2-03` = Buổi 1–3 của lộ trình 30 buổi, mỗi buổi 14 nút S1–S8, soạn từ
  Master Prompt (`~/OFFLINE_FILES/Code/_inbox-dulichmvp/TiengAnhDiLam_B1B2.md`). Sinh bằng LLM ở /admin production đang TẮT
  (`ADMIN_DUNG_LLM`) và máy không có khoá OpenRouter (biến sensitive, `vercel env pull` trả rỗng — nhớ `unset` biến rỗng, không thì
  nó đè khoá trên máy và ra 401) ⇒ giáo trình soạn bằng LLM của người soạn, qua `soan.kiem` + `tham_dinh.kiem_tu_dong`, ghi thẳng Redis.

## Chạy và dừng

```sh
.venv/bin/python server.py           # chỉ 127.0.0.1
.venv/bin/python server.py --lan     # mở ra mạng LAN
#   học viên → http://127.0.0.1:8877/
#   admin    → http://127.0.0.1:8877/admin
```

**Mặc định bind `127.0.0.1`, không phải `0.0.0.0`.** Chạy máy mà không đặt `ADMIN_MAT_KHAU`
thì `/admin` không có mật khẩu, và lệnh `xoa` không hoàn tác được — mở ra LAN phải là việc
người chạy nêu rõ.

Deploy lên Vercel: `vercel deploy --prod` ở gốc repo. Dựng kho Redis ở chỗ mới:
`DULICH_KHO=redis KV_REST_API_URL=… KV_REST_API_TOKEN=… .venv/bin/python scripts/day_len_redis.py --audio`.

**Cổng 8877, không phải 8765** — 8765 đã có process khác trên máy giữ.

Dừng thì **kill theo cổng**, đừng dùng `pkill -f` với đường dẫn tuyệt đối:

```sh
lsof -tiTCP:8877 -sTCP:LISTEN | xargs kill
```

`pkill -f /Users/thanh/.../server.py` **không trúng** process khởi động bằng đường tương
đối (`.venv/bin/python server.py`) — dòng lệnh trong bảng process là chuỗi tương đối.
Đã cắn một lần: server cũ vẫn sống, trình duyệt nối vào nó, cả một vòng test chạy trên
bản mã cũ mà không dấu hiệu nào.

## Hands-free: mic mở suốt phiên

Không phải bấm để nói. Trình duyệt chạy **VAD năng lượng thích nghi** (sàn nhiễu = EMA chậm
của các khối KHÔNG-nói) và chỉ đẩy audio lên server **khi có tiếng**. Hằng số ở đầu script
`hoc.html` (trước là `index.html`), đã chỉnh theo phòng thật:

| hằng | trị | vì sao |
|---|---|---|
| `VAO_SAN` | 0.02 | sàn tuyệt đối (≈650 ở Int16). **0.01 kích nhầm mỗi 20–40 s trong phòng im** |
| `VAO_KHOI` | 3 khối (~250 ms) | 2 khối bắt cả tiếng ghế, tiếng thở |
| `RA_MS` | 800 ms | ngưỡng RA thấp hơn ngưỡng VÀO (trễ hai mức) — đừng cắt khi người học nghỉ lấy hơi |
| `DEM_VONG` | 5 khối ≈ 400 ms | đệm vòng, gửi trước lúc VAD kịp nhận ra ⇒ không mất đầu câu |
| `LUOT_TOI_DA_MS` | 15 s | lưới an toàn ngoài spec: một lượt không đẩy quá 15 s |
| `BOT_XONG_MS` / `NGAT_MS` | 300 / 150 ms | bịt mic thêm sau khi bot phát xong / sau khi bị ngắt lời |

**Nút giữ-để-nói vẫn còn, nhưng là dự phòng** (`epNut`). Đường chính là VAD.

**Mic bịt hẳn khi bot đang phát** (`micTT === "bot"`) — nhưng VAD vẫn chạy để sàn nhiễu bám
môi trường. Ngắt lời bot bằng **bấm vào bong bóng bot** HOẶC **nút đỏ "Ngắt lời bot"** (nút
này chiếm đúng chỗ nút giữ-để-nói khi bot đang phát, nên không phải tìm). Ngắt xong chờ
150 ms mới mở VAD lại.

## Im lặng: nhắc rồi tạm nghỉ

`NHAC_SAU`, `TAM_NGHI_SAU` trong `engine.py` = **10 s** và **30 s**, đếm từ `bot_xong`:

- 10 s im → bot **nhắc**, đọc lại câu mục tiêu.
- 30 s im → bot nói câu **tạm nghỉ**, server đóng phiên và đóng kênh Live, trình duyệt hiện
  nút **"Mở phiên học mới"**. Nút đó gửi `bat_dau` + `tiep:true` ⇒ mở lại **đúng nút đang
  học**, không về nút 0.

## Bằng chứng concept chạy nằm ở `log/phien-*.txt`

Dòng cần soi:

```
TRA_LOI | n02 | dung | audio SINH SẴN | TỔNG 341 ms | «…»
```

`audio SINH SẴN` = trúng nhánh đã đoán. `đường đầy đủ` = trượt, phải gọi LLM + TTS.
`TỔNG` tính từ lúc **kết lượt** (VAD báo lặng, thả nút, hoặc server tự kết sớm).

Các bước log, theo thứ tự thường gặp:

| bước | nghĩa |
|---|---|
| `BAT_DAU` | mở phiên; in luôn 4 model đang dùng — kiểm cấu hình thật ở đây, đừng đọc `models.py` rồi đoán |
| `NUT` | vào một nút bài học: id, tình huống, câu mục tiêu |
| `SUY_DOAN` | ba dòng cho mỗi nút: bắt đầu sinh → `LLM xong … ms` (kèm 4 nhánh cắt ngắn) → `SẴN SÀNG sau … ms \| 4 audio nằm chờ` |
| `TTS` / `TTS_CACHE` | tổng hợp giọng thật (có ms và KB) / lấy từ `cache/` (0 ms, 0 đồng) |
| `NGHE` | mở kênh Gemini Live, hoặc kênh đóng |
| `STT_TAM` | chữ TẠM về trong lúc còn đang nói, mỗi ~500 ms |
| `KHOP_TAM` | chữ TẠM đã khớp câu mục tiêu → server **tự kết lượt**, gửi `nghe_xong`; lượt này `TỔNG 0 ms` |
| `STT` | chữ cuối của lượt: `sau thả nút … ms` + cách chốt (`chữ cuối` / `khớp chữ tạm` / hết giờ chờ) |
| `PHAN_LOAI` | nhãn + cách (`khop_chuoi(0.97)` = 0 ms, `llm` = có ms) |
| `CHO` | người học trả lời nhanh hơn cả bộ suy đoán — phải đợi task sinh nhánh xong |
| `DU_PHONG` | nhánh `khac`, **hai dòng**: `LLM … ms \| câu đầu sẵn sau … ms \| N câu` rồi `gửi hết sau … ms` |
| `TRA_LOI` | dòng kết của một lượt (xem trên) |
| `BOT_XONG` | trình duyệt báo phát xong → bắt đầu đếm im lặng |
| `NGAT` | bé bấm ngắt lời bot, kèm giây bot đọc tới |
| `NHAC` | im 10 s → nhắc |
| `TAM_NGHI` | im 30 s → đóng phiên, giữ nút để mở lại |
| `KET_THUC` | hết 10 nút |
| `LOI` | phân loại trả chữ lạ, hoặc task suy đoán hỏng phải rơi về dự phòng |

## Khoá API (LỊCH SỬ — `keys.py` đã gỡ #153, máy chủ không còn khoá AI nào)

`keys.py` từng đọc theo thứ tự, nguồn trước thắng:

- **biến môi trường** `OPENAI_API_KEY` / `GOOGLE_API_KEY` / `OPENROUTER_API_KEY` — Vercel, VPS.
  (Trước 26/09 KHÔNG đọc env: lên máy không có hai file dưới là mọi lệnh LLM nhận khoá `None`.)
- `~/.voicelab-keys.env` — dùng `GOOGLE_API_KEY` (Gemini: nghe dần, phân loại, sinh nhánh).
- `~/OFFLINE_FILES/Code/IOS/VoiceDemo/VoiceLab/Resources/DefaultKeys.plist` — khoá `openai`
  và `openrouter`.

**Không in khoá ra log, ra terminal, hay vào file báo cáo.** Khoá Google đi header
`x-goog-api-key`, KHÔNG để trong URL: URL hiện trong log httpx và trong `repr()` của exception
(xem mục "Một backend, đặt trên Vercel").

## Phân loại: 6 nhãn, và cổng tất định đứng TRƯỚC LLM

`NHAN = (dung, sai, lac_de, doi_cau, nghe_lai, khac)`.

| nhãn | bot làm gì | tốn gì |
|---|---|---|
| `dung` | khen + đọc yêu cầu nút kế (audio đã sinh sẵn) | 0 |
| `sai` | sửa theo `loi_thuong_gap`; sai lần 2 dùng `sai2` | 0 |
| `lac_de` | kéo về bài | 0 |
| `doi_cau` | qua nút kế: **ghép hai MP3 đã có** (`DOI_CAU` + `mo_bai` nút kế), không TTS mới | 0 |
| `nghe_lai` | phát lại đúng câu yêu cầu của nút (`mo_bai`, đã cache từ đầu) | 0 |
| `khac` | mọi **câu hỏi / yêu cầu cụ thể** — đường đầy đủ, xem mục dưới | 1 LLM + TTS |

Prompt nói thẳng: *"hễ là câu hỏi thì là `khac`"*. `lac_de` chỉ còn là than vãn / ậm ừ /
chuyện phiếm **không hỏi gì**.

**Model phân loại là `typesafe/jev-1.13` qua OpenRouter** (22/09), không phải LLM sinh text.
Jev là model **quyết định**: `modality: text->decisions`, gọi `/v1/chat/completions` là 400,
phải `POST /api/alpha/decisions` với `{model, state, questions}`, và kết quả nằm ở khoá
**`answers`** — đọc nhầm thành `decisions` thì mọi câu trả `None` mà HTTP vẫn 200, trông y
hệt model trả lời sai hết. Đo 18 ca, 3 ca mỗi nhãn:

| model | đúng | trung vị |
|---|---|---|
| `typesafe/jev-1.13` | **18/18** | **538 ms** |
| `gemini-3.1-flash-lite` (nay là đường lui) | 15/18 | 876 ms |

Jev trả kèm `confidence`, đã ghi vào log. **Tin cậy thấp là tín hiệu thật**: ca «Nói lại giùm
tôi» chỉ 0,31–0,49 và **dao động giữa `nghe_lai` và `khac` giữa các lần gọi** — flash-lite
cũng sai đúng ca đó, nên leo thang không cứu được. Hậu quả nhẹ (đi đường đầy đủ, bot vẫn đọc
lại câu mẫu). Muốn chắc thì thêm ví dụ vào `TIEU_CHI`, và nhớ **sửa cả `prompt_phan_loai`** —
hai đường phải cùng luật, không thì chỉ lộ ra khi đường lui được dùng.

Hai cổng tất định chạy trước khi tốn một lệnh LLM nào:

- **khớp chuỗi ≥ 0,93** (`difflib`, đã chuẩn hoá) → `dung`, 0 ms, 0 đồng. Dùng cả trên chữ
  TẠM ⇒ đó là chỗ `KHOP_TAM` sinh ra.
- **chữ không có ký tự Latin** → `lac_de`. STT từng trả «तुम हटवा» cho một tiếng ồn, và LLM
  đem chấm ra `sai` oan — người học không nói gì mà bị mắng.

**Prompt chấm NGHIÊM**: đây là bài luyện nói đúng mẫu, không phải bài hiểu nghĩa — cùng
nghĩa nhưng khác từ khoá (`vacation` → `travel`, `three` → `one`) là **sai**. Muốn nới cho
một câu cụ thể thì **thêm vào `chap_nhan` trong `giaotrinh.json`**, đừng đi sửa prompt: sửa
prompt là nới cho cả 10 nút cùng lúc mà không ai thấy.

## Đường `khac`: không ai phải chờ LLM

Trước đây `khac` mất 7,3 s tới lúc bot bắt đầu nói. Nay **0,8 s**, bằng bốn việc cộng lại:

1. **Câu đệm** `"Để mình xem nào."` nằm sẵn trong `cache/` → phát NGAY khi biết là `khac`.
2. **Đoán trước song song**: ngay khi chữ về mà không khớp chuỗi, `luot()` bắn luôn một lệnh
   `DU_PHONG_MODEL` (`gemini-3.5-flash-lite`) **cùng lúc** với lệnh phân loại. Ra `khac` thì
   câu trả lời đã có sẵn (`DU_PHONG … LLM 184 ms`); ra nhãn khác thì `som.cancel()` — tốn
   thêm ~0,0001 $ một lượt, đổi lấy ~1 s.
3. **TTS mọi câu song song**: tách câu, gộp mẩu dưới 15 ký tự, rồi `create_task` hết một
   lượt; `du_phong()` là async generator **yield theo đúng thứ tự** nên câu 3 xong trước
   vẫn phải đợi câu 1.
4. **Client có hàng đợi phát**: `bot` (câu đệm) → nhiều `bot_them` → `bot_het`. Mic chỉ mở
   sau `bot_het`; hết đoạn mà chưa có `bot_het` thì **chờ** (`CHO_THEM_MS` 20 s là lưới an
   toàn), vẫn giữ nguyên trạng thái bot đang nói.

Đo: bot bắt đầu nói **0,8 s**, nói hết **2,9 s**.

## Số đo 05/09/2026 (bench/KET-QUA.md + `log/`)

| việc | số |
|---|---|
| câu **đúng** ra tiếng | **0–0,5 s** (0 ms khi `KHOP_TAM`; 0,34–0,51 s khi phải chờ chữ cuối) |
| — trước khi có nghe dần | 1,8–2,3 s |
| nhánh **sai / lạc đề / đổi câu** | ~1 s (phân loại LLM ~0,87–0,98 s) |
| nhánh **`khac`** | bắt đầu nói ~**0,8 s**, nói hết ~2,9 s (trước: 7,3 s) |
| chi phí một **phiên 12 lượt** | ≈ **$0,063** (~1.650 đ), TTS ~**66%** |

`TỔNG 0 ms` trong log không phải lỗi đo: chữ tạm đã khớp câu mục tiêu **trước khi người học
kịp im**, nên server kết lượt ngay và audio đã nằm sẵn. Đã chạy thật:
`KHOP_TAM | n04 | «I have a reservation.» | kết lượt sớm` → `TRA_LOI … TỔNG 0 ms`.

**TTS vẫn là chỗ tốn nhất (~66%)**, nên tối ưu giá ở chặng phân loại hay sinh nhánh là tối
ưu vào chỗ không đáng. Đòn duy nhất có ý nghĩa là **cache theo hash chữ** — đã có, ở
`cache/` (`sha1(text)[:16].mp3`); câu `sai` và `lac_de` lặp lại rất nhiều giữa các nút và
giữa các buổi. (Tỉ lệ TTS tụt từ ~90% xuống ~66% chính vì cache đã ấm.)

## Cạm bẫy đã cắn thật

- **Chữ cuối của lượt đã kết sớm (`KHOP_TAM`) dồn sang lượt kế (#96).** `ket_thuc` trả ngay khi
  chữ tạm khớp, nhưng Live còn nợ chữ cuối của CHÍNH câu đó (~320 ms sau `audioStreamEnd`); nó
  về sau, rơi vào bộ đệm của lượt mới ⇒ "I am six. red". `_moi_luot()` reset bộ đệm là chưa đủ vì
  chữ cũ có thể về SAU khi lượt mới mở. Sửa: `cu_den` (hạn 4 s, nằm ngoài `_moi_luot`) đặt khi
  kết lượt mà chữ cuối chưa về (KHOP_TAM, hết 1,5 s chờ, `huy`); trong hạn, chữ tạm/cuối tới bị
  vứt + log "bỏ chữ ... của lượt đã kết", chữ cuối đầu tiên tắt cờ. Đừng bỏ chờ 1,5 s hay 0 ms KHOP_TAM.
- **"Có audio tới" KHÔNG phải "có người nói".** VAD trình duyệt kích nhầm mỗi 20–40 s trong
  phòng im (ở `VAO_SAN` 0.01). Server ban đầu xoá bộ đếm im lặng mỗi khi có khối audio ⇒
  mốc 10 s **không bao giờ tới**, bong bóng "…" treo mãi, trông y hệt "đang nghe". Sửa: chỉ
  `thoi_canh()` khi **Gemini Live báo `ACTIVITY_START`** (callback `on_tieng` trong
  `nghe.py`); nhánh binary trong `server.xu_ly` cố ý **không** đụng bộ đếm.
- **Câu ngắn 2–3 chữ từng "không nghe được gì".** Mẩu chữ tạm ĐẦU của Live mất **1,3–2,3 s**;
  người nói câu ngắn thì đã ngừng trước đó, server thấy `tam` rỗng nên kết ngay và chữ về
  sau bị vứt. Sửa (`nghe.ket_thuc`): có `co_tieng` (ACTIVITY_START) mà chưa có đoạn cuối nào
  thì **chờ chữ cuối tới 1,5 s**. Đừng tin "chưa có chữ" = "không nói".
- **`bot_xong` sau câu NHẮC dựng lại bộ đếm ⇒ nhắc mãi mãi.** `_canh` là **một** task
  nhắc→tạm-nghỉ; `bot_xong` huỷ rồi tạo task mới, mà chính câu nhắc cũng phát xong và cũng
  báo `bot_xong`. Nay chặn hai lớp: server bỏ qua `bot_xong` khi `_canh` đang chạy, và client
  không gửi `bot_xong` sau nhánh `nhac`/`tam_nghi`.
- **Race lúc tạm nghỉ ⇒ mở lại từ nút 0.** `bat_dau tiep` tới đúng lúc TTS câu tạm nghỉ đang
  chạy thì `_canh` bị `cancel()` **trước khi** kịp ghi `nut_cu`. Sửa: ghi `self.nut_cu`
  **TRƯỚC mọi `await`** trong `_canh`. Luật chung: state cần sống sót qua huỷ task thì phải
  ghi trước điểm await đầu tiên.
- **`pkill -f` theo đường tuyệt đối không trúng process chạy bằng đường tương đối** — kill
  theo cổng (xem mục "Chạy và dừng"). Đã làm cả một vòng test chạy trên server CŨ.
- **Chrome headless KHÔNG phát được audio ⇒ không nghiệm thu được đường giọng nói.** `au.play()`
  bị reject → `ended` không bắn → client kẹt ở `micTT === "bot"` → **mic không bao giờ mở**,
  và màn hình trông y hệt "bot đang nói" mãi. `--autoplay-policy=no-user-gesture-required`,
  `--mute-audio`, bỏ `--headless` đều KHÔNG cứu được (đã thử cả ba). Muốn kiểm đường giọng
  nói thì **bỏ trình duyệt đi**: đẩy thẳng PCM16 16 kHz vào `/ws` theo từng khối ~85 ms
  đúng nhịp thời gian thật, rồi `het_noi` — đó mới là thứ trình duyệt vẫn làm.
- **Bộ đo trả lời TỨC THÌ đo ra số tệ hơn người thật.** Script gửi câu trả lời ngay sau khi
  bot mở bài thì `suy_doan` (LLM + 4 TTS, ~5 s khi cache lạnh) chưa xong ⇒ log ghi `CHO …
  đợi thêm 2798 ms` và TỔNG vọt lên 3 s. Người thật nghe bot đọc ~17 s rồi mới nói, lúc đó
  nhánh đã nằm sẵn: đo lại với nhịp thật ra **0–3 ms**. Thấy TỔNG cao thì soi `CHO` trước
  khi kết luận đường nóng chậm.
- **`Page.captureScreenshot` của CDP treo bất chợt ở headless** — lúc được lúc không, cả khi
  đã `fromSurface=False` hay bỏ `--disable-gpu`. Đừng để việc chụp ảnh chặn cả bài nghiệm
  thu: bọc timeout, hỏng thì bỏ qua và chạy tiếp.
- **Stream SSE của Gemini không về dần thật.** `streamGenerateContent?alt=sse` đo được: chữ
  đầu **908 ms**, xong **999 ms** — tức 91 ms chênh, không đáng gọi là stream. Đừng tốn công
  stream LLM ở đây; đòn thật là **câu đệm + TTS song song từng câu**.
- **Nối byte hai file MP3 của OpenAI thì phát được** — không có khung ID3 chen giữa, thời
  lượng cộng đúng, `ffmpeg` decode sạch. Nhờ vậy nhánh `doi_cau` ghép `DOI_CAU` + `mo_bai`
  của nút kế mà **không gọi TTS lần nào**. (Chỉ đúng với MP3 CBR cùng cấu hình từ cùng một
  API; đừng suy rộng ra định dạng khác.)
- **`gemini-3.5-transcribe-live` (Gemini Live, `BidiGenerateContent`) là model DUY NHẤT trả
  chữ DẦN trong lúc còn nói.** Đo cả OpenAI Realtime transcription: nó chỉ xử lý sau
  `commit`, mọi delta về **cùng một cụm** ở ~1,0 s sau khi thả nút, hoàn tất ~1,3 s — tức
  vẫn là "gửi xong rồi chờ", chỉ khoác tên realtime. Tên API không bảo đảm hành vi; phải đo.
- **`thinkingBudget: 0` bị 400 trên dòng Gemini 3.x** — phải dùng `thinkingLevel`. Và
  `gemini-3.8-flash` **chỉ nhận `low`** (`minimal` → 400 `Thinking level MINIMAL is not
  supported`). Nặng hơn: **token nghĩ ĂN CHUNG `maxOutputTokens`**, nên cấp thiếu thì nội
  dung về **RỖNG** với `finishReason: MAX_TOKENS` — không phải lỗi, trông y hệt "model
  hỏng". Cùng bệnh ở họ `gpt-5` với `max_completion_tokens`. Cấp ≥512.
- **`max_tokens` nhỏ cắt `"lac_de"` thành `"lac"`** → không khớp nhãn nào → **mọi thứ rơi
  về `khac`**, tức đi đường đầy đủ: an toàn nên không ai thấy lỗi, chỉ thấy chậm.
  Nay `phan_loai` so **3 chữ đầu** (`dun`/`sai`/`lac`/`doi`/`ngh`/`kha`) và ghi `LOI` khi
  gặp chữ lạ.
- **Dòng Gemini 2.5 trả 404 `"no longer available"` dù `GET /models` vẫn liệt kê nó.**
  Danh sách model không phải bằng chứng gọi được.
- **Gọi thẳng Google NHANH HƠN OpenRouter ở bài đo này** — cùng model, đo liền nhau:
  `gemini-3.5-flash-lite` 975 ms thẳng so với 1310 ms qua OpenRouter;
  `gemini-3.8-flash` 1505 ms so với 2843 ms. **Ngược với chú thích trong `cascade.py` của
  VoiceDemo** — đừng trích lại kết luận cũ đó cho dự án này. (OpenRouter còn từ chối
  `"reasoning": {"enabled": false}` với cả hai model Gemini 3.x.)
- **TTS Gemini 6,4–6,9 s và không stream** (`generateContent` trả cả khối PCM base64 một
  lần, TTFB = tổng) → **loại khỏi concept này**: cần 3–4 câu xong trong lúc bot đọc câu yêu
  cầu (~3 s), mà chạy song song vẫn 6,4 s. OpenAI song song thì ~2,2 s, vừa.
- **Họ `gpt-5` nano phân loại 7/12** — hỏng đúng một kiểu: **coi cách nói tương đương là
  `sai`** ("Can I have a table for two" → `sai`). Với concept này đó là lỗi tệ nhất có thể:
  người học nói đúng mà bot mắng.
- **Cột WER "giọng Việt đọc Anh" trong `bench/` dựng bằng `say -v Linh` là bài TRA TẤN,
  không phải ảnh người học thật.** Nó đọc chữ tiếng Anh bằng bộ âm vị tiếng Việt, ra thứ
  không người Việt nào phát âm (`"a window seat, please"` → `"a Windows 7, please"`). Dùng
  để **xếp hạng tương đối** giữa các model thì được; lấy ước lượng WER thực địa thì sai
  nặng theo hướng bi quan. Muốn số thật phải thu giọng người Việt thật.

## Giới hạn đã biết của concept

- **Nhánh `sai` được sinh TRƯỚC khi biết người học sai chỗ nào.** Nó dựa vào
  `loi_thuong_gap` khai trong `giaotrinh.json`, nên lời sửa là "lỗi thường gặp ở câu này",
  không phải lỗi thật vừa xảy ra. Đây là cái giá phải trả để có 0–0,5 s, và nó chấp nhận
  được với người mới học — nhưng đừng quảng cáo là "sửa lỗi cá nhân hoá". (Muốn lời sửa
  đúng lỗi thật thì đó chính là đường `khac`: hỏi "tôi nói sai chỗ nào" là được đáp riêng.)
- **Ranh giới `lac_de` / `khac` mọi model đều trượt vài ca.** Nay đã đỡ hơn nhờ luật "hễ là
  câu hỏi thì là `khac`", nhưng vẫn còn. Hậu quả **nhẹ**: bot trả lời bằng câu sinh sẵn kéo
  về bài thay vì đáp đúng câu hỏi — người học nghe vẫn hợp lý. Muốn siết thì siết bằng ví dụ
  trong prompt, đừng đổi model.
- **VAD năng lượng không phân biệt được người học với TV hàng xóm.** Nó chỉ đo mức, và ngưỡng
  đang đặt cho phòng yên. Phòng ồn thì phải đo lại `VAO_SAN`, đừng chỉnh mò.

## Ý tưởng đã bàn với Thanh cho đường nóng giọng nói — đã đo 22/09 (`bench/KET-QUA.md`)

1. **Gộp STT + phân loại thành MỘT lệnh LLM nghe thẳng audio: KHÔNG LÀM.** 1760 ms so với 803 ms
   đường hiện tại — đường hiện tại đã nhận dạng gần hết audio *trong lúc còn nói*, nên cái tiết kiệm
   nhỏ hơn cái mất, và nó xoá luôn `KHOP_TAM`.
2. **Chạy đua nhiều đường** — mới làm một phần: hedge phân loại (Jev chưa về sau 900 ms thì bắn thêm
   flash-lite song song) và đoán trước `DU_PHONG_MODEL` song song với phân loại.
3. **STT nhỏ chạy local: ĐÁNG LÀM, CHƯA LÀM.** `whisper-small.en-mlx` 122 ms cho 1,7 s audio (0,07×),
   chạy lại được mỗi ~500 ms trên buffer tích luỹ ⇒ giữ được chữ tạm và `KHOP_TAM`. Cần `mlx-whisper`
   trên Python 3.12. ⚠ Mẫu đo là giọng `say -v Samantha` — phải đo WER giọng người Việt thật trước.

## Xếp loại (03/10/2026, nhánh `xep-loai`, #99 #100)

- **#99 treo khi bé trả lời sai**: `server.py` dựng `Phien.__new__` (bỏ `__init__`) để chấm bằng "chính bộ chấm của buổi học";
  từ #63/#64 `phan_loai` đọc `self.xh`, nên mọi câu KHÔNG khớp chuỗi (kể cả «con không biết») là AttributeError và server im.
  Câu đúng không văng nên test cũ (chỉ gọi thuật toán, không qua server) không bắt được. Nay `Phien.de_cham(nut, ca_tinh, log, hv)`
  đi qua `__init__` thật (không log BAT_DAU); **đừng dựng `Phien` bằng `__new__`** — thêm một thuộc tính vào `phan_loai` là vỡ ở đó.
  Test `test_xep_loai_ws.py` đi qua WebSocket (`/ws`) như client. Test WebSocket cần gỡ khoá kiến thức do `seed()` nạp (nút không có `bot`).
- **#100 thang theo đối tượng**: `xep_loai.thang_cho(hv)` = chỉ bài LUYỆN NÓI (loại `kieu == kien_thuc`), tách bé/người lớn bằng
  đúng `engine.ca_tinh_tu_sp(sp)["tre_em"]` (#64, không luật thứ hai). Chọn theo học viên: bài học GẦN NHẤT (`sua_luc` trong tiến độ)
  là bài bé ⇒ thang bé; chưa học thì bài được cấp quyền đích danh (cuối danh sách); không dấu vết ⇒ người lớn. `ds_hoc` có thêm
  `xep_loai` (bool: thang ≥ 2 bậc) và trang chỉ hiện thẻ «Chưa biết bắt đầu từ đâu?» khi khác `false`. Tiến độ đọc từng bài một
  (`doc_td`), không quét cả kho. Bẫy: `sua_luc` chỉ chính xác tới giây, hai bài học trong cùng một giây thì không phân định.
  Bài bé mới phải khai `doi_tuong` (tuổi ≤ 12) hoặc ROLE/TONE trẻ em, và `bac` (EN-BE ghi `bac: 0`), nếu không nó rơi vào thang người lớn.
- **#103 lịch sử buổi sống qua `tiep`/`noi_lai`**: `Phien.lich_su` trước đây rỗng mỗi lần dựng phiên, nên Vercel cắt WebSocket mỗi 300 s là rubric `cham_buoi`, `luat.trang_thai` và AL-B01 chỉ thấy các lượt SAU lần nối lại («5/5 lượt từ n04 đến n08» sau bài 8 nút). Nay `bat_dau` KHÔNG `tiep` (và không `on`) gọi `kho.mo_buoi` ghi `buoi_tu` (= số lượt đã lưu, chỉ số chứ không phải thời điểm vì `luc` chỉ chính xác tới giây) + `buoi_luc` vào tiến độ; `tiep` (kể cả `noi_lai`, vốn gửi `tiep=true`) dựng `Phien(nap_lai=True)` → `kho.lich_su_buoi` nạp lại các lượt từ `buoi_tu`, cùng `ban`, bỏ `on_tap`, đúng thứ tự. Một lần lúc dựng phiên, không đụng đường nóng. Tiến độ cũ không có `buoi_tu` ⇒ không nạp gì (như trước). Buổi ôn không nạp và không mở buổi. Test: `test_engine.py` (`GT8`, `_p8` mô phỏng đúng thứ tự gọi của server).
- **#117 «con không biết» ở điểm kiểm khoá kiến thức**: `la_can_giup` (và `CAN_GIUP`, `_khong_dau`) chuyển sang `can_giup.py`, `engine` import lại nên bài nói giữ nguyên. `cham_kt.la_bi(dk, noi, tra)` chỉ true khi `hieu()` KHÔNG đọc được đáp án (nên «a» vẫn là lựa chọn A, «không biết, chắc 5» vẫn là 5; `dien_cho_trong` thì khi chữ không khớp đáp án nào). `check_answer` trả `ket_qua="can_giup"` + `huong_dan` (không lỗi, không lộ đáp án); rác số vẫn là lỗi «không đọc được số». `save_progress` → `dao_dien.ap_nop(can_giup=True)`: tính là chưa đạt (`sai_lien`/`nop` tăng, đổi phương pháp sau 2 lần liền, Leitner như sai) nhưng `luot.nhan="can_giup"`, và `so_lieu_kt` bỏ nó khỏi `nop`/`dung`/lần đầu (chỉ đếm `can_giup` riêng). Thêm nhãn lượt mới phải xét mọi nơi đọc `luot.nhan`.

## Góp ý Khang 10/10 (#156) — gói giáo trình "ăn liền", điều hướng, đúc kết, không hỏi tên

- **Không hỏi tên**: AI hỏi họ tên vì `start_lesson` chỉ trả xưng hô. Nay `start_lesson`/`open_course` trả `hoc_vien` (tên tài khoản;
  học thử = tên giáo viên, qua `mcp_hoc._ten_that`), `loi_day.mo_buoi(ten=…)` chào bằng tên (con: `ten_goi` = đúng tên hiển thị, bỏ «(…)» (#284); phụ huynh / giáo viên học thử: `ten_cuoi`), HUONG_DAN cấm hỏi tên.
- **Gói `goi_prompt`** (`goi_prompt.py`): file .docx/.txt có `=== MASTER PROMPT … ===` + mục «Ngày N ·» (cả Day/Tag/Buổi/Bài/Lesson) + mục ★/Review Day
  → `goi/<ma>/master.json` + `goi/<ma>/<n>.json`, GIỮ NGUYÊN VĂN. Server không dạy, chỉ nhớ ngày (`td["goi"]`) + thẻ tổng kết (7 thẻ cuối gửi lại AI).
  Tool `finish_day(passed, card, reflection)` — PASSED mới sang ngày kế (chỉ khi ngày vừa xong là ngày hiện tại). Nạp: form /giao-vien
  (`/giao-vien/nap-goi`, quyền soan; xuat_ban thì xuất bản luôn) hoặc `scripts/nap_goi.py`. Tool soạn khoá (save_course/save_node/review…)
  và tool chấm (check_answer, get_step, start_review…) từ chối gói (`_ngu_canh(cho_goi=False)` mặc định). Mẫu: Deutsch 350 ngày của anh Lực = 350 ngày + 5 Review Day, 0 cảnh báo.
- **Điều hướng**: `open_course(lesson)` (khớp cả `tu_khoa`, vd "German") trả `dang_o` + đúng 3 lựa chọn Ôn lại / Học lại từ đầu / Học tiếp
  → `start_lesson(mode=on_lai|tu_dau|tiep, day, extra)`. `kho.hoc_lai_tu_dau` đặt lại mà giữ lịch sử (kt → kt_cu) + xoá con trỏ.
- **Đúc kết**: CACH_DAY luật 9 / CACH_DAY_KT 8b / CACH_DAY_GOI — hỏi «Hôm nay … đã học được gì?» trước khi chốt; lưu ở
  `submit_session_review(reflection)` / `finish_day(reflection)`. Gói có thể đặt câu riêng (`goi.cau_dut_ket`).
- **Một tài khoản nhiều hồ sơ (mục 5)**: hồ sơ = học viên đầy đủ có `chu` (không mã riêng), chủ giữ `ho_so` + `ho_so_dang`
  (`kho.ds_ho_so/them_ho_so/tim_ho_so/chon_ho_so/ho_so_dang`). Token/cookie vẫn mang ID CHỦ (kiểm dấu theo chủ); `mcp_hoc._nguoi`
  và `trang_chon_khoa._nguoi_hv` đổi sang hồ sơ đang học SAU khi kiểm → mọi thứ khoá theo hv tự tách. Quyền: hồ sơ dùng chung quyền
  của chủ (`co_quyen`). Tool `list_learners` / `switch_learner` / `add_learner`; `start_lesson(learner)` đổi hẳn, `open_course(learner)`
  chỉ xem (ghi `xem` vào dict NGUOI của chính request — tool DOC không được đổi trạng thái). Nhiều hồ sơ thì MỌI kết quả tool học viên
  mở đầu «[Hồ sơ đang học: …]» (`_NHAN_HO_SO`, đặt ở `_nguoi`, `_chu` gắn) — Haiku từng trả tiến độ của Bin khi hỏi «Na học tới
  đâu?» vì chỉ `who_am_i` có nhắc. Web /chon-khoa có mục «Ai đang học?» + «Thêm người học». Giới hạn: hồ sơ đang học là MỘT cho cả
  tài khoản (hai bé học cùng lúc hai cuộc trò chuyện thì đổi bên này là đổi bên kia).
- **Dừng giữa chừng ở gói** (Haiku 13/10: bé nói «mệt rồi, nghỉ nhé» là chào luôn, không finish_day → mất buổi): CACH_DAY_GOI 4b +
  câu trong tóm tắt start_lesson — muốn nghỉ thì hỏi đúc kết rồi finish_day TRƯỚC khi chào, đứng trên prompt tác giả.
- **#157 buổi ôn tập phụ không đẩy ngày**: `start_lesson(extra=N)` trả `goi.ngay` = ngày ĐANG HỌC nên `finish_day(day=goi.ngay, passed)`
  của buổi Review Day từng nhảy sang ngày kế. Nay `finish_day(extra=N)` (tuỳ chọn) và, cho AI chưa Refresh tools, `start_lesson(extra)`
  ghi dấu `td["goi"]["phu_dang"]` {extra, ngay, t} (hạn 12 giờ, buổi thường bỏ dấu) — `finish_day` không `extra` mà dấu khớp ngày thì
  vẫn là buổi phụ. Thẻ buổi phụ mang `phu`, không tính là «ngày đã qua» (Ôn lại). Học trong app gọi `ghi_ket_qua(extra=0)`: chắc chắn
  buổi thường, không đụng dấu. Refresh tools + plugin 1.7.1: mục «Việc chờ» ở `chatgpt/README.md`.
- Nút `chao` của khuôn buổi chào bằng tên (`khuon_buoi.dung_buoi(ten=…)`), không chỉ `mo_buoi`.

## Khoá đang chọn đồng bộ web ↔ chat (17/10/2026, sheet kiểm thử Khang)

Khang: *"Chọn khóa trên /khoa-hoc và chọn khóa qua câu lệnh AiiRob chưa đồng bộ"* (TC13 + ghi chú TC08). Gốc: học viên nói
tên khoá trong chat → AI gọi `start_lesson(lesson=…)` (hướng dẫn cũ bảo vậy), tool mở đúng khoá nhưng KHÔNG ghi `khoa_chon`
→ /chon-khoa vẫn hiện khoá cũ, `open_course()`/`start_lesson()` không tham số đi khoá cũ; `show_progress` thì nói khoá học gần
nhất (`dang[0]`), không phải khoá đang chọn.
- `start_lesson` có `lesson` (không phải học thử GV) ⇒ `kho.ghi_khoa_chon` — cùng bản ghi với `select_course` và /chon-khoa.
  `open_course` vẫn CHỈ ĐỌC (xem khoá khác không đổi lựa chọn). `show_progress` nói «Khoá đang chọn: …».
- Hướng dẫn từng có HAI luật đá nhau: «nói tên khoá → start_lesson» và «ĐIỀU HƯỚNG → open_course + 3 lựa chọn» — AI chọn
  luật đầu nên vào thẳng bài (TC05 Fail). Nay mọi chỗ (HUONG_DAN, `list_lessons`, `goi_y.CHON_KHOA`, SKILL.md) chỉ về
  `open_course`; `start_lesson` mô tả rõ «chỉ gọi sau khi học viên chọn, hoặc họ nói rõ học tiếp».
- `add_learner(name="Na, Bin")` tạo nhiều hồ sơ một lần (`tach_ten`: phẩy, «và», &…); so trùng theo `ten_goi` (bỏ danh xưng
  «bé/con/anh/chị…», bỏ dấu) — «Na» không tạo thêm khi đã có «bé Na». `select_course(lesson, learner=…)` gán khoá cho
  hồ sơ khác mà KHÔNG đổi người đang học.
- Đúc kết: HUONG_DAN + SKILL.md cấm liệt kê hộ từ/câu đã học trước khi học viên tự trả lời (TC10).
- Test: `test_dong_bo_khoa.py`. Plugin **1.5.1** (SKILL.md `hoc-theo-khoa` đổi) — phải upload tay + Refresh tools như mọi lần.

## Đơn vị NGÀY thay «nút» + trang /huong-dan onboard 4 vai (17/10/2026 tối, góp ý Khang)

Khang: *"bỏ khái niệm nút, đổi thành khái niệm ngày"* + *"onboard cho từng role … một trang web các bước hướng dẫn kết nối | 1 chat bot để hỗ trợ"*.
- **«Nút» chỉ còn là tên trong code/dữ liệu** (`giaotrinh.nut`, `nut_i` giữ nguyên). Ra người dùng đếm theo NGÀY: `ngay_hoc.ngay_cua(sp, td, gt)`
  → (ngày, tổng) — gói giáo trình: ngày; luyện nói: một ngày = một buổi (`khuon_buoi.chia_buoi`); kiến thức: mỗi phần một ngày.
  `KhoaTd.ngay/so_ngay`, `kho.ds_td` + `ds_san_pham.so_ngay`, `so_lieu_kt.tien_do_lop`, `open_course.dang_o` = «ngày N/M». /admin: soạn
  kiến thức gọi là «ngày học», luyện nói gọi từng mục là «câu»; tiến độ «ngày N/M» (`ngayTdH`, `soNgayH`). `HUONG_DAN` cấm AI nói «nút».
  Test `test_admin_va_widget_het_chu_nut` chặn chữ «nút» quay lại /admin (trừ nghĩa cái nút bấm và comment).
- **`/huong-dan`** (`trang_huong_dan.py`, `/bat-dau` chuyển về đây): tab Học viên · Cha mẹ · Giáo viên · Quản trị, các bước có ô «Đã xong»
  (localStorage) + nút Chép địa chỉ `/mcp`, `/mcp-soan`. «Cần giúp?» là hỏi-đáp SOẠN SẴN (`HOI_DAP`, khớp NGUYÊN TỪ không dấu, chạy trong
  trình duyệt, không fetch — máy chủ không gọi AI); không khớp → hỏi AiiRob trong ChatGPT / hotline. `tra_loi()` là bản Python để test.
  /giao-vien có khung **Bắt đầu** (`trang_phu._bat_dau`) tự đánh dấu theo dữ liệu thật (quyền, khoá nháp, thẩm định, gửi duyệt, lớp).
- Sửa kèm: `/chon-khoa` vòng lặp khoá đè biến `dang` (hồ sơ đang học) → nhà nhiều bé không thấy dấu «ĐANG HỌC» từ #158.

## Onboard BẮT BUỘC mọi vai (Thanh 17/10 22:2x) — `trang_onboard.py`

Lần đầu vào web là bị dẫn vào chuỗi màn, **mỗi màn một bước**, xong mới vào trang chính. Trạng thái lưu theo
người (`kho.doc_ob/sua_ob`, khoá `hv:<chủ tài khoản>` · `gv:<id>` · `admin`), không theo trình duyệt.
- Học viên `/chon-khoa/bat-dau`: ai học (mình/con) → chọn trợ lý AI (ChatGPT, Claude) → từng màn nối → chờ máy chủ
  xác nhận → (cha mẹ: thêm bé) → chọn khoá → xong. Giáo viên `/giao-vien/bat-dau`: chọn AI (thêm Claude Code, Codex,
  OpenClaw, Công cụ khác) → nối → xác nhận → khoá nháp đầu tiên (sp có `tac_gia` = mình; không có quyền soạn thì bỏ) → xong.
  Quản trị `/admin/bat-dau`: tài khoản giáo viên đầu tiên → học viên đầu tiên → gửi đường vào.
- **«Đã kết nối» do máy chủ ghi**: `server.McpApp` gọi `kho.ghi_ket_noi(oauth.khoa_ob(nguoi), oauth.ten_client(nguoi))`
  ở mỗi lượt MCP có token hợp lệ (mỗi phút tối đa một lần/tiến trình). Tên công cụ đi trong token (`cn`, từ
  `client_name` lúc DCR/CIMD). Màn chờ hỏi `…/bat-dau/kiem` mỗi 3 giây.
- Kết nối lại / đổi công cụ: `…/bat-dau?lai=1` — đặt `moc`, chỉ lượt MCP SAU mốc mới tính; đang `lai` vẫn dùng web được.
- OAuth mở cho Claude: callback `https://claude.ai|claude.com/api/mcp/auth_callback`, CIMD host `claude.ai`/`claude.com`
  (Claude Code dùng CIMD `https://claude.ai/oauth/claude-code-client-metadata`), loopback khớp **bỏ qua cổng**
  (`oauth.khop_redirect`, RFC 8252). Học viên vẫn bị chặn ở client loopback (`_cap_code`).
- Test cũ chạy với `ONBOARD=0` (fixture `ung_dung`); test cổng ở `test_onboard.py`.

## Vai Phụ huynh + bỏ mã học viên (Thanh 18/10 15:5x: «1 phụ huynh 2 ok 3 ko 4 có 5 bỏ hẳn»)

Đề xuất: vault `AiiLab/AiiRob - đề xuất làm rõ vai (18-10).md`.
- **Loại tài khoản** `hoc_vien | phu_huynh | giao_vien` (`kho.VAI`). Cờ thật nằm trên bản ghi học viên chủ: `hv.phu_huynh`
  (`kho.la_phu_huynh`; chưa có cờ mà có `ho_so` ⇒ phụ huynh). `tk.vai` đồng bộ qua `dat_phu_huynh`. Đổi loại KHÔNG đổi ID/mật
  khẩu ⇒ token ChatGPT đang có không bị đá. `seed()` chạy `chuyen_phu_huynh()` một lần (cờ `_chuyen_phu_huynh.json`): tài khoản
  có con, hoặc onboard cũ chọn «cho con học» → phụ huynh. `them_ho_so` tự đánh dấu chủ là phụ huynh.
- **Phụ huynh không học**: `ds_ho_so(phụ huynh)` = chỉ các con; `ho_so_dang` mặc định bé đầu; `mcp_hoc._nguoi()` chặn mọi tool học
  bằng `LOI_PHU_HUYNH` khi phụ huynh chưa có bé (chỉ list/add/switch learner, who_am_i qua `cho_phu_huynh=True`). Học viên KHÔNG
  `add_learner` được (quản trị đổi loại ở /admin → Tài khoản).
- **Web**: `/dang-nhap` «Bạn là…» 3 thẻ; `/chon-khoa` học viên (không còn hồ sơ); `/phu-huynh` (`trang_phu_huynh.py`) mọi con
  một màn — KHÔNG gọi `chon_ho_so` (lỗi cũ: xem Bin trên web đổi người đang học trong ChatGPT); onboard phụ huynh
  `/phu-huynh/bat-dau`. Nhầm cửa mà mật khẩu đúng ⇒ chuyển sang trang đúng vai `?nham=1` (`trang_chon_khoa.dang_nhap_post`,
  `/giao-vien` POST).
- **Giáo viên thấy con**: `kho.gan_lop(hv, [lớp])` (admin ws `hv_gan_lop`, chip lớp ở Quyền truy cập) — không ăn chỗ, không đổi
  quyền. `hv_cua_lop` bỏ bản ghi phụ huynh.
- **Mã học viên bỏ hẳn**: không còn đăng nhập mã 8 ký tự, `/ma/kiem`, `/nho-ma`; token/cookie mã cũ vẫn kiểm (`ma_con_hieu_luc`).
  Vào lớp bằng mã lớp nay TỰ ĐẶT tên đăng nhập + mật khẩu (`kho.vao_lop(..., ten_dn, mat_khau)`, `oauth.vao_lop_tk`). Mã giáo
  viên giữ. Test: `ma_cua()` trong test_chatgpt trả TÊN ĐĂNG NHẬP (mật khẩu `MK`), `ma_ph()` tạo phụ huynh, `hv_cua()`.
- Plugin 1.5.2 (SKILL.md đổi) — phải upload tay + Refresh tools.

## Thu tiền theo tháng qua SePay (18/10/2026, nhánh `thu-tien-sepay`) — MẶC ĐỊNH TẮT

Thanh 18/10: *"làm tính năng thu tiền qua sepay cho aiirob"* → *"sepay thu dạng subscription theo tháng"*; master: gói theo
TỪNG CON, người trả luôn là phụ huynh, học viên tự học hiện có coi như ân hạn (vai Học viên sắp bỏ — PR sau). Note vault
`AiiLab/AiiRob - thu tiền SePay.md`. Mã: `thu_tien.py` (mô hình + webhook + lệnh admin `tt_*`), `trang_thanh_toan.py`
(`/thanh-toan`, `/thanh-toan/don/<MÃ>`, `/api/sepay/webhook`), tab /admin «Thu tiền». Test `test_thu_tien.py`.
- Trạng thái mỗi con: `tat` (công tắc tắt) · `mien` (quản trị miễn / lớp «trả qua lớp» / học viên tự học) · `hieu_luc` ·
  `dung_thu` (từ max(ngày tạo, ngày bật) + `dung_thu_ngay`; con có TRƯỚC ngày bật: ngày bật + `an_han_ngay`) · `het_han`.
- Hết hạn chỉ chặn tool MỞ nội dung (`start_lesson`, `start_review`, `get_step`, `render_page`, `placement_start` —
  `mcp_hoc._het_han`); tool lưu và xem tiến độ vẫn chạy để hết hạn giữa buổi không mất kết quả.
- **Không bao giờ chặn khi không có đường trả**: `dang_thu()` = công tắc bật VÀ có env (`SEPAY_SO_TK`, `SEPAY_NGAN_HANG`,
  `SEPAY_WEBHOOK_KEY`) VÀ có giá. Bật công tắc thiếu env bị từ chối; env bị gỡ sau khi bật thì tự thôi chặn.
- Webhook: `Authorization: Apikey <SEPAY_WEBHOOK_KEY>`; mỗi giao dịch ghi một lần theo `id` (`luu_tru.ghi_neu_chua` = Redis
  `SET NX` / đĩa `O_EXCL`); bản ghi kẹt «moi» quá 60 s mới xử lý lại (trẻ hơn = request song song đang làm ⇒ `trung`).
  Đọc–sửa–ghi đơn và gói nằm trong khoá `thu_tien._khoa` (`tt_khoa:don:<MÃ>`, `tt_khoa:goi:<chủ>`; SET NX 30 s, chờ 10 s rồi báo bận ⇒
  webhook lỗi, SePay gửi lại) và ĐỌC LẠI trong khoá — Codex P1 #165. Kích hoạt đơn cộng hạn một lần theo NGUỒN `don:<MÃ>` trong
  lịch sử gói (`cong_han(mot_lan=True)`); cờ `tt_kich/<MÃ>` ghi SAU khi cộng (trước đây ghi trước ⇒ chết giữa chừng là trả tiền mà không có gói). Thiếu tiền ⇒ đơn `cho_xu_ly`, chuyển bù cùng mã thì cộng dồn; đơn đã trả mà
  lại có tiền ⇒ `thua` (hoàn tay). Mã đơn `AIIROB`+6 ký tự `CHU_MA`, tìm trên chuỗi đã bỏ mọi ký tự ngoài A-Z0-9.
- Máy chủ không gọi SePay: ảnh QR là `qr.sepay.vn/img?...` trình duyệt tự tải.

## Bỏ vai Học viên — chỉ Phụ huynh + hồ sơ con (Thanh 18/10 tối, nhánh `bo-hoc-vien`)

Thanh: *«chỉ nên là tài khoản của phụ huynh … đăng ký những đứa con của họ tên gì thôi, không có cần tài khoản riêng … không
có cái vai trò học viên»* · *«phụ huynh đăng ký bằng Google, Facebook thoải mái, hoặc số điện thoại hoặc email»* · *«13 học
viên cũ … cứ xóa đi»* · *«định vị lại là cho trẻ em từ 13 tuổi trở lên, bỏ cái số 8 đi»*. Note vault
`AiiLab/AiiRob - đề xuất làm rõ vai (18-10).md` mục «Bỏ vai Học viên».
- **Vai**: `kho.VAI = (phu_huynh, giao_vien)`; `tao_tk(..., "hoc_vien")` ném lỗi. `la_phu_huynh` = mọi bản ghi chủ (không
  `chu`) TRỪ `thu-<gv>` (học thử giáo viên). Con = bản ghi `hoc_vien/<id>` có `chu`, không đăng nhập, không mã.
- **Đăng nhập/đăng ký**: khoá tài khoản là email (viết thường) / SĐT (`0xxxxxxxxx`, `kho.chuan_sdt` nhận +84, 84, dấu cách
  chấm) / tên đăng nhập cũ — `kho.loai_dinh_danh`, `chuan_ten_dn`. MỘT email/SĐT một tài khoản: tệp tài khoản ghi bằng
  `luu_tru.ghi_neu_chua` (SET NX). `kho.dang_ky_ph` + `oauth.dang_ky_tk` (trần 10 lượt/IP/giờ) dùng ở `/authorize`
  `buoc=dang_ky` (đăng ký NGAY trong luồng kết nối ChatGPT/Claude — kho ChatGPT từ chối app bắt đăng ký chỗ khác) và
  `/phu-huynh` `buoc=dang_ky`. Từ #310 EMAIL phải qua mã 6 số ở mọi đường (`oauth.dang_ky_web`, `dang_ky_email.py`); SĐT CHƯA có OTP:
  `sdt_xac_minh = False`, chỗ móc `kho.can_otp()` (env
  `AIIROB_OTP=1` khi có nhà cung cấp — chưa viết bước gửi/kiểm mã).
- **Google/Facebook** (`dang_nhap_mxh.py`): bật khi có ĐỦ cặp env `GOOGLE_CLIENT_ID/SECRET`, `FACEBOOK_APP_ID/SECRET`; thiếu
  thì nút ẩn và `/dang-nhap/<nhà>` 404. Callback `<BASE_URL>/dang-nhap/google/ve`, `/dang-nhap/facebook/ve`. `state` là JWT
  ký `BI_MAT` + băm nonce trong cookie `mxh_n` (path /dang-nhap). Liên kết `lien_ket/<nhà>-<sub>.json`; email (Google: chỉ
  khi `email_verified`) trùng tài khoản có sẵn ⇒ GỘP; không email ⇒ khoá `fb.<id>` / `gg.<sub>`, không mật khẩu. Email
  của giáo viên không bị chiếm. `tiep` chỉ nhận `/authorize?…`, `/phu-huynh…`, `/thanh-toan…` (không chuyển hướng mở);
  về `/authorize` thì màn hiện «Tiếp tục với tên …».
- **Mã lớp**: phụ huynh nhập cho TỪNG con ở thẻ con `/phu-huynh` (`buoc=lop`) → `kho.con_vao_lop`: ăn một chỗ (bộ đếm
  nguyên tử), cấp quyền khoá lớp cho CON, thêm `lop` của con; nhập lại không ăn thêm chỗ. `kho.vao_lop`/`oauth.vao_lop_tk`/
  `form_lop`/`da_vao_lop` đã gỡ.
- **Web**: `/dang-nhap` = màn phụ huynh (Google/FB nếu có, đăng nhập, «Đăng ký phụ huynh», lối nhỏ «Tôi là giáo viên»).
  `/chon-khoa`, `/chon-khoa/bat-dau` chỉ chuyển sang `/phu-huynh[/bat-dau]`; `trang_chon_khoa.py` còn `form_tk` +
  `dang_nhap_post` dùng chung. Onboard quản trị chỉ còn «giáo viên đầu tiên → gửi đường vào». /admin bỏ loại Học viên và
  nút «Đổi sang học viên/phụ huynh» (`tk_loai` gỡ).
- **Chọn con đầu buổi** (bổ sung Thanh 18/10 tối): tool `choose_learner` (apps tool, widget `widget/chon_con.html`,
  `ui://aiirob/chon-con-v1.html`). Máy chủ stateless không biết «cuộc trò chuyện mới» nên mô tả tool + HUONG_DAN (câu đầu
  tiên) + SKILL bảo model gọi nó ở MỌI câu mở đầu. ≥2 con: thẻ tên to, con bấm ⇒ widget `tools/call switch_learner(name=<id>)`
  rồi `ui/message` «Con là <tên>. Bắt đầu học nhé!» (dự phòng `window.openai.callTool/sendFollowUpMessage`); 1 con: chọn
  luôn, không hỏi; 0 con: ô nhập tên gọi `add_learner`. Không hiện widget (Claude/giọng nói): phần chữ bảo model hỏi
  «Hôm nay ai học: A hay B?». Thêm vào `includeFiles` của vercel.json; loại khỏi danh sách tool chép của `mcp_soan`
  (apps extension đã mang nó).
- **Chuyển dữ liệu PROD** `kho.bo_hoc_vien()` chạy MỘT lần trong `seed()` (cờ `_bo_hoc_vien.json` đặt bằng SET NX trước,
  rồi ghi kết quả vào chính cờ đó): tài khoản `vai=hoc_vien` ⇒ `chuyen_hv_thanh_ph` (hồ sơ con cùng tên MỚI, chuyển
  `tien_do/con_tro/<id>__*`, `khoa_chon/xep_loai/quyen/tt_goi/<id>`, `lop`, `ngon_ngu` sang con; ID chủ + mật khẩu giữ ⇒
  token cũ chạy); bản ghi chủ không tài khoản nào trỏ tới ⇒ `xoa_nguoi_hoc` (kèm con, chỉ mục mã, onboard, trang học AI
  dựng cho họ). Học thử giáo viên `thu-*` bị xoá cùng lượt nhưng tự tạo lại khi giáo viên học thử.
- **Định vị 13+**: không chỗ nào ghi «8 tuổi/8–15/dưới 13/trẻ nhỏ» (test `test_khong_cho_nao_ghi_doi_tuong_duoi_13` quét
  các tệp hiện ra người dùng/AI); trang công khai không có chữ «bé»; điều khoản: chủ tài khoản là phụ huynh/người lớn,
  nội dung phù hợp từ 13 tuổi. Dữ liệu KHOÁ (vd khoá `doi_tuong` «Bé 6 tuổi» trên PROD) là nội dung giáo viên soạn — chưa sửa.
- Test: `test_bo_hoc_vien.py`; helper `ma_cua()` (test_chatgpt) nay tạo phụ huynh + MỘT con cùng tên, `hv_cua()` trả ID con.
  Plugin **1.6.0** (SKILL + mô tả đổi) — phải upload tay + Refresh tools.

## Nộp kho ứng dụng ChatGPT + logo AiiRob mới (18/10/2026 tối, nhánh `nop-kho-chatgpt`)

Thanh: *«chỉnh lại rồi xong rồi bạn nạp giùm tôi luôn đi»* + logo mới. Checklist chính thức:
https://developers.openai.com/apps-sdk/app-submission-guidelines. Hồ sơ nộp: vault `AiiLab/AiiRob - hồ sơ nộp kho ChatGPT.md`.
- **Chú thích tool**: readOnlyHint=true CHỈ khi tool không lưu gì. `start_lesson` (khoá đang chọn), `get_step` (ngôn ngữ),
  `render_page` (lưu trang), `check_answer` (con trỏ phiên) có ghi phụ ⇒ `GHI_NHE` (ghi, không phá, gọi lại an toàn). Ghi ĐÈ
  hoặc bỏ dữ liệu ⇒ destructiveHint=true: `placement_start` (restart), `update_course_info`, `save_course`, `save_node`,
  `save_translation`, `approve_language` (rút duyệt), `start_preview` (reset), `publish_course`. Mọi tool openWorldHint=false.
  Đổi lại là kho bắt lỗi khai sai. Test `test_nop_kho.py`.
- **Không lái model**: mô tả `choose_learner`/`who_am_i`, HUONG_DAN, SKILL không còn «gọi ở MỌI cuộc trò chuyện / mọi câu chào»
  — chỉ khi người dùng mở buổi với AiiRob.
- **Thương mại** (kho cấm bán hàng số/subscription trong app): gói hết hạn ⇒ tool chỉ nói «mở bài mới cần gói đang hiệu lực» +
  link trang THÔNG TIN `/goi` (`trang_phu.GOI` — không giá, không nút trả, không link /thanh-toan). Không được đưa link
  `/thanh-toan` vào tool/widget/SKILL; test quét `mcp_hoc.py`, `mcp_soan.py`, `goi_y.py`, widget. Thanh toán chỉ trên web.
- **Widget**: `mcp_hoc.WIDGET_META` — CSP rỗng (widget tự chứa) + `ui.domain` / `openai/widgetDomain` = BASE_URL.
- **Quyền riêng tư** viết lại đủ mục kho đòi (thu gì, không thu gì, mục đích, bên nhận, thời hạn, quyền, trẻ em, tóm tắt
  tiếng Anh); liên hệ `trang_phu.LIEN_HE` (hotline, fanpage, địa chỉ — chưa có email hỗ trợ).
- **Tài khoản demo cho người duyệt** trên PROD: `demo.openai@aiilab.vn` (mật khẩu ở vault `TroLy/Tài khoản dịch vụ.md`), 2 con
  Minh/Lan có tiến độ, gói «miễn». Xoá sau khi được duyệt.
- **Logo**: `lp/aiirob-logo-ngang.svg` (header mọi trang qua `trang_oauth.LOGO`, chữ `.ten-sp` chỉ còn cho trình đọc màn
  hình; chế độ tối CSS `--logo` lật trắng), `lp/aiirob-icon.svg` (nền trong), favicon `server.FAVICON_SVG`, apple-touch
  `lp/aiirob-icon-180.png`, OG `lp/og-aiirob.png` (thay ảnh cậu bé cũ), widget hạt cà phê SVG dựng bằng DOMParser (test
  cấm `.innerHTML`), plugin `assets/icon.png`/`logo.png` + brandColor `#2369B7`. Nguồn: vault `AiiLab/logo-aiirob/`.
- **Ảnh thay robot/emoji vai** (master tạo bằng Gemini): thả `lp/robot-<chao|cho|xong|nghi>.webp|png` và
  `lp/vai-<phu-huynh|giao-vien|quan-tri>.webp|png` là `gd.robot()` / `gd.icon_vai()` tự dùng ảnh; chưa có tệp thì giữ SVG/emoji.
  `lp/*.{webp,png,svg}` đã vào `includeFiles` để hàm Python thấy tệp.
- **Bỏ «cho bé»** (Thanh 18/10): PROD đổi tên EN-BE «Tiếng Anh — Chào bạn mới», TV-BE-CHAO «Tiếng Việt — Lời chào lễ phép»
  (sp + mọi bản chụp), đối tượng/master prompt bỏ «mầm non/5–7 tuổi», Roblox bỏ «8–14 tuổi». Sao lưu trước khi sửa:
  `~/OFFLINE_FILES/Code/aiirob-backup/prod-khoa-truoc-bo-cho-be-18-10.json`. Nội dung từng câu của hai khoá này vẫn là bài
  cho người mới (câu 1–4 từ) — chưa soạn lại.
- Plugin **1.7.0** (SKILL + mô tả + icon đổi) — phải upload tay + Refresh tools.
- **Gói NỘP KHO khác gói dev**: kho không nhận gói có `apps`/`.app.json` ⇒ `chatgpt/scripts/dong_goi_nop_kho.py [--video URL]`
  dựng `chatgpt/dist/aiirob-nop-kho-<bản>.zip` (tên gói `aiirob`, `mcp.json` trỏ `https://aiirob.aiilab.vn/mcp`, review test
  cases 5+3, publication) từ `chatgpt/plugin/` + `chatgpt/nop-kho/them.json`. Gói dev (`dong_goi_plugin.sh`, tên `dev-6ab7…`)
  vẫn dùng để upload bản mới cho app developer mode. interface có đủ websiteURL/supportURL/privacyPolicyURL/termsOfServiceURL,
  shortDescription ≤ 30 ký tự, brandColorDark. Xác minh miền: env `OPENAI_APPS_CHALLENGE` (token cổng nộp đưa) → deploy lại
  → `/.well-known/openai-apps-challenge` trả nguyên token.
- **Ảnh linh vật + vai (Gemini, 18/10 tối)**: `lp/robot-<chao|cho|xong|nghi>.webp`, `lp/vai-<phu-huynh|giao-vien|con>.webp`
  (nền trong suốt 512×512; gốc + PNG ở vault `AiiLab/aiirob-anh-gemini/`). `gd.robot()` nay CHỈ trả `<img>` (SVG vẽ tay đã
  xoá), `gd.anh_vai()` cho đầu màn đăng nhập phụ huynh/giáo viên và bước «Thêm các con» của onboard, `gd.icon_vai()` cho tab
  /huong-dan (Quản trị chưa có ảnh ⇒ giữ emoji). Logo hãng (icon_hang, Google/Facebook) giữ nguyên.

## Cách ly gia đình — kiểm chủ sở hữu TẬP TRUNG ở tầng kho (Thanh 18/10 tối «ok», nhánh `cach-ly-gia-dinh`)

Một luật (`kho._cho_phep`), hai tầng — ĐỪNG thêm kiểm `chu` rải ở route mới, gọi cửa chung:
- **Cửa** `kho.con_cua(hv, ghi=False)` (mọi entry point nhận ID con từ ngoài: form web, tool MCP, widget) và `kho.kiem_tk(chu)`
  (đơn thanh toán, gọi trong `thu_tien.doc_don`). Không khớp ⇒ `kho.KhongThay` (ValueError) với đúng MỘT câu
  `kho.LOI_KHONG_THAY` — giống hệt ID không tồn tại.
- **Lưới** `kho._cong` móc vào `luu_tru.CONG`: mọi `doc/doc_nhieu/ghi/ghi_neu_chua/xoa/co` trên `tien_do, con_tro, khoa_chon,
  xep_loai, quyen, tt_goi` (tên tệp bắt đầu bằng ID người học) và mọi lần GHI `hoc_vien/<id>` đều đối chiếu danh tính. Đọc
  `hoc_vien` tự do (tên/chủ/lớp để liệt kê). Ghi bản ghi chưa có = tạo mới ⇒ được, và thành «của mình» trong request (`_tao`).
- **Danh tính** = contextvar `kho._AI`: middleware `server.CachLy` (ngoài cùng) đặt VÔ DANH cho mọi request; nâng ở
  `oauth.nguoi_nho`→`oauth.dat_danh_tinh` (cookie), `server._gv_tu_cookie`, `server.admin_mo` (quản trị), `server.McpApp`
  (token), webhook SePay (`he_thong`). Ngoài request (seed, script, test gọi thẳng) = None = hệ thống. `conftest.py` đặt lại
  None trước mỗi test.
- Luật: phụ huynh = bản ghi mình + hồ sơ `chu` = mình; giáo viên = học thử `thu-<gv id>` (đọc/ghi) + CHỈ ĐỌC con thuộc lớp mình;
  quản trị/hệ thống = tất cả; vô danh = không gì. Số liệu tổng hợp cho giáo viên (`get_course_feedback`) chạy trong
  `kho.voi_ai(kho.he_thong())` — chỉ dùng cho kết quả không tên/không ID.
- Test `test_cach_ly_gia_dinh.py` (2 gia đình, 2 giáo viên). Test ngược: `TEST_TAT_CACH_LY=1 pytest` ⇒ 8 đỏ (đo 18/10);
  `test_tat_kiem_thi_tan_cong_thanh_cong` tắt `kho.KIEM_CHU` và chứng minh A đổi được khoá con B.
- Tool MCP đụng lưới (lỗi tầng trên) trả «Error executing tool …» chung — không lộ, nhưng không có câu riêng.
- Lỗ gộp tài khoản Google/email: đã bịt — mục kế.

## Gộp Google/Facebook chỉ vào tài khoản email ĐÃ xác minh (Thanh 18/10 tối «ok», nhánh `bit-lo-gop-tai-khoan`)

Lỗ: đăng ký email+mật khẩu chưa OTP (`email_xac_minh=False`) + đăng nhập Google/FB trùng email GỘP ⇒ kẻ đăng ký trước bằng
email người khác dùng chung tài khoản với chủ thật. Nay `kho.dang_nhap_mxh`: trùng tài khoản mà `email_xac_minh` không True
⇒ `kho.cat_tk_chua_xac_minh`: tài khoản cũ chép sang khoá `chua-xac-minh.<email>.<tao_luc>.<hv>` (`trang_thai=khoa`,
`khoa_goc`, `cat_luc`, `cat_ly_do`; hv/con/tiến độ/gói giữ nguyên vì mọi dữ liệu theo ID hv), tệp `lien_ket/*` của nó trỏ
theo khoá mới, xoá khoá email, cảnh báo `tk_chua_xac_minh` (mức cao) ở /admin; rồi tạo tài khoản phụ huynh MỚI ở khoá
email (`email_xac_minh=True`, không mật khẩu). Khôi phục = mở khoá tài khoản `chua-xac-minh.*` ở /admin.
- Token/cookie cũ mang `tk`=email + dấu băm mật khẩu cũ + hv cũ ⇒ `oauth.tk_con_hieu_luc` so với tài khoản mới là sai. Kết
  quả «còn hiệu lực» nhớ trong RAM (`NHO_MA` 60 s) được xoá qua `kho.NGHE_DOI_TK` → `oauth._quen_tk` — chỉ ở tiến trình
  xử lý lượt Google; instance Vercel khác có thể nhận token cũ ≤ 60 s nhưng chỉ với danh tính CŨ (hv cũ), không bao giờ
  trỏ sang tài khoản mới.
- `tao_tk(..., them=)` ghi cờ (`nguon`, `email_xac_minh`) CÙNG lần SET NX — ghi sau thì lượt song song thấy tài khoản thiếu
  cờ và cất nhầm. Kẻ đăng ký chen đúng khe vừa xoá khoá email ⇒ lượt Google báo «thử lại», không gộp.
- Đã xác minh (vd vào bằng FB có email trước) ⇒ vẫn gộp; giáo viên ⇒ vẫn chặn; khoá `gg.`/`fb.` và SĐT không đụng.
  Tài khoản quản trị tạo bằng email (không có cờ) cũng bị coi là chưa xác minh.
- Tài khoản đã bị gộp kiểu cũ (có `lien_ket` mà `email_xac_minh` không True) KHÔNG tự sửa — xem quét PROD trong vault.
- Test `test_gop_tai_khoan.py`; tắt nhánh cất ⇒ 3 đỏ, tắt `_quen_tk` ⇒ 2 đỏ (đo 18/10).

## Sign in with Apple trong app iOS (21/10/2026, Guideline 4.8) — `dang_nhap_apple.py`

App có Google/Facebook ⇒ Apple đòi Sign in with Apple. `POST /api/m/oauth/apple` {identityToken, nonce, ten}: máy chủ kiểm token bằng
JWKS CÔNG KHAI của Apple (nhớ 1 giờ, `kid` lạ thì tải lại), RS256, `iss`, `aud` = `vn.aiilab.aiirob` (+ env `APPLE_BUNDLE_IDS`), exp/iat
lệch ±60 s, `nonce` = SHA-256 hex của nonce gốc app gửi; nonce dùng MỘT lần (`du_lieu/apple_nonce/`, `ghi_neu_chua`). KHÔNG khoá/secret
nào của AiiLab — master quyết không tạo khoá, nên chưa thu hồi token Apple khi xoá tài khoản (làm nếu reviewer đòi). Liên kết đi qua
`kho.dang_nhap_mxh("apple", …)` (cùng luật gộp email đã xác minh; email chưa xác minh coi như không có; không email ⇒ khoá `ap.<sub>`).
Họ tên Apple chỉ đưa cho app LẦN ĐẦU — app gửi kèm `ten`. `moi` so theo ID hv trước/sau, không theo `tao_luc` (chỉ tới giây).
JWKS tải lại tối đa 1 lần / 5 phút mỗi tiến trình (kể cả lần hỏng; Apple trục trặc thì dùng tạm khoá đã nhớ) — `kid` lạ trong
khoảng đó ⇒ từ chối. Tệp nonce mang `het` = exp + 60 s, chỉ dọn khi đã qua `het` (dọn sớm là mở khe dùng lại token); dọn kèm lượt
đăng nhập, tối đa 1 lần / 5 phút. Test `test_dang_nhap_apple.py` (khoá RSA giả qua tham số/monkeypatch, không gọi mạng).

IAP Apple — thu hồi không bao giờ mất (Codex P1 #192): mọi REFUND/REVOKE ghi bia `iap_thu_hoi/<transactionId>.json` (ghi một lần, KHÔNG
gắn phụ huynh, `xoa_cua` KHÔNG xoá — đã ghi ở trang quyền riêng tư), kể cả khi thông báo tới lúc chưa gắn tài khoản; `ghi_apple` luôn áp
bia rồi mới đọc–sửa–ghi trong `luu_tru.khoa("iap:<chủ>")`. Không có bia thì JWS mua cũ (không revocationDate) gửi vào tài khoản mới sau
khi xoá tài khoản là được trọn kỳ.

Bậc gói App Store theo số người học: `thu_tien.nguoi_hoc(chu)` (= `kho.ds_ho_so`: phụ huynh → các con; tài khoản tự học → chủ + hồ sơ
phụ) là MỘT nguồn cho cả `thu_tu_con` (ai vượt bậc mất Premium) và `trang_thai_gd.can_nang_bac` (ai được nhắc) — đếm hai kiểu là mất
Premium mà không được nhắc. `trang_thai_gd` gọi bằng ID hồ sơ con thì tính cho NGƯỜI CHỦ gói.

Khoá loại trừ dùng CHUNG `luu_tru.khoa(ten, tien_to, cho_s, het_s)` (iap_apple, thu_tien qua `_khoa` tiền tố `tt_khoa:`, ai_danh_gia, ho_tro):
`lay_khoa` trả TOKEN chủ (Redis `SET NX EX`; tệp `O_CREAT|O_EXCL` — nguyên tử), `nha_khoa` so-và-xoá (Redis `EVAL`) — request treo quá
hạn 30 s rồi mới nhả không gỡ khoá của request sau. Đoạn được khoá phải ngắn (không gọi mạng chậm bên trong). Webhook SePay gặp khoá bận
thì đặt lùi `nhan_luc` của bản ghi giao dịch để lần SePay gửi lại xử lý ngay (Codex #211/#212).
