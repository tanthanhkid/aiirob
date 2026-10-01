# dulich-mvp — voice bot dạy tiếng Anh du lịch, trả lời gần tức thì bằng SUY ĐOÁN TRƯỚC

Super MVP chứng minh một concept: bot cầm lái bài học, nên khi bot vừa đọc câu yêu cầu
thì server đã **sinh sẵn và tổng hợp giọng sẵn** các câu đáp cho mọi phản ứng có thể của
người học (đúng / sai / lạc đề). Lúc người học nói xong, đường nóng chỉ còn
**STT → phân loại → phát audio đã có**. LLM và TTS không nằm trên đường chờ.

STT cũng không chờ: audio đẩy dần lên kênh Live **trong lúc đang nói**, chữ tạm về liên tục; thả
nút thì chỉ còn ~300 ms cho chữ cuối, và nếu chữ tạm đã khớp câu mục tiêu thì trả lời ngay.
Đo 05/09: câu đúng ra tiếng **310–514 ms** sau khi thả nút (trước đó 1,8–2,3 s).

Ngoài dự đoán (`khac`) thì mới đi đường đầy đủ LLM → TTS, trả lời ngắn rồi lái về bài.

Từ 22/09 thêm một tầng nữa, theo FRD `ALP-FRD-001`: **bài học không còn đóng cứng**. Admin
viết Master Prompt, hệ thống sinh ra giáo trình, sửa tay được, xuất bản; học viên chọn bài
và học. Concept suy đoán trước không đổi — nó chỉ chuyển từ một bài cố định sang bài bất kỳ
do admin tạo ra.

```
.venv/bin/python server.py
#   học viên → http://127.0.0.1:8877/
#   admin    → http://127.0.0.1:8877/admin

.venv/bin/python server.py --lan     # mở ra cả mạng LAN (xem cảnh báo bên dưới)
```

**Mặc định chỉ máy này nghe được.** `/ws-admin` có lệnh `xoa` không hoàn tác được và
không có xác thực, nên muốn người khác trong mạng vào thì phải nêu rõ bằng `--lan`.

## Test

```sh
.venv/bin/python -m pytest -q        # 107 test, ~0,3 s, KHÔNG gọi API nào
```

`test_engine.py` thay `models.llm`, `models.jev_chon`, `models.tts` bằng hàm giả — cái đang
kiểm là **máy trạng thái** (cổng khớp chuỗi, chuyển nút, đếm lần sai, đường lui khi Jev
hỏng), không phải chất lượng model. Kịch bản nhiều lượt phải đi qua `kich_ban()`: gọi
`asyncio.run` nhiều lần là mỗi lượt một event loop mới, task `suy_doan` của lượt trước bị
huỷ và lượt sau chết với `CancelledError`.

## Hai vai

**Admin** (`/admin`): tạo sản phẩm → viết Master Prompt → **Sinh bài** (`google/gemini-3.8-flash`
qua OpenRouter, ~19 s cho 5 nút) → soát và sửa tay từng nút → **Xuất bản**. Tab *Tiến độ* xem
học viên đang ở nút nào, lượt gần nhất ra nhãn gì, mất bao nhiêu ms.

**Học viên** (`/`): mở link riêng `/v/<mã>` (hoặc nhập mã học viên) → chọn bài đã xuất bản → học hands-free như cũ. Bài ở trạng thái
`nhap` không hiện ra ở đây.

Sinh bài đi qua OpenRouter vì nó **nằm ngoài đường nóng** — admin bấm nút rồi ngồi chờ. Đường
nóng hội thoại vẫn gọi thẳng Google (nhanh hơn ~2×, đo ở `bench/`), không đụng tới.

## File

