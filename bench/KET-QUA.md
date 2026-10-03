# Kết quả đo model — dulich-mvp

Đo ngày **05/09/2026** từ máy Mac của Thanh, gọi **thẳng** `api.openai.com` và
`generativelanguage.googleapis.com` (REST `v1beta`); riêng chặng phân loại có đo thêm qua
OpenRouter để so. Mã: `bench/bench.py`, số thô: `bench/kq-*.json`, log: `bench/log-*.txt`.

```sh
.venv/bin/python bench/bench.py [stt|cls|gen|tts|all]      # REP=3 mặc định
.venv/bin/python bench/tomtat.py stt                        # in gọn để đọc
```

Mỗi (model, đầu vào) chạy **3 lần**, lấy **trung vị**. Bốn chặng chạy **nối tiếp nhau**,
không chồng, để độ trễ không bị nhiễu vì tranh đường truyền.

---

## 1. STT — đường nóng, chặng quan trọng nhất

9 file WAV PCM16 mono 16 kHz dựng bằng `say` của macOS: 4 câu du lịch × 2 giọng
(`Samantha` = bản ngữ, `Linh` = giọng Việt đọc tiếng Anh) + 1 câu tiếng Việt (`Linh`).
Độ dài 1,0–2,7 s. WER thô = khoảng cách sửa mức TỪ / số từ câu gốc, sau khi hạ chữ thường
và bỏ dấu câu.

| model | trung vị ms | WER giọng bản ngữ | WER giọng Việt đọc Anh | WER câu tiếng Việt | giá |
|---|---|---|---|---|---|
| **gemini-3.5-flash** | **1338** | 0,00 | 0,70 | 0,00 | $1,50 /1M vào · $9,00 /1M ra |
| gpt-4o-transcribe | 1723 | 0,00 | 0,66 | 0,00 | $0,006 /phút |
| gpt-4o-mini-transcribe **+lang=en** | 1729 | 0,00 | 0,81 | 0,00 | $0,003 /phút |
| gemini-3.1-flash-lite | 1758 | 0,00 | **0,65** | 0,00 | $0,50 /1M audio vào · $1,50 ra |
| gpt-4o-transcribe +lang=en | 1764 | 0,00 | 0,66 | 0,00 | $0,006 /phút |
| gpt-transcribe | 1793 | 0,00 | 0,71 | 0,00 | $0,0045 /phút |
| gpt-4o-mini-transcribe | 1857 | 0,00 | 0,81 | 0,00 | $0,003 /phút |
| gemini-3.5-flash-lite | 1864 | 0,00 | 0,82 | 0,00 | $0,30 /1M vào · $2,50 ra |
| **gpt-4o-mini-transcribe +prompt** | 1867 | 0,00 | **0,47** | 0,00 | $0,003 /phút |
| **gpt-transcribe +lang=en** | 1893 | 0,00 | **0,47** | 0,00 | $0,0045 /phút |
| gemini-3.8-flash | 1954 | 0,00 | 0,72 | 0,00 | $0,75 /1M vào · $3,75 ra |
| whisper-1 +lang=en | 2206 | 0,00 | 0,68 | 0,00 | $0,006 /phút |
| whisper-1 | 2382 | 0,00 | 0,68 | 0,00 | $0,006 /phút |
| gemini-2.5-flash-lite | — | — | — | — | **404, xem mục Model không dùng được** |

**Bốn điều số đo nói ra, đừng đọc lướt cột WER:**

- **Cột "giọng bản ngữ" bằng 0,00 với MỌI model, không sót một câu nào** (4 câu × 3 lần ×
  13 cấu hình). Ở giọng chuẩn, chặng STT không phải chỗ để chọn model — chọn theo tốc độ
  và giá là đủ.
- **Cột "câu tiếng Việt" cũng bằng 0,00 với mọi model, KỂ CẢ khi ép `language=en`.**
  Người học bỏ tiếng Anh nói tiếng Việt giữa chừng thì mọi model đều nghe ra —
  nhánh `lac_de` của concept có đầu vào tin được. Đây là câu trả lời cho lo ngại
  "ép `language=en` thì mất tiếng Việt": không mất.
