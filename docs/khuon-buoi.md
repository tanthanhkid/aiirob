# Khuôn buổi 8 giai đoạn + chọn khoá — hợp đồng (Sprint 1, góp ý Khang 05/10)

Góp ý của Khang (coach AiiLab) sau khi dùng thử 05/10, sửa trong Sprint 1:

- **(a) Chọn khoá:** vào chat khó chọn khoá soạn sẵn; hỏi «có khoá nào» thì phải liệt kê ĐÚNG các khoá có sẵn.
- **(b) Ôn tập:** sau mỗi chủ đề phải có ôn lại; buổi 10–15 phút phải có đọc lại từ mẫu; khoá du lịch không được hết
  trong một lần — mỗi buổi đủ khuôn 8 giai đoạn.
- **(c)** Nạp khoá «Tiếng Anh B1–B2 cho người đi làm» (soạn sẵn theo khuôn, 3 buổi đầu).
- **(d)** Giữ nguyên phần dẫn dắt khi nói (coaching) đang tốt.

## Lõi: `khuon_buoi.py` (ĐÃ CÓ, thuần — không đọc kho)

```python
khuon_buoi.dung_buoi(gt, nut_i, den_han=None, xh=None, tre_em=False) -> gt_buoi
khuon_buoi.chia_buoi(gt) -> [(tu, den), ...]       # câu MỚI của từng buổi, SO_MOI = 4
khuon_buoi.buoi_cua(gt, nut_i) -> int
khuon_buoi.tim_nut(gt, node_id, nut_i, xh, tre_em) -> (chỉ số gốc | -1, nút | None)
khuon_buoi.vi_tri_goc(gt_buoi, da_qua: set[int]) -> int   # nut_i để ghi tiến độ
khuon_buoi.id_ghi(nut) -> str                              # id ghi lượt / Leitner
khuon_buoi.co_khuon_san(gt) -> bool                        # giáo trình đã khai giai_doan
khuon_buoi.TEN_GD                                          # tên hiển thị S1..S8
```

`gt_buoi` cùng schema giáo trình (`ten`, `ket`, `nut[]`, …) cộng:

- `gt_buoi["buoi"] = {"so", "tong", "tu", "den", "het_khoa"}` — buổi thứ `so`/`tong`, câu mới là `[tu, den)` của giáo trình gốc.
- Mỗi nút: `giai_doan` (S1..S8), `_vai` (`chao|goi_nho|on|tu_moi|moi|mo|kiem|tong_ket`), `_goc` (chỉ số gốc hoặc None),
  `_id_goc` (id gốc hoặc None).
- Id: nút mới giữ id gốc; bản sao ôn `<id>~<vai>` (vd `n04~kiem`); nút tổng hợp `chao`, `tu-moi`, `tong-ket`.
- `ket`: hết khoá thì lời kết gốc, chưa hết thì «Xong buổi x/y! Buổi sau mình học tiếp nhé.»
- Giáo trình đã khai `giai_doan` (khoá B1–B2) = một buổi trọn vẹn, giữ nguyên nút.
- Buổi đầu không có S2/S3 (chưa có gì để gợi nhớ/ôn). S3 chỉ có khi có câu đến hạn ôn. Trẻ em không có S6.

## Nhóm B — web giọng nói: `engine.py`, `giai_doan.py`, `server.py`, `kho.py`

1. `server.py` nhánh `bat_dau` (không `on`): sau `giao_trinh_cho` dựng `gt_buoi = khuon_buoi.dung_buoi(gt, td.nut_i (0 nếu
   td.xong hoặc khác bản), kho.den_han_on(hv, ma), xh, tre_em)` với `ca = engine.ca_tinh_tu_sp(sp)`, rồi
   `engine.Phien(gt_buoi, …)`. Buổi ôn (`on`) và «Xem thử» admin KHÔNG đổi.
2. **Nối lại giữa buổi** (`tiep`/`noi_lai`, Vercel cắt WebSocket mỗi 300 s): buổi phải tiếp ĐÚNG chỗ, không dựng lại từ S1.
   `kho` thêm `ghi_buoi(hv, ma, d | None)` / `doc_buoi(hv, ma)` lưu `td["buoi_dang"] = {"gt": gt_buoi, "i": chỉ số nút trong
   buổi, "ban": ban, "da_qua": [_goc…]}`. `bat_dau` không `tiep` → dựng mới và ghi; `tiep` mà có `buoi_dang` cùng bản → dùng lại
   `gt` đã lưu và nhảy tới `i`. Hết buổi → `ghi_buoi(None)`. `giai_doan.DieuPhoi` thêm `nhay_toi(i)` (đi tới đúng nút i theo
   thứ tự giai đoạn, đếm `da_luot`, không log ồn).
