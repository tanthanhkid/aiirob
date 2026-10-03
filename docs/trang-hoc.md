# Hợp đồng trang học: server ↔ widget ↔ ChatGPT

Tài liệu này là **hợp đồng** giữa ba bên, sửa một bên thì sửa ở đây trước:

- `mcp_hoc.py` + `cong_kiem.py` (server): nhận trang ChatGPT soạn, kiểm, điền, trả về.
- `widget/hoc.html` (widget): ChatGPT vẽ trong iframe, theo giao thức MCP Apps.
- ChatGPT: soạn trang JSON theo bảng khối của phương pháp, gọi `render_page`.

## Luồng

1. ChatGPT gọi `get_step(lesson, lang)` → biết nút đang mở, kiến thức gốc (K1, K2…), phương pháp
   và các khối được dùng, mã điểm kiểm, thuật ngữ, định nghĩa mô phỏng.
2. ChatGPT gọi `render_page(lesson, node_id, lang, blocks, again?)`. Tool này gắn
   `_meta.ui.resourceUri = "ui://aiirob/hoc-v1.html"`. Server chạy cổng kiểm; qua thì trả
   `structuredContent` dạng dưới đây, ChatGPT vẽ widget và gửi kết quả vào widget bằng
   `ui/notifications/tool-result`.
3. Học viên làm bài. Widget gọi `submit_checkpoint` (tool chỉ widget thấy) qua `tools/call`.
4. Widget báo cho ChatGPT bằng `ui/update-model-context` (các thao tác luyện tập) và
   `ui/message` (sau khi nộp điểm kiểm, hoặc khi học viên gửi câu trả lời tự luận).

**Mỗi nút một trang.** Kết quả nộp thì ChatGPT trả lời bằng lời: `lam_tiep` → không gọi tool nào;
`o_lai` → giảng lại bằng lời, KHÔNG dựng trang mới; chỉ dựng trang khi sang nút hoặc đổi phương pháp.
Server chặn cứng: một nút + một phương pháp chỉ một trang trong 15 phút (`mcp_hoc.TRANG_LAI_GIAY`);
gọi lại trong thời gian đó trả lỗi thường, trừ khi `again=true` (học viên xin xem lại, hoặc cuộc trò
chuyện này chưa có trang cho nút đó). Trang bị cổng kiểm từ chối không tính.

Giới hạn cổng: tối đa 8 khối (phương pháp ghi đè được; chữ ký tool cho tối đa 12), 2000 ký tự mỗi
trường, 12000 ký tự cả trang; bảng 1–8 cột × 1–20 dòng, `tinh_huong` 2–4 phương án, `the_lat` 1–12
thẻ, `buoc_giai` 1–10 bước, `hoi_dap` tối đa 4 gợi ý.

## `structuredContent` của `render_page`

```jsonc
{
  "trang": {
    "id": "pg_ab12cd34",               // mã trang, widget gửi kèm khi nộp và khi báo lỗi
    "lesson": "TC-CB",
    "node_id": "n02",
    "lang": "en",                      // ngôn ngữ học viên; chữ cố định của widget theo đây (vi, en; khác → en)
    "tieu_de": "Compound interest",    // tên nút theo lang nếu ngôn ngữ đã duyệt, không thì theo ngôn ngữ nguồn
    "khoa": "Tài chính cá nhân cơ bản",
    "linh_vuc": "tai_chinh",           // tai_chinh | y_te | khac → màu nhấn
    "phuong_phap": { "ma": "vi_du_mau", "ten": "Worked example, then practice" },
    "thuat_ngu": [ { "goc": "lãi kép", "dich": "compound interest" } ],  // tô sáng `dich` trong chữ
    "da_dat": ["C1"],                  // điểm kiểm của nút này học viên đã qua
    "blocks": [ /* xem bảng khối */ ]
  },
  "canh_bao": ["..."]                  // cho ChatGPT đọc; widget không cần hiện
}
```

## Bảng khối (`blocks[]`)

Mọi chuỗi đã ở đúng ngôn ngữ học viên. Chuỗi là chữ thuần, không HTML; widget phải chèn bằng
`textContent`, không bao giờ `innerHTML` với dữ liệu.

