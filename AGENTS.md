# AGENTS.md — AiiRob (dulich-mvp)

> **Tài liệu ngữ cảnh và quy chuẩn cốt lõi dành cho AI Agent (Antigravity).**
> File này được Antigravity nạp tự động khi bắt đầu làm việc trong workspace `AiiRob`.

> ⚠ **Từ 08/10/2026 (#153): máy chủ AiiRob KHÔNG gọi AI nào** (không LLM/TTS/STT, không khoá API).
> Trang học giọng nói `/hoc`, `/ws`, `engine.py`, `nghe.py`, `models.py`, `keys.py` đã gỡ. Học viên và
> giáo viên dùng AI của CHÍNH HỌ qua MCP (`/mcp`, `/mcp-soan`). Mục 1 bên dưới là **tài liệu lịch sử**.
> Đọc `CLAUDE.md` mục "AiiRob CHỈ MCP" trước khi sửa mã.

---

## 1. Cốt Lõi Dự Án & Concept "Suy Đoán Trước" (0 ms Hot Path)

Dự án chứng minh concept: **Suy đoán trước (Speculative Execution)** để đạt phản hồi giọng nói tức thì (**0–3 ms**) cho học viên.

1. **Cơ chế suy đoán trước:**
   - Trong lúc Bot đang đọc câu yêu cầu/mở bài (~3s), Server đã gọi LLM sinh sẵn 3-4 nhánh đáp (`dung`, `sai`, `lac_de`, `sai2`) **và tổng hợp sẵn Audio (TTS)** cho tất cả các nhánh.
   - Khi học viên nói xong, đường nóng (Hot path) chỉ còn **STT + Phân loại/Khớp chuỗi** → Phát ngay audio đã sinh sẵn.
2. **STT Streaming trên Gemini Live:**
   - Audio đẩy liên tục lên kênh Gemini Live (`gemini-3.5-transcribe-live`, `BidiGenerateContent`) theo từng chunk PCM16 16kHz trong lúc học viên đang nói.
   - Nếu chữ tạm khớp `muc_tieu` thì kích hoạt ngay `KHOP_TAM` (không cần chờ kết thúc câu).
3. **Kiến trúc Server:**
   - Single Backend trên Vercel (`api/index.py`), ASGI (Starlette), chạy local qua `uvicorn server:app`.
   - Phục vụ cùng lúc: Trang học viên (`/hoc`), Admin (`/admin`), WebSocket học (`/ws`), WebSocket Admin (`/ws-admin`), MCP Server (`/mcp` + OAuth cho ChatGPT plugin/widget).
   - Kho dữ liệu (`kho.py`): Chế độ Redis Upstash (`sin1`) hoặc JSON file local.

---

## 2. Bản Đồ Tài Liệu Đặc Tả (`specs/`)

Khi phát triển tính năng hoặc sửa lỗi, **bắt buộc đối chiếu các tài liệu đặc tả** sau:

| File đặc tả | Nội dung chính |
|---|---|
| [specs/00-README.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/00-README.md) | Chỉ mục, quy ước mã hiệu (`EP`, `US`, `FR`, `BR`, `AL`) |
| [specs/01-product-vision.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/01-product-vision.md) | Tầm nhìn, Personas học viên & Admin |
| [specs/02-epics-and-user-stories.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/02-epics-and-user-stories.md) | 8 Epics & 20 User Stories chi tiết kèm Story Points |
| [specs/03-functional-requirements.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/03-functional-requirements.md) | 22 FRD + 12 Business Rules (`BR-01` → `BR-12`) |
| [specs/04-non-functional-requirements.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/04-non-functional-requirements.md) | 18 NFRs (Độ trễ, bảo mật, Vercel Hobby 300s timeout) |
| [specs/05-system-architecture.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/05-system-architecture.md) | Kiến trúc hệ thống, sơ đồ luồng WebSocket & Gemini Live |
| [specs/06-data-model.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/06-data-model.md) | Schema 10 thực thể JSON (Sản phẩm, Tiến độ, Lượt học, Khối...) |
| [specs/07-api-contracts.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/07-api-contracts.md) | Hợp đồng WebSocket `/ws`, `/ws-admin`, MCP Tools (26 tools) |
| [specs/08-sprint-backlog.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/08-sprint-backlog.md) | Sprint Backlog SP01–SP06, Retrospective & Roadmap |
| [specs/09-definition-of-done.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/09-definition-of-done.md) | DoR, DoD & Ma trận kiểm thử |
| [specs/10-glossary.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/10-glossary.md) | Thuật ngữ chuyên môn (`KHOP_TAM`, `suy_doan`, `on_bu`...) |
| [specs/11-risk-register.md](file:///d:/AiiCafe_AiiXX/AiiRob/specs/11-risk-register.md) | Sổ bộ rủi ro & giải pháp giảm thiểu |

---

## 3. Các Quy Tắc Sống Còn & Cổng Chặn (Must-Follow Rules)

1. **Luật cổng chặn `soan.kiem()`:**
   - Lời thoại `bot` **bắt buộc phải chứa nguyên văn `muc_tieu`**. Nếu không, 4 audio sinh sẵn sẽ vô dụng và học viên không biết phải nói gì.
   - Mọi thao tác `sua_nut`, `xuat_ban`, và chấp nhận chấm oan đều phải đi qua cổng kiểm này.
2. **BR-05 (10 Khối Master Prompt - `khoi.py`):**
   - `HARD_CONSTRAINTS` và `SAFETY` bắt buộc `LOCK`. Cấp sản phẩm ghi đè sẽ bị bỏ qua kèm thông báo lỗi rõ ràng.
3. **BR-12 (Điều phối 8 Giai đoạn S1→S8 - `giai_doan.py`):**
   - Chỉ bật khi giáo trình có khai báo `giai_doan`.
   - Bot không tự quyết nhảy giai đoạn (do `DieuPhoi.xong_nut()` quyết định).
   - **S7 không bao giờ bị cắt**. Buổi học không qua S7 thì `hop_le() == False` → không đánh dấu hoàn thành, bắn cảnh báo `AL-B11`.
4. **Quy tắc rẽ nhánh & Ôn bù (`luat.py`):**
   - `CHEN_ON` quay lại nút đã có (không dựng nút mới để tận dụng cache audio).
   - Nút ôn bù dùng `_ke_ghi_de` để đọc đúng câu kế tiếp thay vì đọc câu bên cạnh.
   - Trần lặp phải đếm theo **nút ĐƯỢC CHÈN**, không đếm theo nút vừa xong.
5. **Ghim bản (`ban`):**
   - Khi xuất bản: Lưu snapshot vào `du_lieu/ban/<ma>__<n>.json` trước rồi mới tăng `ban`.
   - Tiến độ học viên ghim số bản cho đến khi học xong bài.
6. **Không dùng REST POST cho `/admin`:**
   - Admin giao tiếp qua WebSocket `/ws-admin` vì `websockets.http11.Request` không đọc body request.
7. **Định danh học viên:**
   - Dùng `id` (chuỗi chuẩn hoá qua `kho.an_toan()`), không dùng tên hiển thị làm khoá. Mã mời (`ma_moi`) ánh xạ `MÃ` → `ID`.

---

## 4. Kiến Trúc Khoá Học Kiến Thức & Widget MCP (`hoc-kien-thuc`)

- **Phân công trách nhiệm:**
  - **Hệ thống (`dao_dien.py`):** Quyết định HỌC GÌ, KHI NÀO (mở nút nào, đổi phương pháp khi sai 2 lần liên tiếp, Leitner).
  - **ChatGPT / MCP Widget:** Quyết định DẠY THẾ NÀO (render giao diện từ bộ khối phương pháp qua widget `ui://aiirob/hoc-v1.html` và `ui://aiirob/tien-do-v2.html`).
- **Phân tách Chấm và Lưu:**
  - `check_answer` (Tool đọc): Kiểm tra câu trả lời, không yêu cầu xác nhận.
  - `save_progress` (Tool ghi): Lưu tiến độ sau khi hoàn thành.
- **Xử lý "Con không biết" / Cần giúp (`can_giup.py`):**
  - Trả về `can_giup` kèm gợi ý `huong_dan`, không coi là lỗi hệ thống nhưng tính chưa đạt để đổi phương pháp/ôn tập.

---

## 5. Cạm Bẫy Kỹ Thuật Đã Đo & Giải Quyết (Gotchas & Benchmarks)

- **Gemini Thinking Tokens:**
  - Dòng Gemini 3.x dùng `thinkingLevel` (`low` cho `gemini-3.8-flash`), không dùng `thinkingBudget: 0`.
  - Token suy nghĩ dùng chung `maxOutputTokens` → Luôn cấp `maxOutputTokens >= 512` để tránh output rỗng với `MAX_TOKENS`.
- **Gọi trực tiếp Google vs OpenRouter:**
  - Hot path gọi thẳng Google AI Studio (`keys.py` ưu tiên `x-goog-api-key`). OpenRouter chỉ dùng cho tác vụ admin offline (sinh bài, dịch nháp).
- **Vercel Hobby 300s WebSocket Disconnect:**
  - Client tự động kết nối lại và gửi `bat_dau` với `tiep: true` và `noi_lai: true`.
  - Server khôi phục phiên từ `buoi_tu` trong tiến độ (`kho.lich_su_buoi`) mà không reset về nút 0.
- **Redis Upstash Region:**
  - Phải đặt ở **`sin1`** (Singapore) để PING ~2ms. Tuyệt đối không để mặc định `iad1` (Mỹ, PING ~220ms phá vỡ 0ms latency).
- **Chrome Headless Audio:**
  - Headless Chrome không trigger được `ended` audio tự động → Muốn test giọng nói, inject trực tiếp PCM16 vào `/ws`.

---

## 6. Môi Trường & Khởi Chạy

### Biến môi trường quan trọng (`.env`):
```env
DULICH_KHO=redis                       # hoặc để trống để dùng JSON file local
KV_REST_API_URL=...                    # Upstash Redis URL (sin1)
KV_REST_API_TOKEN=...                  # Upstash Redis Token
GOOGLE_API_KEY=...                     # Google Gemini API Key
OPENAI_API_KEY=...                     # OpenAI API Key (dành cho TTS & ChatGPT Plugin)
OPENROUTER_API_KEY=...                 # OpenRouter Key (dành cho soạn bài admin)
ADMIN_MAT_KHAU=...                     # Mật khẩu truy cập /admin
BASE_URL=https://aiirob.aiilab.vn      # Base URL triển khai
BI_MAT=...                             # Khóa bí mật ký JWT OAuth
ADMIN_DUNG_LLM=1                       # Bật chức năng sinh bài qua LLM ở Admin
```

### Lệnh chạy:
```bash
# Chạy server local (Starlette ASGI)
uvicorn server:app --host 0.0.0.0 --port 8000 --reload

# Chạy test suite (khi môi trường python có pytest)
pytest -v
pytest test_engine.py
pytest test_kien_thuc.py
pytest test_soan_mcp.py
```