3. `engine.Phien` khi `gt` có khoá `buoi`:
   - Ghi lượt / Leitner theo `khuon_buoi.id_ghi(nut)` (bản sao ôn ghi về id gốc). Nút tổng hợp (`_goc is None`) KHÔNG vào
     Leitner (không hẹn ôn câu «I'm ready!»).
   - `ghi_tien_do`: `nut_i = khuon_buoi.vi_tri_goc(gt, da_qua)` (da_qua = `_goc` của nút `_vai == "moi"` đã qua), `xong` chỉ khi
     hết buổi VÀ `buoi.het_khoa`. Hết buổi chưa hết khoá → `nut_i = buoi.den`, `xong = False`.
   - Không còn bỏ S3 theo `den_han_on`: S3 chạy khi có nút S3 (khuôn chỉ đưa nút S3 khi có câu đến hạn; khoá soạn sẵn có nút S3
     là nội dung thật). Bỏ tham số `bo_qua_S3` ở chỗ gọi (giữ tham số trong DieuPhoi cho tương thích).
   - Tin `bot` gửi trình duyệt có thêm `giai_doan`, `ten_giai_doan` (`khuon_buoi.TEN_GD`) và `buoi` (`{"so","tong"}`) khi có.
   - Rubric `cham_buoi` + `nhan_xet` cuối buổi giữ nguyên (chạy mỗi buổi).
4. Danh sách bài cho trang học (`ds_hoc` hoặc tương đương trong server.py): thêm `so_buoi` (= `len(chia_buoi)`) và
   `buoi_hien_tai` (= `buoi_cua(nut_i)+1`, 0 nếu chưa học) cho bài nói.
5. Test: `test_khuon_buoi.py` (lõi), cộng ít nhất một test đi qua WebSocket `/ws` (như `test_xep_loai_ws.py`): mở bài phẳng
   → thấy S1 rồi S4 → học hết buổi 1 → tiến độ `nut_i == 4`, `xong False`; mở lại → S2 gợi nhớ; nối lại giữa buổi → tiếp đúng nút.
   Test cũ dựng `Phien(gt)` trực tiếp không đổi hành vi (gt không có `buoi`).

## Nhóm C — học trong ứng dụng trò chuyện AI: `mcp_hoc.py`, `loi_day.py`, `goi_y.py`, `mcp_soan.py`, `chatgpt/plugin/skills/*/SKILL.md`, `chatgpt/README.md`

1. **(a) Chọn khoá:**
   - `start_lesson.lesson` nhận MÃ hoặc TÊN khoá (không phân biệt hoa thường, bỏ dấu, khớp chứa; nhiều khoá khớp → lỗi thường
     liệt kê các khoá khớp; không khớp → lỗi liệt kê TẤT CẢ khoá được học).
   - `list_lessons` trả mỗi khoá: tên, mã, kiểu, `so_buoi`, `buoi_hien_tai`, trạng thái; text tóm tắt liệt kê ĐỦ mọi khoá
     dạng «1. Tên (mã) — buổi x/y».
   - `who_am_i`/`goi_y` và `HUONG_DAN` (mcp_hoc + mcp_soan): học viên hỏi có khoá/bài nào, muốn đổi/chọn khoá → gọi
     `list_lessons` và đọc ĐỦ tên các khoá (không tự bịa, không bỏ bớt); học viên nói tên khoá → `start_lesson(lesson=<tên hoặc mã>)`.
2. **(b) Khuôn buổi cho bài nói:**
   - `start_lesson` (bài nói) dựng `gt_buoi` bằng `khuon_buoi.dung_buoi(gt, vi_tri, kho.den_han_on(hv, ma), xh, tre_em)` và trả
     `nut` = các nút của BUỔI (theo thứ tự, mỗi nút có thêm `giai_doan`, `vai`), `buoi` = `{so, tong, tu, den, het_khoa}`,
     `vi_tri` = 0 (đầu buổi). `cach_day` thêm luật: đi đúng thứ tự nút; S4 đọc từ mẫu rồi YÊU CẦU học viên đọc lại; S7 là ôn lại
     chủ đề; hết S8 là hết BUỔI → gọi `save_progress`, hẹn buổi sau, KHÔNG tự sang phần mới.
   - `check_answer`: `node_id` của buổi (`n04~kiem`, `chao`, `tu-moi`, `tong-ket`) phải chấm được — dùng `khuon_buoi.tim_nut`.
     Con trỏ phiên (#85) chỉ nhích theo nút MỚI (id gốc, không `~`, không tổng hợp). `luu_ngay` bật khi vừa xong câu mới cuối
     của buổi (`buoi.den - 1`) thay vì câu cuối khoá; text nói rõ «làm tiếp câu S7/S8 rồi save_progress».
   - `save_progress`: lượt có id buổi → quy về id gốc (`split("~")[0]`); nút tổng hợp không làm nhích tiến độ và không vào Leitner.
   - Đổi schema/mô tả tool ⇒ ghi chú «Refresh tools» trong chatgpt/README.md.
3. Giữ nguyên các luật đang chạy (#72 mở buổi, #73 gợi ý sai, #81 an toàn, #83/#85/#87 lưu). Test: `test_chatgpt.py`,
   `test_goi_y.py`, `test_tien_do.py`, `test_soan_mcp.py` — sửa test cũ theo hành vi mới, thêm test cho (a) và (b).

## Nhóm D — trang học web: `hoc.html` (chỉ file này)

1. **(a)** Màn chọn bài: mỗi bài hiện tên, kiểu (luyện nói / kiến thức), «Buổi x/y» (`buoi_hien_tai`/`so_buoi`), nút Học tiếp /
   Bắt đầu; có ô lọc theo tên khi nhiều hơn 5 bài.
2. **(b)** Trong buổi: nhãn nhỏ «Buổi x/y · S4 — Giới thiệu từ mới» lấy từ `bot.buoi`, `bot.giai_doan`, `bot.ten_giai_doan`
   (thiếu thì ẩn). Màn kết buổi: «Xong buổi x/y» + điểm + nhận xét AI (đã có) + nút «Học buổi tiếp» khi chưa hết khoá.
3. Giữ nguyên VAD/hands-free, hằng số, luồng `bat_dau`/`tiep`/`noi_lai`.

## Chung

- Không viết chữ «ChatGPT» vào chữ người dùng nhìn thấy trên web (luật chủ sản phẩm). Code/comment/tên tool giữ nguyên.
- Chạy `.venv/bin/python -m pytest -q` phải xanh trước khi báo xong. Không commit, không deploy (người điều phối làm).

## Chế độ nói chuyện với Rob — trường giáo trình mới (#245, 18/12/2026)

Mở rộng giáo trình hiện có, KHÔNG làm cấu trúc song song: buổi vẫn do `khuon_buoi.chia_buoi` cắt (soạn 3 câu mới/buổi bằng
`chu_de` thì buổi ≥ 2 có đúng 4 mục tiêu: 1 ôn + 3 mới). Mọi trường mới TUỲ CHỌN; đường MCP/ChatGPT, `dung_buoi` và Leitner không đọc chúng.

| Trường nút | Kiểu | Dùng cho |
|---|---|---|
| `rob_mo` / `rob_mo_vi` | chuỗi | câu Rob hỏi để mở mục tiêu + dịch tiếng Việt (phụ đề) |
| `goi_y_trong` | chuỗi | gợi ý có chỗ trống `This is my ___.` |
| `khen` | danh sách chuỗi | câu khen, Rob chọn ngẫu nhiên (được dùng `{ten}`) |
| `gan_dung` | chuỗi | câu «gần đúng» soạn sẵn |
| `ba_me_thu` | chuỗi | gợi ý «Ba Mẹ ở nhà thử» |
| `on_tu` | id câu | mục tiêu ôn của buổi chứa câu này (phải là câu buổi trước); trống = tự chọn |

- **Ô biến** trong `muc_tieu`/`chap_nhan`: `{ten}` khớp 1–5 từ chữ cái (trừ từ thông dụng: «I'm hungry» không đạt), `{so}` khớp 1–20
  bằng số hoặc chữ (8 / eight); STT rơi nháy («Im Na») vẫn đạt; `{ten}'s` được; trượt nhẹ («eight year old») đo độ gần sau khi
  điền chính tên/số bé nói (`o_bien.dien_theo_loi`, cũng dùng cho gợi ý sai). Lời khen không khen «chữ ten».
  Chấm ở `mcp_hoc.cham` (qua `o_bien.khop`) — cả đường app lẫn ChatGPT. Ô lạ `{abc}` bị `soan.kiem` chặn. App hiện câu mẫu
  đã thay tên (`o_bien.dien`; `mauCau` đã thay, `mauCauGoc` nguyên mẫu); hồ sơ con chưa có tuổi nên `{so}` hiện «___».
  Tên thật KHÔNG ra ngoài: `loiRob`/`mauCau` có tên chỉ để HIỆN; TTS và lời mở S6 đọc bản gốc với ví dụ trung tính «I'm Na. I'm eight…»
  (`o_bien.doc_to`); gia sư/L1 nhận câu mẫu «___» + luật ô biến. MCP: `cach_day` có thêm luật ô biến.
- **1 mục tiêu ôn mỗi buổi ≥ 2** (`khuon_buoi.chon_on`): `on_tu` của người soạn → câu đến hạn Leitner trong buổi liền trước →
  đến hạn ở buổi xa hơn → câu đầu buổi liền trước. `khuon_buoi.muc_tieu_buoi` đặt câu ôn ĐẦU buổi, id `<id>~on` (ghi lượt theo `id_ghi`).
  Câu ôn chọn MỘT lần khi dựng buổi và ghim ở `buoi_dang.on_noi`; buổi lấy theo `buoi_dang` (không theo `nut_i`) — Leitner
  đổi hay qua hết câu mới giữa buổi không đổi danh sách mục tiêu.
- **API**: `GET /api/m/con/:id/hoc` thêm `mucTieuBuoi {buoi, mucTieu[]}` (mỗi mục: `id`, `idGoc`, `laOn`, `onBuoi`, `mauCau`, `mauCauGoc`,
  `mauCauHien`, `robMo`, `robMoVi`, `goiYTrong`, `khenMau`, `ganDungMau`, `baMeThu`, `coBien`); `buoc` (bài nói) có cùng các trường.
- /admin: khung viền tím «Mới · cho chế độ nói chuyện với Rob» trong từng câu; để trống trường mới thì không thêm khoá rỗng.