| `type` | Trường | Widget làm gì |
|---|---|---|
| `an_toan` | `noi_dung`, `server: true` | Khung lưu ý an toàn ở đầu trang, luôn hiện, không đóng được |
| `thong_bao` | `noi_dung` | Dòng thông báo của hệ thống (ví dụ điểm kiểm chưa có bản dịch) |
| `giai_thich` | `tieu_de?`, `noi_dung`, `nguon[]` | Đoạn giải thích. `noi_dung` có thể có xuống dòng `\n` → tách đoạn |
| `bang` | `tieu_de?`, `cot[]`, `dong[][]`, `nguon[]` | Bảng, cuộn ngang khi hẹp |
| `buoc_giai` | `de`, `buoc[]`, `ket_luan?`, `nguon[]` | Lời giải từng bước (danh sách có số) |
| `dien_khuyet` | `id`, `de`, `dap_an` (số hoặc chữ), `sai_so?`, `goi_y?`, `nguon[]` | Luyện tập: ô nhập + nút Kiểm, **chấm ngay trong widget** (không tính điểm). Sai thì hiện `goi_y` |
| `mo_phong` | `ref`, `tieu_de?`, `loi_dan?`, `bien[]`, `ket_qua[]` (ChatGPT gửi `ref` + `gia_tri_dau?` = {biến: số trong min–max}; server điền `bien`/`ket_qua` từ định nghĩa admin) | Thanh trượt cho từng biến, tính lại `ket_qua` mỗi lần kéo (xem "Biểu thức") |
| `tinh_huong` | `mo_ta`, `lua_chon[]` = {`noi_dung`, `hop_ly`, `phan_hoi`}, `nguon[]` | Chọn một phương án → hiện `phan_hoi`, tô hợp lý / chưa hợp lý. Luyện tập |
| `suy_ngam` | `cau_hoi` | Ô viết + nút gửi → `ui/message` với câu học viên viết |
| `hoi_dap` | `cau_hoi`, `goi_y[]?` | Câu hỏi gợi mở; các `goi_y` là nút trả lời nhanh → `ui/message` |
| `the_lat` | `the[]` = {`mat_truoc`, `mat_sau`} | Thẻ lật, chạm để lật |
| `diem_kiem` | `ref`, `loai`, `de`, … theo `loai` | Điểm kiểm, nút Nộp → `submit_checkpoint`. Đã có trong `da_dat` thì hiện "đã đạt" nhưng vẫn cho làm lại |

`diem_kiem` theo `loai` (KHÔNG có đáp án — đáp án chỉ nằm ở server):

| `loai` | Trường thêm | `answer` gửi lên |
|---|---|---|
| `trac_nghiem` | `lua_chon[]` = {`id`, `noi_dung`}, `nhieu_dap_an` | `"a"`, hoặc `["a","c"]` khi `nhieu_dap_an` |
| `tinh_so` | `don_vi?` | số (`11236000`). Widget hiểu cả `11.236.000`, `11,236,000` |
| `sap_xep` | `muc[]` = {`id`, `noi_dung`} (đã xáo) | `["b","a","c"]` |
| `ghep_cap` | `trai[]`, `phai[]` = {`id`, `noi_dung`}; nhiều `trai` có thể cùng một `phai` | `{"t1":"p2","t2":"p1"}` |
| `dien_cho_trong` | `de` có ĐÚNG MỘT `___` (cổng kịch bản chặn đề có hai chỗ trống) | `"chữ học viên gõ"` |

Ngôn ngữ học viên chưa được duyệt và chính sách khoá là `hien_nguon`: server chèn một khối `thong_bao`
trước `diem_kiem` và để đề ở ngôn ngữ nguồn (chính sách `chan` thì điểm kiểm bị ẩn).

## Biểu thức của `mo_phong`

`bien[]` = {`ten`, `nhan`, `min`, `max`, `buoc`, `gia_tri`, `don_vi?`}.
`ket_qua[]` = {`id`, `nhan`, `bieu_thuc`, `don_vi?`, `lam_tron?` (số chữ số thập phân, mặc định 0)}.

Ngữ pháp (server và widget PHẢI giống hệt, cấm `eval` / `new Function`):

```
bieu_thuc := hang (('+' | '-') hang)*
hang      := dau (('*' | '/') dau)*
dau       := '-' dau | luy           // dấu trừ đứng trước luỹ thừa: -2^2 = -4
luy       := goc ('^' dau)?          // ^ kết hợp phải: 2^3^2 = 512; cho phép 2^-1
goc       := so | ten_bien | '(' bieu_thuc ')'
so        := chữ số, có thể có '.' thập phân
ten_bien  := [A-Za-z_][A-Za-z0-9_]*
```

Hiện kết quả theo `lang`: `vi` → `11.236.000`, `en` → `11,236,000`, kèm `don_vi`. Có từ hai
`ket_qua` trở lên thì vẽ thêm thanh so sánh độ dài.

## Tool widget gọi

`submit_checkpoint` (qua `tools/call`):

