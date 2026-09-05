# CLAUDE.md — dulich-mvp

`README.md` mô tả kiến trúc, giao thức WebSocket và định dạng `giaotrinh.json` — **đọc nó
trước**. File này chỉ ghi những gì KHÔNG suy ra được từ mã: số đo, cạm bẫy đã cắn, và ranh
giới của dự án.

## Đây là super MVP chứng minh MỘT concept

Concept: **suy đoán trước**. Bot cầm lái bài học, nên trong lúc bot đang đọc câu yêu cầu,
server đã sinh sẵn 3 nhánh đáp (`dung` / `sai` / `lac_de`, cộng `sai2` theo mẫu) **và tổng
hợp giọng sẵn** cho cả bốn. Lúc người học nói xong, đường nóng chỉ còn **STT + phân loại** —
LLM sinh lời và TTS đã nằm ngoài đường chờ.

STT cũng không nằm trọn trên đường chờ: audio đẩy dần lên kênh Gemini Live **trong lúc đang
nói**, nên thả nút chỉ còn chờ chữ cuối.

**Tách hẳn khỏi `xiaozhi-esp32` và `VoiceDemo/server`. Đừng ghép vội.** Đây là chỗ để thử
concept cho rẻ; ghép vào `bridge.py` khi concept chưa chốt là kéo theo cả máy trạng thái
mạch, giáo trình SQLite và gác cổng vào một thứ còn đang đổi mỗi giờ.

## Chạy và dừng

```sh
.venv/bin/python server.py          # → http://127.0.0.1:8877/
```

**Cổng 8877, không phải 8765** — 8765 đã có process khác trên máy giữ.

Dừng thì **kill theo cổng**, đừng dùng `pkill -f` với đường dẫn tuyệt đối:

```sh
lsof -tiTCP:8877 -sTCP:LISTEN | xargs kill
```

`pkill -f /Users/thanh/.../server.py` **không trúng** process khởi động bằng đường tương
đối (`.venv/bin/python server.py`) — dòng lệnh trong bảng process là chuỗi tương đối.
Đã cắn một lần: server cũ vẫn sống, trình duyệt nối vào nó, cả một vòng test chạy trên
bản mã cũ mà không dấu hiệu nào.

## Bằng chứng concept chạy nằm ở `log/phien-*.txt`

Dòng cần soi:

```
TRA_LOI | n02 | dung | audio SINH SẴN | TỔNG 341 ms | «…»
```

`audio SINH SẴN` = trúng nhánh đã đoán. `đường đầy đủ` = trượt, phải gọi LLM + TTS.
`TỔNG` tính từ lúc **thả nút**.

Các bước log, theo thứ tự thường gặp:

| bước | nghĩa |
|---|---|
| `BAT_DAU` | mở phiên; in luôn 4 model đang dùng — kiểm cấu hình thật ở đây, đừng đọc `models.py` rồi đoán |
| `NUT` | vào một nút bài học: id, tình huống, câu mục tiêu |
| `SUY_DOAN` | ba dòng cho mỗi nút: bắt đầu sinh → `LLM xong … ms` (kèm 4 nhánh cắt ngắn) → `SẴN SÀNG sau … ms \| 4 audio nằm chờ` |
| `TTS` / `TTS_CACHE` | tổng hợp giọng thật (có ms và KB) / lấy từ `cache/` (0 ms, 0 đồng) |
| `NGHE` | mở kênh Gemini Live, hoặc kênh đóng |
| `STT_TAM` | chữ TẠM về trong lúc còn đang nói, mỗi ~500 ms |
| `STT` | chữ cuối của lượt: `sau thả nút … ms` + cách chốt (`chữ cuối` / `khớp chữ tạm` / hết giờ chờ) |
| `PHAN_LOAI` | nhãn + cách (`khop_chuoi(0.97)` = 0 ms, `llm` = có ms) |
| `CHO` | người học trả lời nhanh hơn cả bộ suy đoán — phải đợi task sinh nhánh xong |
| `DU_PHONG` | nhánh `khac`: LLM + TTS chạy trên đường nóng |
| `TRA_LOI` | dòng kết của một lượt (xem trên) |
| `KET_THUC` | hết 10 nút |
| `LOI` | phân loại trả chữ lạ, hoặc task suy đoán hỏng phải rơi về dự phòng |

