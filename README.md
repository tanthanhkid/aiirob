# dulich-mvp — voice bot dạy tiếng Anh du lịch, trả lời gần tức thì bằng SUY ĐOÁN TRƯỚC

Super MVP chứng minh một concept: bot cầm lái bài học, nên khi bot vừa đọc câu yêu cầu
thì server đã **sinh sẵn và tổng hợp giọng sẵn** các câu đáp cho mọi phản ứng có thể của
người học (đúng / sai / lạc đề). Lúc người học nói xong, đường nóng chỉ còn
**STT → phân loại → phát audio đã có**. LLM và TTS không nằm trên đường chờ.

STT cũng không chờ: audio đẩy dần lên kênh Live **trong lúc đang nói**, chữ tạm về liên tục; thả
nút thì chỉ còn ~300 ms cho chữ cuối, và nếu chữ tạm đã khớp câu mục tiêu thì trả lời ngay.
Đo 05/09: câu đúng ra tiếng **310–514 ms** sau khi thả nút (trước đó 1,8–2,3 s).

Ngoài dự đoán (`khac`) thì mới đi đường đầy đủ LLM → TTS, trả lời ngắn rồi lái về bài.

```
.venv/bin/python server.py          # mở http://127.0.0.1:8877/
```

## File

| file | việc | ai viết |
|---|---|---|
| `engine.py` | máy trạng thái bài học + suy đoán trước + phân loại | lõi |
| `models.py` | 3 hàm gọi API REST: `llm` (phân loại + sinh nhánh), `tts` | lõi |
| `nghe.py` | kênh nghe DẦN qua Gemini Live (`gemini-3.5-transcribe-live`): chữ tạm mỗi ~500 ms, chữ cuối ~320 ms sau khi hết audio | lõi |
| `server.py` | WebSocket + phục vụ `index.html` | lõi |
| `giaotrinh.json` | ~10 nút bài học tiếng Anh du lịch | agent |
| `index.html` | một trang, hands-free: VAD năng lượng ở trình duyệt gác đường lên (có tiếng mới gửi, kèm đệm 400 ms trước đó), bịt mic khi bot phát, bấm vào bot để ngắt; nút giữ-để-nói là dự phòng | agent |
| `bench/` | đo model từng chặng, kết quả ở `bench/KET-QUA.md` | agent |
| `log/phien-*.txt` | log từng bước cốt lõi của một phiên, để soi concept | tự sinh |
| `cache/` | audio đã tổng hợp, khoá theo hash chữ | tự sinh |

## Giao thức WebSocket (`ws://127.0.0.1:8877/ws`)

Client → server:

| message | ý |
|---|---|
| `{"type":"bat_dau"}` | bắt đầu (hoặc bắt đầu lại) bài học; thêm `"tiep":true` để mở lại đúng nút đang học sau khi tạm nghỉ |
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