- **`prompt` gợi ý ăn thật, và ăn nhiều.** `gpt-4o-mini-transcribe` gắn thêm
  `prompt="Hội thoại học tiếng Anh du lịch. Người học là người Việt, có thể nói tiếng Việt
  xen tiếng Anh."` kéo WER giọng nặng từ **0,81 → 0,47** mà chỉ mất 10 ms. Đây là đòn rẻ
  nhất trong cả bài đo. `gpt-transcribe` đạt đúng con số đó bằng `language=en`.
  Cả bốn model transcribe của OpenAI đều nhận `prompt`; Gemini thì "prompt" chính là dòng
  text đi kèm `inlineData`, nên cũng gợi ý được y hệt.
- **Cột "giọng Việt đọc Anh" là bài tra tấn, KHÔNG phải ảnh người học thật.** `say -v Linh`
  đọc chữ tiếng Anh bằng bộ âm vị tiếng Việt, ra thứ không người Việt nào phát âm — nên
  mới có `"I'd like a window seat, please."` → `"I like a Windows 7, please."` (whisper-1),
  `"A table for two, please."` → `"A-T-B-4-2-3-0"`, `"Where is the train station?"` →
  `"ウェアテイクライスペーション。"` (gpt-4o-transcribe rơi sang tiếng Nhật).
  Dùng cột này để **xếp hạng tương đối** giữa các model thì được; lấy nó ước lượng WER
  thực địa thì sai nặng theo hướng bi quan. Muốn số thật phải thu giọng người Việt thật.

**Xếp hạng nội bộ cột giọng nặng** (thấp là tốt): `gpt-4o-mini-transcribe +prompt` và
`gpt-transcribe +lang=en` 0,47 · `gemini-3.1-flash-lite` 0,65 · `gpt-4o-transcribe` 0,66 ·
`whisper-1` 0,68 · `gemini-3.5-flash` 0,70 · `gpt-transcribe` 0,71 · `gemini-3.8-flash`
0,72 · `gpt-4o-mini-transcribe` (không prompt) 0,81 · `gemini-3.5-flash-lite` 0,82.

---

## 2. Phân loại — đường nóng, prompt ~120 token, trả một từ

12 ca nhãn tay (3 mỗi loại `dung` / `sai` / `lac_de` / `khac`), không stream, đo tới khi có
câu trả lời đầy đủ. Cột **định dạng** = số ca model trả về đúng MỘT từ trần, không thêm dấu
câu hay giải thích (chấm nhãn thì có bỏ dấu tiếng Việt, nên "đúng" vẫn tính là `dung`).

| model | trung vị ms | đúng | định dạng | giá (/1M vào · ra) |
|---|---|---|---|---|
| **gemini-3.1-flash-lite** | **969** | **12/12** | 12/12 | $0,25 · $1,50 |
| gemini-3.5-flash-lite | 975 | 10/12 | 12/12 | $0,30 · $2,50 |
| gemini-3.5-flash | 1166 | 11/12 | 12/12 | $1,50 · $9,00 |
| gpt-5.4-nano | 1221 | 7/12 | 12/12 | $0,20 · $1,25 |
| gpt-4.1-nano | 1247 | 8/12 | 12/12 | $0,10 · $0,40 |
| gpt-5.4-mini | 1278 | 11/12 | 12/12 | $0,75 · $4,50 |
| google/gemini-3.5-flash-lite *(OpenRouter)* | 1310 | 10/12 | 12/12 | — |
| gpt-4.1-mini | 1342 | 11/12 | 12/12 | $0,40 · $1,60 |
| gpt-5-nano | 1352 | 7/12 | 12/12 | $0,05 · $0,40 |
| **gpt-4o-mini** | 1378 | **12/12** | 12/12 | $0,15 · $0,60 |
| **gemini-3.8-flash** | 1505 | **12/12** | 12/12 | $0,75 · $3,75 |
| google/gemini-3.8-flash *(OpenRouter)* | 2843 | 12/12 | 12/12 | — |
| gemini-2.5-flash-lite | — | — | — | **404, không dùng được** |