## Khoá API

`keys.py` đọc **hai** nguồn, không có nguồn nào khác:

- `~/.voicelab-keys.env` — dùng `GOOGLE_API_KEY` (Gemini: nghe dần, phân loại, sinh nhánh).
- `~/OFFLINE_FILES/Code/IOS/VoiceDemo/VoiceLab/Resources/DefaultKeys.plist` — khoá `openai`
  và `openrouter`. Chỉ điền vào khi biến môi trường tương ứng chưa có.

**Không in khoá ra log, ra terminal, hay vào file báo cáo.**

## Số đo 05/09/2026 (bench/KET-QUA.md + `log/`)

| việc | số |
|---|---|
| câu **đúng** ra tiếng, tính từ lúc thả nút | **341–508 ms** |
| — trước khi có nghe dần | 1,8–2,3 s |
| nhánh **sai / lạc đề** | thêm ~0,8–1,1 s cho phân loại LLM |
| nhánh **`khac`** (đi đường đầy đủ LLM → TTS) | ~4–5 s |
| chi phí một lượt | ~**$0,0076** (~2.000 đ cho buổi 10 lượt) |

Câu đúng nhanh vì nó không tốn gì cả: `khop_chuoi` chấm bằng `difflib` (0 ms, 0 đồng) và
audio đã nằm sẵn — phần còn lại chỉ là chờ chữ cuối của STT.

**TTS chiếm ~90% chi phí một lượt.** Ba chặng LLM + STT cộng lại chưa tới 12%, nên tối ưu
giá ở chặng phân loại hay sinh nhánh là tối ưu vào chỗ không đáng. Đòn duy nhất có ý nghĩa
là **cache theo hash chữ** — đã có, ở `cache/` (`sha1(text)[:16].mp3`); câu `sai` và
`lac_de` lặp lại rất nhiều giữa các nút và giữa các buổi.

## Cạm bẫy đã cắn thật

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
  về `khac`**, tức đi đường đầy đủ 4–5 s: an toàn nên không ai thấy lỗi, chỉ thấy chậm.
  Nay `phan_loai` so **3 chữ đầu** (`dun`/`sai`/`lac`/`kha`) và ghi `LOI` khi gặp chữ lạ.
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
  không phải lỗi thật vừa xảy ra. Đây là cái giá phải trả để có 341 ms, và nó chấp nhận
  được với người mới học — nhưng đừng quảng cáo là "sửa lỗi cá nhân hoá".
- **Ranh giới `lac_de` / `khac` mọi model đều trượt vài ca** (6/9 ca sai của cả bảng bench
  nằm ở cặp này). Hậu quả **nhẹ**: bot trả lời bằng câu sinh sẵn kéo về bài thay vì đáp
  đúng câu hỏi — người học nghe vẫn hợp lý. Muốn siết thì siết bằng ví dụ trong prompt,
  đừng đổi model.

## Ý tưởng chưa làm, theo thứ tự đã bàn với Thanh

1. **Gộp STT + phân loại thành MỘT lệnh LLM nghe thẳng audio** (`gemini-3.1-flash-lite`) —
   bỏ hẳn một vòng mạng khỏi đường nóng.
2. **Chạy đua nhiều đường** — bắn song song vài model/đường, lấy cái về trước.
3. **STT nhỏ chạy local** — bỏ luôn chặng mạng cho phần chữ tạm.
4. **Cắt lặng hai đầu trước khi gửi** — nay **đã ít ý nghĩa** vì audio đi dần trong lúc
   nói, phần lặng đầu không còn nằm trên đường chờ.