```json
{ "lesson": "TC-CB", "node_id": "n02", "checkpoint_id": "C1", "answer": 11236000,
  "lang": "en", "page_id": "pg_ab12cd34", "idempotency_key": "<ngẫu nhiên, ≥ 8 ký tự>" }
```

`structuredContent` trả về:

```jsonc
{ "dung": true, "diem": 1.0,
  "phan_hoi": "…",                 // lời giải thích của kịch bản theo lang, có thể null
  "da_dat": ["C1"],
  "nut_xong": false,
  "hanh_dong": "lam_tiep",         // lam_tiep (đúng, còn điểm kiểm trên CÙNG trang) | o_lai (sai, làm lại trên trang) | doi_phuong_phap | sang_nut | xong_khoa | goi_y_on
  "buoc_ke": null,                 // hoặc { "node_id": "n03", "tieu_de": "…" }
  "thong_diep": "Checkpoint C1: correct. Carry on with the rest of the page." }   // câu widget gửi bằng ui/message (vi hoặc en; ngôn ngữ khác → en)
```

### Đường chat/Voice: `check_answer` + `checkpoint_id` (#117)

`structuredContent.ket_qua` là `dung` | `sai` | **`can_giup`**. `can_giup` = học viên nói «con không biết /
khó quá / I don't know» (cùng bộ nhận diện `can_giup.la_can_giup` với bài luyện nói, #63) thay vì trả lời:
KHÔNG phải lỗi «không đọc được số». Kết quả không lỗi, `diem` 0, `giai_thich` null, kèm `huong_dan` (vi hoặc en
theo `lang`): giảng lại phần kiến thức liên quan bằng lời, cách khác lúc nãy, rồi mời làm lại; không đọc đáp án.
Hiểu được câu trả lời (có số, có mã lựa chọn) thì chấm như thường, kể cả «không biết, chắc 3 triệu». Rác không
phải «không biết» («blah») vẫn là lỗi «không đọc được số».
`check_answer` không ghi gì. Khi `save_progress` nhận lượt đó (gửi nguyên lời học viên), đạo diễn coi là MỘT LẦN
CHƯA ĐẠT (tăng `sai_lien` và `nop`, nên hai lần liền vẫn `doi_phuong_phap`), nhưng `luot.nhan = "can_giup"` chứ
không phải `"sai"`: `so_lieu_kt` bỏ lượt này khỏi `nop` / `dung` / lần đầu, chỉ đếm riêng `can_giup` theo điểm kiểm.

`report_content` (qua `tools/call`): `{ "page_id": "...", "ly_do": "…", "block_index": 2 }` — báo cả trang thì bỏ `block_index`.

Khoá chống nộp đôi: nộp lại CÙNG câu trả lời sau lỗi mạng thì dùng lại `idempotency_key` cũ; server đã trả
lời rồi thì lần sau lấy khoá mới.

`ui/update-model-context` gửi `{ structuredContent: { page_id, su_kien: [...] } }`, mỗi sự kiện
`{ loai, khoi, luc, … }` (loai: dien_khuyet, tinh_huong, mo_phong, the_lat, diem_kiem), tối đa 30 sự kiện gần nhất.

Widget không dùng `<form>`: host có thể dựng iframe thiếu `allow-forms`, khi đó submit bị chặn im lặng.

## Giao thức MCP Apps widget phải nói (bản 2026-01-26)

JSON-RPC 2.0 qua `window.parent.postMessage(msg, "*")`, nghe `message`.

- Khởi động: request `ui/initialize` với
  `{ appInfo: { name: "aiirob-hoc", version: "1" }, appCapabilities: {}, protocolVersion: "2026-01-26" }`.
  Kết quả có `hostContext` (`theme`, `locale`, `styles.variables`, `containerDimensions`…).
  Xong thì gửi notification `ui/notifications/initialized`.
- Nhận: `ui/notifications/tool-input` (`{arguments}`), `ui/notifications/tool-result`
  (một `CallToolResult`: đọc `structuredContent.trang`), `ui/notifications/host-context-changed`
  (gộp vào context hiện có), request `ui/resource-teardown` (trả `{}`).
- Gửi: request `tools/call` `{ name, arguments }`; request `ui/message`
  `{ role: "user", content: [{ type: "text", text }] }`; request `ui/update-model-context`
  `{ structuredContent: {...} }` (mỗi lần gửi ĐÈ lần trước, nên gửi trạng thái cộng dồn);
  notification `ui/notifications/size-changed` `{ width, height }` mỗi khi cỡ nội dung đổi.
- Dự phòng ChatGPT cũ: có `window.openai` thì đọc `window.openai.toolOutput`, gọi
  `window.openai.callTool(name, args)`, `window.openai.sendFollowUpMessage({ prompt })`.