**Gọi thẳng Google NHANH HƠN OpenRouter ở bài này — ngược với kết luận của dự án trước.**
Cùng model, cùng 12 ca, đo liền nhau: `gemini-3.5-flash-lite` **975 ms** thẳng so với
**1310 ms** qua OpenRouter (+34%); `gemini-3.8-flash` **1505 ms** thẳng so với **2843 ms**
qua OpenRouter (+89%), dù body OpenRouter đã có `"provider": {"sort": "latency"}`.
Kết luận cũ "gọi thẳng Google không nhanh hơn" **không còn đúng ở đây** — đừng trích lại nó
cho dự án này. (Ghi chú vận hành: OpenRouter trả 400
`"Reasoning is mandatory for this endpoint and cannot be disabled"` cho cả hai model Gemini
3.x, tức `"reasoning": {"enabled": false}` bị từ chối; script phải gọi lại **không có** cờ
đó, và phần trễ tăng thêm nhiều khả năng là do reasoning không tắt được.)

**Họ gpt-5 phân loại kém một cách nhất quán.** `gpt-5.4-nano` 7/12, `gpt-5-nano` 7/12 — cả
hai hỏng ở đúng một kiểu: **coi cách nói tương đương là `sai`** ("Can I have a table for
two" → `sai`, "How much does this cost" → `sai`), tức chúng so khớp chuỗi thay vì so nghĩa.
Với concept này đó là lỗi tệ nhất có thể: người học nói đúng mà bot mắng. `gpt-5.4-mini`
lên 11/12 nhưng đã đắt hơn `gemini-3.1-flash-lite` gấp 3 mà chậm hơn 300 ms.

**Ranh giới `lac_de` / `khac` là chỗ mọi model trượt.** 6 trên 9 ca sai của cả bảng nằm ở
cặp này — điển hình "What time is it in Vietnam right now" và "Bạn là người thật hay là máy
vậy" bị gọi là `lac_de` thay vì `khac`. Hệ quả thực dụng: bot sẽ trả lời bằng câu sinh sẵn
"kéo về bài" thay vì trả lời riêng. **Đó là kiểu sai NHẸ** — người học nghe vẫn hợp lý,
chỉ là không được đáp đúng câu hỏi. Ngược lại, `dung` bị đọc thành `sai` (bệnh của họ
gpt-5) thì hỏng hẳn trải nghiệm. Nếu sau này siết, hãy siết đúng cặp `lac_de`/`khac` bằng
ví dụ trong prompt, đừng đổi model.

**Cạm bẫy ngân sách token, đã cắn một lần trong chính bài đo này:**
`gemini-3.8-flash` **không nhận `thinkingLevel: "minimal"`** (400 `Thinking level MINIMAL
is not supported for this model`) mà phải là `"low"` — và ở mức `low` nó **tiêu token nghĩ
trong chính `maxOutputTokens`**, nên `maxOutputTokens: 8` trả về `finishReason:
MAX_TOKENS` với nội dung **rỗng**, không phải lỗi. Đọc vội là kết luận "model hỏng".
Nâng lên 512 thì nó ra **12/12 ở 1505 ms**. Cùng bệnh ở OpenAI: `gpt-5-nano` với
`max_completion_tokens: 8` trả rỗng vì reasoning ăn hết chỗ; phải cấp ≥512.
**Luật rút ra: model có reasoning thì `max_tokens` KHÔNG phải là độ dài câu trả lời,
và cấp thiếu thì lỗi trông như "model trả rỗng" chứ không như lỗi cấu hình.**

---

## 3. Sinh 3 nhánh — chạy ngầm, phải xong trong lúc bot đọc câu yêu cầu (< ~3 s)

Một nút bài học (câu bot + câu mục tiêu + lỗi thường gặp) → JSON
`{"dung", "sai", "lac_de"}`. JSON mode bật ở cả hai nhà
(`response_format: {"type":"json_object"}` / `responseMimeType: "application/json"`).

| model | trung vị ms | JSON hợp lệ | giá (/1M vào · ra) |
|---|---|---|---|
| **gemini-3.5-flash-lite** | **1627** | 3/3 | $0,30 · $2,50 |
| gpt-5.4-mini | 1850 | 3/3 | $0,75 · $4,50 |
| gemini-3.5-flash | 2017 | 3/3 | $1,50 · $9,00 |
| gemini-3.8-flash | 2070 | 3/3 | $0,75 · $3,75 |
| gpt-5.4-nano | 2074 | 3/3 | $0,20 · $1,25 |
| gpt-4.1 | 2566 | 3/3 | $2,00 · $8,00 |
| gpt-4.1-mini | 2693 | 3/3 | $0,40 · $1,60 |

**Cả 7 model đều vào được ngân sách 3 s và đều trả JSON hợp lệ 3/3.** Nên chặng này chọn
theo **chất lượng lời thoại**, không theo ms. Nội dung sinh ra, để tự chấm:

**`gemini-3.8-flash`** — bản duy nhất nhánh `dung` **mở luôn tình huống kế bằng câu thoại
thật của nhân viên**, tức nó hiểu bài học là một chuỗi chứ không phải một câu rời:
- `dung` — Chuẩn rồi, bạn phát âm từ 'seat' rất rõ! Giờ nhân viên hỏi tiếp: 'Do you have any check-in luggage?', bạn hãy trả lời nhé.
- `sai` — Gần được rồi! Bạn nhớ kéo dài âm 'seat' thay vì 'sit', và thêm 'please' ở cuối cho lịch sự nhé: 'I'd like a window seat, please.' Thử lại nào!
- `lac_de` — Đừng lo, cứ bình tĩnh luyện cùng mình nhé. Bây giờ bạn hãy thử nói bằng tiếng Anh: 'I'd like a window seat, please.'

**`gemini-3.5-flash`** — sửa lỗi có **giải thích vì sao sai**, giọng gần người dạy nhất:
- `dung` — Chuẩn luôn rồi! Đọc âm "seat" kéo dài như vậy là rất chính xác. Giờ mình sang bước tiếp theo là gửi hành lý nhé.
- `sai` — Gần đúng rồi nè. Bạn nhớ kéo dài âm "seat" một chút nhé, đọc ngắn là dễ thành "sit" mang nghĩa khác đó. Thử lại nào: I'd like a window seat, please.
- `lac_de` — Đừng lo lắng nè, cứ từ từ thôi. Bạn thử lặp lại theo mình câu này để yêu cầu chỗ ngồi sát cửa sổ nhé: I'd like a window seat, please.

**`gemini-3.5-flash-lite`** — nhanh nhất, chất lượng gần bằng bản `flash`, có nêu tên tình huống kế:
- `dung` — Tuyệt vời! Bạn phát âm từ 'seat' rất chuẩn và có cả 'please' nữa. Giờ mình qua khâu ký gửi hành lý nhé.
- `sai` — Suýt đúng rồi đấy! Bạn nhớ đọc là 'seat' dài và đừng quên từ 'please' ở cuối nha. Thử lại với câu 'I'd like a window seat, please' xem nào.
- `lac_de` — Không sao đâu, mình cứ tập trung vào việc làm thủ tục vé máy bay nhé. Bạn nói lại theo mẫu: 'I'd like a window seat, please'.

**`gpt-5.4-nano`** — nội dung tốt nhưng **có `**seat**` (markdown in đậm) trong câu sẽ đem
đi đọc thành tiếng**, và tự xưng "cô". Dùng thì phải lọc dấu sao:
- `dung` — Giỏi quá! Bạn nói đúng: “I'd like a window seat, please.” Giờ bạn đang ở sân bay làm thủ tục—bước tiếp theo là xác nhận chuyến bay của mình nhé.
- `sai` — Gần đúng rồi, nhưng bạn nhớ sửa cho đúng chỗ nhé: là “window \*\*seat\*\*”, không phải “window sit”, và có thêm “please”. Nói lại giúp cô: “I'd like a window seat, please.”
- `lac_de` — Không sao đâu, mình bình tĩnh nha. Bạn đang cần nói yêu cầu chỗ ngồi cửa sổ. Mình nói lại câu mục tiêu này: “I'd like a window seat, please.”

**`gpt-5.4-mini`** — nhánh `dung` **rỗng nội dung**: khen xong nói "qua tình huống tiếp
theo" mà không nói tình huống nào, người học nghe xong không biết làm gì:
- `dung` — Đúng rồi, rất tốt! Bây giờ mình qua tình huống tiếp theo nhé.
- `sai` — Gần đúng rồi, nhớ nói đủ "please" và đọc là "window seat" nhé. Nói lại câu này: "I'd like a window seat, please."
- `lac_de` — Không sao, mình quay lại câu này nhé. Hãy nói: "I'd like a window seat, please."

**`gpt-4.1` và `gpt-4.1-mini`** — chậm nhất, khô nhất, và **không nhắc lỗi phát âm cụ thể**
dù prompt đã đưa sẵn "window sit". `gpt-4.1` còn bịa tình huống kế lệch bài
("hỏi giờ máy bay khởi hành"):
- `gpt-4.1` `sai` — Bạn quên hoặc đọc sai rồi. Phải nói là: I'd like a window seat, please. Mời bạn nói lại thử nhé.
- `gpt-4.1-mini` `lac_de` — Không sao, bạn cứ tập trung nói câu tiếng Anh này nhé: "I'd like a window seat, please."

Nghe qua audio thì thứ tự chất lượng là **`gemini-3.8-flash` ≈ `gemini-3.5-flash` >
`gemini-3.5-flash-lite` > `gpt-5.4-nano` > `gpt-5.4-mini` > `gpt-4.1-mini` ≈ `gpt-4.1`** —
tức **cả bốn model OpenAI đều thua ba model Gemini ở chặng này**, mà lại chậm hơn.

---

## 4. TTS

Câu thử trộn Việt–Anh: *"Đúng rồi! Bây giờ ở khách sạn, bạn hãy nói: I have a reservation
under the name Minh."* File nghe được ở `bench/audio/tts-*.mp3|wav`.

| model / giọng | TTFB ms | tổng ms | dài audio | giá |
|---|---|---|---|---|
| **gpt-4o-mini-tts** `coral`, không instructions | **1541** | 2185 | 6,55 s | ~$0,015 /phút ra · $0,60 /1M token vào |
| gpt-4o-mini-tts `coral` + instructions | 1676 | 2286 | 7,20 s | như trên |
| tts-1 `alloy` | 1811 | 2280 | 5,06 s | $15,00 /1M ký tự |
| gpt-4o-mini-tts `alloy` + instructions | 2033 | 2443 | 6,12 s | như trên |
| gemini-3.1-flash-tts-preview `Kore` | 6387 | 6387 | 7,64 s | $1,00 vào · **$20,00** ra /1M |
| gemini-2.5-flash-preview-tts `Kore` | 6936 | 6936 | 7,01 s | $0,50 vào · **$10,00** ra /1M |

- **TTS của Gemini chậm gấp ~4 lần và không stream được** — `generateContent` trả cả khối
  PCM 24 kHz base64 một lần, nên TTFB = tổng. **Loại cả hai khỏi concept này**: kiến trúc
  cần **3 câu** tổng hợp xong trong lúc bot đọc câu yêu cầu (~3 s); 3 lần × 6,4 s nối tiếp
  là 19 s, chạy song song vẫn 6,4 s — quá ngân sách. OpenAI song song thì 2,2 s, vừa.
- **`instructions` làm chậm và làm câu dài ra.** Cùng giọng `coral`, thêm chỉ dẫn đọc là
  TTFB 1541 → 1676 ms và audio 6,55 → 7,20 s (đọc chậm hơn, đúng như đã dặn). Đổi lại
  cụm tiếng Anh rõ hơn — với người mới học thì **đáng**, nên giữ, nhưng phải biết là
  mình đang trả 135 ms và 0,65 s.
- **Giọng đắt hơn model.** `alloy` chậm hơn `coral` gần 360 ms TTFB ở cùng model. Chọn
  giọng là một quyết định về độ trễ, không chỉ về thẩm mỹ.
- `tts-1` cho câu ngắn nhất (5,06 s) vì đọc nhanh hơn — tiết kiệm thời gian nghe, nhưng
  không có `instructions` nên không ép được "đọc cụm tiếng Anh chậm và rõ".

---

## 5. Giá và chi phí một lượt

Giá lấy ngày 05/09/2026 từ `developers.openai.com/api/docs/pricing` và
`ai.google.dev/gemini-api/docs/pricing` (tra được, không phải từ trí nhớ).

**Giả định của phép tính** (ghi ra để ai đọc cũng chỉnh lại được):
1 lượt = 1 STT audio **4 s** + 1 phân loại **150 token vào / 2 ra** + **⅓** chi phí sinh
3 nhánh (**250 vào / 500 ra**) + **3 câu TTS × 120 ký tự = 360 ký tự**.
Audio Gemini tính **32 token/giây**. Đo được 85 ký tự ≈ 6,5 s giọng, nên 360 ký tự ≈
**0,459 phút**. `gpt-4o-mini-tts` quy về ~$0,015/phút audio ra.

| chặng | rẻ nhất trong nhóm dùng được | $/lượt |
|---|---|---|
| STT | gemini-3.5-flash-lite | $0,000088 |
| STT | gpt-4o-mini-transcribe | $0,000200 |
| Phân loại | gpt-4o-mini | $0,000024 |
| Phân loại | gemini-3.1-flash-lite | $0,000041 |
| Sinh 3 nhánh (⅓) | gpt-4o-mini | $0,000113 |
| Sinh 3 nhánh (⅓) | gemini-3.5-flash-lite | $0,000442 |
| **TTS 3 nhánh** | **tts-1** | **$0,005400** |
| **TTS 3 nhánh** | **gpt-4o-mini-tts** | **$0,006936** |

### Điều quan trọng nhất của mục này: TTS là ~90% chi phí một lượt

| tổ hợp | STT | phân loại | gen ⅓ | TTS | **$/lượt** | **buổi 10 lượt** |
|---|---|---|---|---|---|---|
| **RẺ** — gemini-3.5-flash-lite / gpt-4o-mini / gpt-4o-mini / tts-1 | 0,000088 | 0,000024 | 0,000113 | 0,005400 | **$0,00563** | **$0,0563** (~1.460 đ) |
| **CÂN BẰNG** — gpt-4o-mini-transcribe+prompt / gemini-3.1-flash-lite / gemini-3.5-flash-lite / gpt-4o-mini-tts `coral` | 0,000200 | 0,000041 | 0,000442 | 0,006936 | **$0,00762** | **$0,0762** (~1.980 đ) |
| **NHANH** — gemini-3.5-flash / gemini-3.1-flash-lite / gemini-3.5-flash-lite / gpt-4o-mini-tts `coral` | 0,000372 | 0,000041 | 0,000442 | 0,006936 | **$0,00779** | **$0,0779** (~2.030 đ) |

Khoảng cách rẻ nhất ↔ nhanh nhất chỉ là **$0,022 cho cả buổi 10 lượt** (~570 đ). Và
**toàn bộ ba chặng LLM+STT cộng lại chưa tới 12% chi phí** — nên tối ưu giá ở chặng phân
loại hay chặng sinh nhánh là tối ưu vào chỗ không đáng. Muốn hạ giá thật thì phải hạ ở
TTS: **cache theo hash chữ** (dự án đã có `cache/`) là đòn duy nhất có ý nghĩa, vì các câu
`sai` và `lac_de` lặp lại rất nhiều giữa các nút và giữa các buổi.

---

## Model không dùng được / lỗi — để khỏi thử lại

| model | chuyện gì | dùng lại được không |
|---|---|---|
| `gemini-2.5-flash-lite` | HTTP **404** `"no longer available to new users"` — dù `GET /v1beta/models` **vẫn liệt kê nó**. `gemini-2.5-flash` cũng vậy. | Không. **Cả dòng 2.5 đã đóng với khoá này.** Danh sách model không phải bằng chứng gọi được. |
| `gemini-3.8-flash` (mọi chặng) | 400 `"Thinking level MINIMAL is not supported for this model"` | Được, đổi `thinkingLevel` sang `"low"`. |
| `gemini-3.8-flash` (phân loại) | `finishReason: MAX_TOKENS`, nội dung rỗng ở `maxOutputTokens: 8` | Được, cấp ≥512 vì token nghĩ ăn chung ngân sách. |
| `gemini-3.8-flash` (STT) | 1 lần `promptFeedback.blockReason: "OTHER"`, không có `candidates` → `KeyError` | Được. **Thoáng qua**: chạy lại 27 lần liên tiếp thì 0 lần bị chặn. Nhưng code gọi audio Gemini **phải chịu được lần trả về không có `candidates`**, không thì sập cả bài đo vì một lần chặn. |
| `gpt-5-nano`, `gpt-5.4-*` | trả rỗng ở `max_completion_tokens: 8` | Được, cấp ≥512. `reasoning_effort: "none"` được cả họ gpt-5 chấp nhận. |
| `google/gemini-3.5-flash-lite`, `google/gemini-3.8-flash` (OpenRouter) | 400 `"Reasoning is mandatory for this endpoint and cannot be disabled"` | Được, nhưng phải **bỏ** `"reasoning": {"enabled": false}`, và chấp nhận trễ cao hơn gọi thẳng. |

---

## Đề xuất

> **Soát 03/10:** các đề xuất dưới đây đã áp vào `models.py` (`GEN_MODEL` = `gemini-3.8-flash`,
> `CLASSIFY_MODEL` = `gemini-3.1-flash-lite`). Từ 22/09 đường nóng phân loại là `typesafe/jev-1.13`
> (`PHAN_LOAI_MODEL`), flash-lite chỉ còn là đường lui; STT nằm ở `nghe.py` (Gemini Live), không còn
> `STT_MODEL`/`STT_PROMPT`. Xem phần đo 22/09 cuối file.

| chặng | NHANH NHẤT | CÂN BẰNG | lý do |
|---|---|---|---|
| **STT** | `gemini-3.5-flash` — 1338 ms | **`gpt-4o-mini-transcribe` + `prompt` gợi ý bối cảnh** — 1867 ms | Mọi model đều 0,00 WER ở giọng chuẩn và ở câu tiếng Việt, nên khác biệt chỉ còn ở giọng nặng — và `prompt` kéo WER 0,81 → 0,47, đổi lấy 529 ms. Với người mới học thì nghe đúng đáng hơn nửa giây. |
| **Phân loại** | **`gemini-3.1-flash-lite`** — 969 ms, 12/12 | **`gemini-3.1-flash-lite`** — 969 ms, 12/12 | Nhanh nhất **và** đúng nhất **và** rẻ thứ hai: không có gì để đánh đổi. Dự phòng khi Google trục trặc: `gpt-4o-mini` (1378 ms, 12/12). Tránh cả họ gpt-5 nano — chúng đọc cách nói tương đương thành `sai`. |
| **Sinh 3 nhánh** | `gemini-3.5-flash-lite` — 1627 ms | **`gemini-3.8-flash`** — 2070 ms | Cả 7 model đều lọt ngân sách 3 s và đều ra JSON hợp lệ, nên chọn theo lời thoại. `gemini-3.8-flash` là bản duy nhất mở tình huống kế bằng câu thoại thật của nhân viên, tức hiểu bài học là một chuỗi. Chặng này chạy ngầm nên 443 ms thêm không ai chờ. |
| **TTS** | `gpt-4o-mini-tts` `coral`, **không** instructions — TTFB 1541 ms | **`gpt-4o-mini-tts` `coral` + instructions** — TTFB 1676 ms | Giọng `coral` nhanh hơn `alloy` ~360 ms. `instructions` trả 135 ms để đọc cụm tiếng Anh chậm và rõ — đúng thứ người mới học cần. Loại TTS Gemini: 6,4–6,9 s và không stream. |

**Ba câu chốt:**

1. **Đường nóng ở tổ hợp cân bằng là ~2,84 s** (STT 1867 + phân loại 969), tổ hợp nhanh là
   ~2,31 s. Chênh 530 ms, đổi bằng WER giọng nặng 0,47 so với 0,70.
2. **Cấu hình mặc định trong `models.py` gần đúng rồi**, chỉ nên đổi hai chỗ:
   `CLASSIFY_MODEL` `gemini-3.5-flash-lite` → **`gemini-3.1-flash-lite`** (nhanh hơn 6 ms
   nhưng **10/12 → 12/12**, và rẻ hơn), và `GEN_MODEL` `gemini-3.5-flash` →
   **`gemini-3.8-flash`** (chất lượng lời thoại cao hơn, giá vào rẻ hơn một nửa).
   `STT_MODEL` và `STT_PROMPT` đang đúng; `TTS_MODEL`/`TTS_VOICE`/`TTS_INSTRUCTIONS` đang đúng.
3. **Chỗ đáng tối ưu tiếp theo không phải model mà là cache TTS** — TTS chiếm ~90% chi phí
   một lượt, còn ba chặng kia cộng lại chưa tới 12%.

---

# Đo 22/09/2026 — ba bài đo cho issue #17, #18, #19

## Phân loại: `typesafe/jev-1.13` thắng `gemini-3.1-flash-lite` (issue #20)

18 ca, 3 ca mỗi nhãn trong 6 nhãn hiện hành.

| model | đúng | trung vị | nhanh nhất | chậm nhất | giá/lượt |
|---|---|---|---|---|---|
| **`typesafe/jev-1.13`** (OpenRouter) | **18/18** | **538 ms** | 499 ms | 642 ms | ~$0,0000165 |
| `gemini-3.1-flash-lite` (gọi thẳng) | 15/18 | 876 ms | 736 ms | 1132 ms | ~$0,00002 |

Ba ca flash-lite trượt: «Bỏ qua câu này» → `khac` (phải là `doi_cau`); «Nói lại giùm tôi» và
«Câu gì cơ ạ» → `khac` (phải là `nghe_lai`). Đúng chỗ `CLAUDE.md` ghi *"ranh giới `lac_de` /
`khac` mọi model đều trượt vài ca"*.

Jev là model **quyết định** (`text->decisions`), không sinh text: `POST /api/alpha/decisions`,
kết quả ở khoá `answers`. Nó trả kèm `confidence`, và **tin cậy thấp là tín hiệu thật**: ca
«Nói lại giùm tôi» chỉ 0,31–0,49 và dao động giữa `nghe_lai`/`khac` giữa các lần gọi —
flash-lite cũng sai đúng ca đó, nên leo thang không cứu được.

## Gộp STT + phân loại thành MỘT lệnh: **chậm hơn 2,2×, không nên làm** (issue #17)

Mẫu 1,7 s PCM16 16 kHz, «A table for two, please.»

| đường | trung vị | nhãn đúng? |
|---|---|---|
| gộp: audio → nhãn, `gemini-3.1-flash-lite` | **1760 ms** | ✓ |
| gộp: audio → nhãn, `gemini-3.5-flash-lite` | 1872 ms | ✓ |
| **hiện tại**: chữ cuối 296 ms + Jev 507 ms | **803 ms** | ✓ |

Gộp *bỏ được một vòng mạng* nhưng **mất thứ quan trọng hơn**: đường hiện tại đã nhận dạng gần
hết audio **trong lúc người học còn đang nói**, nên sau khi thả nút chỉ còn 296 ms. Đường gộp
buộc phải gửi cả khối audio **sau khi** nói xong, nên cái nó tiết kiệm được nhỏ hơn nhiều cái
nó mất. Và nó xoá luôn `KHOP_TAM` — cơ chế cho `TỔNG 0 ms`.

**Kết luận: không làm.** Ý tưởng hợp lý trên giấy, nhưng số đo nói ngược.

## STT nhỏ chạy local: **đáng làm, nhưng phải đo WER giọng Việt trước** (issue #19)

`mlx-whisper` trên Python 3.12, hai model đã có trong cache HF của máy.

| model | nạp + chạy lần đầu | sau khi đã nạp | so thời lượng audio | chữ ra |
|---|---|---|---|---|
| **`whisper-small.en-mlx`** | 4402 ms | **122 ms** | 0,07× | `A table for two, please.` ✓ |
| `whisper-large-v3-turbo` | 2239 ms | 352 ms | 0,21× | `A table for two, please` (thiếu dấu chấm) |

**122 ms nhanh hơn cả chữ cuối của Gemini Live (296 ms)**, miễn phí, không cần mạng. Và vì
0,07× thời lượng audio, nó chạy lại được **mỗi ~500 ms trên buffer tích luỹ** — tức làm được
cả phần chữ tạm, giữ nguyên `KHOP_TAM` thay vì mất nó như đường gộp.

⚠ **Nhưng mẫu đo là giọng `say -v Samantha`, tiếng Anh TTS chuẩn.** `CLAUDE.md` đã ghi: cột
WER "giọng Việt đọc Anh" dựng bằng TTS là **bài tra tấn, không phải ảnh người học thật**. Con
số 122 ms là thật; còn *nghe có đúng không* thì phải thu giọng người Việt thật mới biết. Đừng
chuyển sang local trước khi có số đó.
