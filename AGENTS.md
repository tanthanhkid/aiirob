# AGENTS.md — AiiRob (dulich-mvp)

> **Tài liệu ngữ cảnh và quy chuẩn cốt lõi dành cho AI Agent (Antigravity).**
> File này được Antigravity nạp tự động khi bắt đầu làm việc trong workspace `AiiRob`.

> ⚡ **HIỆN TRẠNG (Từ 08/10/2026 - #153):**
> Máy chủ AiiRob **HOÀN TOÀN KHÔNG GỌI AI NỘI BỘ** (không LLM, không TTS, không STT, không tốn API key ở server).
> - Backend đóng vai trò **Bộ điều phối (Director), Kho dữ liệu & Công cụ thẩm định (Validation/Grading Engine)**.
> - Toàn bộ tác vụ giảng dạy, hội thoại giọng nói/văn bản do **AI của chính người dùng** (ChatGPT, Claude, Cursor) đảm nhiệm thông qua giao thức MCP (`/mcp` cho học viên, `/mcp-soan` cho giáo viên).
> - **Đổi 20/10/2026:** học CHÍNH là trang học ngay trong app phụ huynh (`hoc_app.py` chấm không AI + `gia_su.py` máy chủ gọi LLM, giả lập khi thiếu `LLM_API_KEY`); MCP thành đường phụ. Xem `docs/HOC-TRONG-APP.md`. Ngoại lệ thứ hai: `ai_danh_gia.py` (Premium).
> - **Thứ ba (15/12/2026):** `giong_noi.py` — giọng đọc / nghe AIVE (TTS, STT). **Thứ tư (16/12/2026, #235):** `hoi_thoai.py` — trò chuyện AI ở S6 và khoá gói bằng LLM AIVE `L1`, CHỈ Premium, cờ `HOI_THOAI_BAT`. S1–S5, S7–S8 và MCP vẫn chấm khớp chuỗi.

---

## 1. Kiến Trúc Hai Dòng Khóa Học

### A. Khóa Luyện Nói (`kieu = "luyen_noi"` hoặc mặc định)
- **Cơ chế buổi học:** Chia theo khuôn **8 Giai đoạn S1→S8** ([`khuon_buoi.py`](file:///d:/AiiCafe_AiiXX/AiiRob/khuon_buoi.py)).
- **Luồng học:**
  1. LLM gọi `start_lesson` ➔ Nhận kịch bản buổi (`nut[]`), lời mở buổi `mo_buoi`, `master_prompt` và `cach_day`.
  2. Mỗi nút: Bot đọc lời dẫn `bot` (chứa nguyên văn `muc_tieu`) ➔ Học viên phát âm ➔ LLM gọi `check_answer` (chấm qua giải thuật chuỗi, không lưu).
  3. Khi đạt đủ 3 câu hoặc hết buổi (`luu_ngay: true` / `het_bai: true`): LLM gọi `save_progress` để lưu tiến độ.
  4. Hết S8 là hết buổi ➔ LLM tự chấm rubric qua `submit_session_review` và hẹn buổi sau.

### B. Khóa Kiến Thức (`kieu = "kien_thuc"`)
- **Cơ chế:** Điều phối qua [`dao_dien.py`](file:///d:/AiiCafe_AiiXX/AiiRob/dao_dien.py) và cấu trúc kiến thức [`kien_thuc.py`](file:///d:/AiiCafe_AiiXX/AiiRob/kien_thuc.py).
- **Giao diện:** Tương tác trực tiếp trên Widget MCP (`ui://aiirob/hoc-v1.html`).
- **Luồng học:**
  1. LLM gọi `get_step` để lấy nút đang mở và phương pháp dạy (Học qua ví dụ, Tự nghiệm, Tình huống...).
  2. LLM gọi `render_page` đúng 1 lần cho mỗi nút để dựng trang kèm các điểm kiểm (`diem_kiem`).
  3. Học viên làm bài trực tiếp trên Widget ➔ Widget gửi tín hiệu về chat ➔ LLM nhận xét và chuyển bước.

---

## 2. Kiến Trúc Phân Tầng Prompt (10 Khối Ngữ Nghĩa - [`khoi.py`](file:///d:/AiiCafe_AiiXX/AiiRob/khoi.py))

Prompt giảng dạy được phân tầng rõ rệt:
1. **Phân tầng Luồng thực thi (Execution Hierarchy):**
   - **Tầng 0 (Instructions):** [`HUONG_DAN`](file:///d:/AiiCafe_AiiXX/AiiRob/mcp_hoc.py#L96) — Khai báo vai trò hệ thống khi LLM kết nối MCP.
   - **Tầng 1 (Sư phạm):** [`CACH_DAY`](file:///d:/AiiCafe_AiiXX/AiiRob/mcp_hoc.py#L69) / [`CACH_DAY_KT`](file:///d:/AiiCafe_AiiXX/AiiRob/mcp_hoc.py#L79) — Quy tắc ứng xử khi đúng/sai, trần sai 3 lần, cách gọi tool.
   - **Tầng 2 (Master Prompt / Chính sách):** Ghép từ 10 khối ngữ nghĩa qua `khoi.thanh_van()`.
   - **Tầng 3 (Kịch bản thời gian thực):** `nut[]`, `mo_buoi`, hoặc `pha[]`, `diem_kiem[]`.

2. **Phân tầng Kế thừa Cấu hình (Inheritance Hierarchy):**
   - **L1 (Nhóm khóa học - `du_lieu/nhom/`):** Khai báo các khối chung của cả nhóm sản phẩm.
   - **L2 (Sản phẩm - `du_lieu/san_pham/`):** Ghi đè (`OVERRIDE`) hoặc kế thừa (`INHERIT`).
   - **10 Khối ngữ nghĩa chuẩn hóa:** `ROLE` ➔ `OBJECTIVE` ➔ `SCOPE` ➔ `PEDAGOGY` ➔ `TONE` ➔ `LANGUAGE_POLICY` ➔ `HARD_CONSTRAINTS` ➔ `FALLBACK` ➔ `SAFETY` ➔ `OUTPUT_CONTRACT`.
   - **Quy tắc BR-05:** Khối `HARD_CONSTRAINTS` và `SAFETY` bắt buộc `LOCK` từ cấp L1. Cấp L2 không được ghi đè (nếu cố tình ghi đè sẽ bị `khoi.hop_nhat()` bỏ qua).

---

## 3. Các Quy Tắc Sống Còn & Cổng Chặn (Must-Follow Rules)

1. **Luật cổng chặn `soan.kiem()`:**
   - Lời thoại `bot` **bắt buộc phải chứa nguyên văn `muc_tieu`**. Nếu không, học viên không biết phải nói gì và hệ thống khớp câu sẽ sai lệch.
   - Mọi thao tác soạn bài, sửa nút, xuất bản đều phải qua cổng kiểm này.
2. **Phân tách Chấm (`check_answer`) và Lưu (`save_progress`):**
   - `check_answer`: Tool Đọc (`read_only`), chấm điểm nhanh bằng chuỗi, tuyệt đối không ghi dữ liệu.
   - `save_progress`: Tool Ghi (`idempotent`), lưu mảng các câu đạt/chưa đạt vào cơ sở dữ liệu.
3. **BR-12 (Điều phối 8 Giai đoạn S1→S8 - `khuon_buoi.py` / `giai_doan.py`):**
   - Không tự ý cắt bỏ giai đoạn S7 (Ôn tập chủ đề). Buổi học phải đi qua S8 để kết thúc trọn vẹn.
4. **Bảo toàn Số bản Xuất bản (`ban`):**
   - Khi xuất bản: Lưu snapshot vào `du_lieu/ban/<ma>__<n>.json` trước rồi mới tăng `ban`. Tiến độ học viên được ghim số bản cho đến khi học xong bài.
5. **Định danh học viên:**
   - Luôn chuẩn hóa id bằng `kho.an_toan()`. Mã mời (`ma_moi`) ánh xạ `MÃ` ➔ `ID`.

---

## 4. Cấu Trúc Mã Nguồn Chính

| Module | Chức năng chính |
|---|---|
| [`server.py`](file:///d:/AiiCafe_AiiXX/AiiRob/server.py) | Điểm khởi chạy Starlette ASGI, định tuyến `/mcp`, `/mcp-soan`, `/oauth`, OAuth PKCE. |
| [`mcp_hoc.py`](file:///d:/AiiCafe_AiiXX/AiiRob/mcp_hoc.py) | MCP Server chính phục vụ học viên (14 tools: `start_lesson`, `check_answer`, `save_progress`...). |
| [`khuon_buoi.py`](file:///d:/AiiCafe_AiiXX/AiiRob/khuon_buoi.py) | Khung 8 giai đoạn S1→S8, thuật toán chọn từ mới & phân bổ nút bài luyện nói. |
| [`dao_dien.py`](file:///d:/AiiCafe_AiiXX/AiiRob/dao_dien.py) | Điều phối trạng thái khóa kiến thức, đổi phương pháp khi sai 2 lần liên tiếp. |
| [`kien_thuc.py`](file:///d:/AiiCafe_AiiXX/AiiRob/kien_thuc.py) | Quản lý schema kiến thức, validate điểm kiểm, phương pháp sư phạm. |
| [`khoi.py`](file:///d:/AiiCafe_AiiXX/AiiRob/khoi.py) | Quản lý 10 khối master prompt, kế thừa L1/L2, cơ chế khóa cứng `LOCK` (BR-05). |
| [`kho.py`](file:///d:/AiiCafe_AiiXX/AiiRob/kho.py) | Tầng truy xuất dữ liệu (hỗ trợ Dual Mode: Redis Upstash hoặc Local JSON). |
| [`soan_mcp.py`](file:///d:/AiiCafe_AiiXX/AiiRob/soan_mcp.py) | MCP Server phục vụ tác vụ quản trị và soạn giáo trình cho giáo viên. |

---

## 5. Môi Trường & Kiểm Thử

### Biến môi trường (`.env`):
```env
DULICH_KHO=redis                       # "redis" (Upstash) hoặc để trống (dùng JSON file local)
KV_REST_API_URL=...                    # Upstash Redis REST URL (khuyến nghị region sin1)
KV_REST_API_TOKEN=...                  # Upstash Redis REST Token
ADMIN_MAT_KHAU=...                     # Mật khẩu truy cập quản trị
BASE_URL=https://aiirob.aiilab.vn      # Base URL triển khai (cho OAuth redirect)
BI_MAT=...                             # Khóa bí mật ký JWT session / OAuth
```

### Lệnh chạy & Kiểm thử:
```bash
# Chạy server local (Starlette ASGI)
uvicorn server:app --host 0.0.0.0 --port 8000 --reload

# Chạy test suite cốt lõi
pytest -v
pytest test_khuon_buoi.py
pytest test_khoi.py
pytest test_kien_thuc.py
pytest test_chatgpt.py
pytest test_chi_mcp.py
```