| file | việc | ai viết |
|---|---|---|
| `engine.py` | máy trạng thái bài học + suy đoán trước + phân loại; nhận giáo trình từ kho | lõi |
| `kho.py` | đọc/ghi `du_lieu/`: sản phẩm và tiến độ học viên | lõi |
| `soan.py` | Master Prompt → giáo trình, kèm cổng kiểm schema | lõi |
| `giai_doan.py` | máy trạng thái 8 giai đoạn buổi học; chỉ bật khi giáo trình khai `giai_doan` | lõi |
| `xep_loai.py` | Placement Test thích ứng: bắt đầu bậc giữa, lên/xuống theo kết quả | lõi |
| `models.py` | gọi API REST: `llm` (phân loại + sinh nhánh), `llm_soan` (OpenRouter), `tts` | lõi |
| `nghe.py` | kênh nghe DẦN qua Gemini Live (`gemini-3.5-transcribe-live`): chữ tạm mỗi ~500 ms, chữ cuối ~320 ms sau khi hết audio | lõi |
| `server.py` | backend DUY NHẤT, ứng dụng ASGI (Starlette): hai trang, `/ws` học viên, `/ws-admin` quản trị (có mật khẩu), `/mcp` + OAuth cho plugin ChatGPT. Chạy bằng uvicorn trên máy, hoặc trên Vercel qua `api/index.py` | lõi |
| `luu_tru.py` | tầng lưu dưới `kho.py`: file JSON (mặc định) hoặc Redis REST (`DULICH_KHO=redis`) | lõi |
| `oauth.py`, `trang_oauth.py` | máy chủ OAuth 2.1 tự làm cho ChatGPT: một màn nhập mã (hoặc một nút nếu trình duyệt đã nhớ người); bài chọn trong ChatGPT | lõi |
| `mcp_hoc.py` | tool MCP: `start_lesson`, `check_answer`, `save_progress`, `get_profile` — đọc ghi thẳng `kho` | lõi |
| `chatgpt/` | gói plugin để upload vào ChatGPT (skill, icon, `.app.json`) + tài liệu | agent |
| `scripts/day_len_redis.py` | đẩy `du_lieu/` + `cache/` lên Redis khi dựng kho ở chỗ mới | agent |
| `giaotrinh.json` | ~10 nút bài tiếng Anh du lịch — nay chỉ là **hạt giống**, nạp vào kho thành sản phẩm `EN-DL` lần chạy đầu | agent |
| `du_lieu/san_pham/*.json` | sản phẩm: master prompt + giáo trình + trạng thái | tự sinh |
| `du_lieu/tien_do/*.json` | tiến độ từng học viên (ngoài git) | tự sinh |
| `index.html` | một trang, hands-free: màn chọn bài, rồi VAD năng lượng ở trình duyệt gác đường lên (có tiếng mới gửi, kèm đệm 400 ms trước đó), bịt mic khi bot phát, bấm vào bot để ngắt; nút giữ-để-nói là dự phòng | agent |
| `admin.html` | trang quản trị: sản phẩm, master prompt, sinh bài, sửa nút, xuất bản, tiến độ | agent |
| `bench/` | đo model từng chặng, kết quả ở `bench/KET-QUA.md` | agent |
| `log/phien-*.txt` | log từng bước cốt lõi của một phiên, để soi concept | tự sinh |
| `cache/` | audio đã tổng hợp, khoá theo hash chữ | tự sinh |

## Giao thức WebSocket (`ws://127.0.0.1:8877/ws`)

Client → server:

| message | ý |
|---|---|
| `{"type":"ds_hoc","ma_moi":"ABCD-EFGH"}` | xin danh sách bài **đã xuất bản** cho màn chọn. **Danh tính là mã học viên** do admin cấp, không phải tên tự gõ; server trả kèm tên (`hoc_vien`). Mã sai → `can_ma`; sai 5 lần trên một kết nối → đóng với mã 4429 |
| `{"type":"bat_dau","san_pham":"EN-NH","ma_moi":"…"}` | bắt đầu (hoặc bắt đầu lại) bài học; thêm `"tiep":true` để mở lại đúng nút đang học (lấy từ kho nếu tab đã đóng); thêm `"noi_lai":true` khi trình duyệt tự nối lại sau khi bị cắt kết nối — server dựng lại phiên nhưng KHÔNG đọc lại câu yêu cầu, chỉ gửi `noi_lai` |
| **binary** | một KHỐI PCM16 mono 16 kHz thô (~85 ms), đẩy liên tục trong lúc giữ nút — server chuyển thẳng sang kênh nghe dần |
| `{"type":"het_noi"}` | thả nút: chốt lượt. Chữ tạm đã khớp câu mục tiêu thì trả lời ngay, không chờ chữ cuối |
| `{"type":"huy_noi"}` | tiếng quá ngắn, bỏ lượt |
| `{"type":"bot_xong"}` | trình duyệt phát xong audio bot (+300 ms dư âm) → server bắt đầu đếm im lặng |
| `{"type":"ngat","giay":3.2}` | bé bấm vào bot đang nói: trình duyệt đã dừng phát, mở mic ngay; server chỉ ghi log và đếm im lặng lại |
| `{"type":"chu","text":"..."}` | gõ chữ thay cho nói (bỏ qua STT, để thử nhanh) |

Server → client:

| message | ý |
|---|---|
| `{"type":"bot","text":"...","nut":"n03","nhanh":"mo_bai\|dung\|sai\|lac_de\|khac"}` rồi **ngay sau đó một binary MP3** | bot nói; client phát MP3, khoá nút mic tới khi phát xong |
| `{"type":"nguoi_tam","text":"..."}` | chữ nhận dạng TẠM, về mỗi ~500 ms trong lúc đang nói |
| `{"type":"nguoi","text":"..."}` | chữ cuối của lượt |
| `{"type":"do","stt_ms":340,"stt_cach":"chữ cuối","phan_loai_ms":0,"tong_ms":341,"nhanh":"dung","cach":"khop_chuoi\|llm\|du_phong","trung":true}` | số đo lượt vừa rồi, tính từ lúc THẢ NÚT; `trung` = có dùng audio sinh sẵn không |
| `{"type":"trang_thai","text":"..."}` | dòng trạng thái ngắn |
| `bot` với `nhanh:"khac"` + MP3 (câu đệm "Để mình xem nào"), rồi nhiều `{"type":"bot_them","text":"..."}` + MP3, rồi `{"type":"bot_het"}` | đường đầy đủ: câu đệm phát ngay, câu trả lời tới nối sau từng câu; client xếp hàng phát liền, chỉ mở mic sau `bot_het` |
| `{"type":"nghe_xong"}` | chữ tạm đã khớp câu mục tiêu, server tự kết lượt — trình duyệt ngừng gửi, không gửi `het_noi` |
| `bot` với `nhanh:"nhac"` + MP3 | im 10 s sau khi bot nói xong: nhắc, đọc lại câu mục tiêu |
| `bot` với `nhanh:"tam_nghi"` + MP3, rồi `{"type":"tam_nghi"}` | im 30 s: đóng phiên, trình duyệt hiện nút "Mở phiên học mới" |
| `{"type":"ket_thuc"}` | hết bài |
| `{"type":"can_ma","text":"…","sai":true}` | chưa có mã / mã không dùng được (thông điệp cố ý chung chung) |
| `{"type":"noi_lai","nut":"n03"}` | đã nối lại sau khi bị cắt; trình duyệt tiếp tục trạng thái mic đang có |

## Giao thức admin (`ws://127.0.0.1:8877/ws-admin`)

Admin đi qua WebSocket (lịch sử: thư viện `websockets` cũ không đọc được thân POST). Nay đã là
Starlette nhưng giữ giao thức để không phải viết lại `admin.html`. Cần đăng nhập: `/admin` hỏi
mật khẩu `ADMIN_MAT_KHAU` → cookie HttpOnly SameSite=Strict; WebSocket thiếu cookie hoặc sai
Origin bị đóng với mã 4401.

| client → server | server → client |
|---|---|
| `{"type":"ds"}` | `{"type":"ds","ds":[…]}` — mọi sản phẩm |
| `{"type":"doc","ma":"EN-NH"}` | `{"type":"doc","sp":{…}}` — kèm giáo trình |
| `{"type":"luu","sp":{ma,ten,master_prompt,so_nut}}` | `da_luu` |
| `{"type":"sinh","ma":"EN-NH"}` | `dang` (đang gọi LLM) rồi `da_sinh` hoặc `loi` |
| `{"type":"sua_nut","ma":…,"i":0,"nut":{…}}` hoặc `{"ten":…,"ket":…}` | `da_luu` hoặc `loi` |
| `{"type":"xuat_ban","ma":…,"bat":true}` | `da_luu` hoặc `loi` |
| `{"type":"xoa","ma":…}` | `ds` |
| `{"type":"tien_do"}` hoặc `{"type":"tien_do","ma":…}` | `{"type":"tien_do","ds":[…]}` |
| `{"type":"hv_ds"}` | `{"type":"hv_ds","ds":[…],"san_pham":[…],"cau_hinh":{…}}` — mọi học viên kèm mã, quyền, tiến độ |
| `{"type":"hv_tao","ten":"Bé An","ghi_chu":"…","ep":false}` | `hv_ds` kèm `moi`; tên gần trùng người đã có (bỏ dấu, hoa thường) thì `hv_trung` — gửi lại với `ep:true` để vẫn tạo |
| `{"type":"hv_sua","hv":"<id>","ten":"…"}` | `hv_ds` — đổi tên không đụng mã, quyền, tiến độ |
| `{"type":"hv_doi_ma","hv":"<id>"}` | `hv_ds` kèm `moi` — mã cũ chết ngay |
| `{"type":"hv_trang_thai","hv":"<id>","trang_thai":"thu_hoi\|hoat_dong"}` | `hv_ds` |
| `{"type":"quyen_ghi","hv":"<id>","quyen":[…]}` | `hv_ds` — ID lạ thì `loi`, không tạo quyền mồ côi |

`sua_nut` và `xuat_ban` đều chạy qua `soan.kiem()` — **sửa tay cũng không phá được giáo
trình**, cùng một cổng chặn với lúc sinh.

## Định dạng `giaotrinh.json`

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
Anh đúng. `chap_nhan` là các cách nói khác vẫn tính đúng. Nút có thể là "hãy nói câu này"
hoặc "nhân viên hỏi X, bạn trả lời" — miễn là câu đúng xác định được trước.
