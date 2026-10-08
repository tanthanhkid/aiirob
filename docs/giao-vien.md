# Chế độ giáo viên: soạn khoá bằng ChatGPT hoặc Claude Code (#40, #42)

> **Từ #42 (01/10):** chỉ còn MỘT app AiiRob trong ChatGPT cho cả học viên lẫn giáo viên. Màn đăng nhập
> hỏi **tên đăng nhập + mật khẩu** (`kho.tao_tk`, tab **Tài khoản** ở /admin); vai do tài khoản quyết và
> đi trong token. Mã học viên / mã giáo viên / mã lớp vẫn nhận, làm đường lui (phần gập "Có mã…").
> Mật khẩu băm PBKDF2-SHA256 120k vòng; token mang dấu của bản băm nên đổi mật khẩu hay khoá tài khoản
> là mọi kết nối cũ chết trong 60 s. Sai mật khẩu đếm theo IP và theo tên đăng nhập (5 lần / 15 phút).

Giáo viên soạn khoá bằng **LLM của chính họ** (gói ChatGPT, hoặc Claude Code). Server AiiRob không
gọi LLM nào trong lúc soạn. Server giữ bốn việc sau:

- **Cổng:** mọi lần lưu đi qua cùng cổng với /admin (`kien_thuc.kiem`, `soan.kiem`). Kịch bản hỏng
  không lưu được; LLM nhận lại danh sách lỗi để sửa.
- **Quyền:** danh tính lấy từ token. Mỗi giáo viên chỉ sửa được khoá mình tạo, trừ khi có `sua_tat_ca`.
- **Thẩm định:** chỉ xuất bản được khi có một lần thẩm định "đạt" đúng phiên bản nội dung hiện tại.
- **Học thử:** giáo viên học chính khoá nháp của mình, trên học viên thử của riêng họ.

/admin web đổi vai: chỉ để **xem và chỉnh tay**. Các nút soạn và dịch bằng LLM đã gỡ hẳn (#153, 08/10/2026):
máy chủ không gọi AI nào, `ADMIN_DUNG_LLM` không còn tác dụng.

## Cửa vào

`/mcp` và `/mcp-soan` phục vụ **cùng một bộ 26 tool** (server `mcp_soan.mcp`): ChatGPT chụp danh sách
tool lúc đăng ký nên danh sách phải cố định, không đổi theo người. **Vai quyết tool nào chạy được**:
tool soạn bài gọi bởi học viên trả lỗi THƯỜNG (không đòi đăng nhập lại — đăng nhập lại vẫn là học
viên, thành vòng lặp); tool học gọi bởi giáo viên chạy ở chế độ học thử. Gọi `who_am_i` để biết vai.

| | `/mcp` | `/mcp-soan` |
|---|---|---|
| phạm vi OAuth mặc định | `hoc` | `soan` |
| metadata | `/.well-known/oauth-protected-resource` | `/.well-known/oauth-protected-resource/mcp-soan` |
| dùng cho | app AiiRob trong ChatGPT (cả hai vai) | Claude Code (OAuth loopback hoặc khoá API) |

`oauth.xac_thuc` nhận access token của **cả hai** `aud`, và khoá API (`aud` = `/mcp-soan`) — đường nào
cũng ra cùng bộ tool, nên phạm vi chỉ là mặc định theo URL, không phải ranh giới quyền. Ranh giới quyền
là vai trong token + quyền của giáo viên, kiểm lại ở từng tool.

Redirect loopback (`http://localhost:*`) qua được tới màn đăng nhập ở cả hai resource, nhưng **tài
khoản học viên bị chặn lúc cấp mã** (`oauth._cap_code`, 403 "Tài khoản học viên chỉ dùng trong
ChatGPT"): học viên không có lý do dùng client loopback, mở cho họ là thêm một đường dụ học viên đăng
nhập vào app lạ.

### ChatGPT

Dùng **chính app AiiRob** như học viên (URL `https://aiirob.aiilab.vn/mcp`), đăng nhập bằng **tài khoản
giáo viên**. Học viên cũng nhìn thấy các tool soạn bài trong danh sách nhưng gọi thì bị từ chối.

### Claude Code

```sh
# cách 1 — đăng nhập bằng trình duyệt (OAuth + loopback)
claude mcp add --transport http aiirob-soan https://aiirob.aiilab.vn/mcp-soan
#   rồi gõ /mcp trong Claude Code → Authenticate → tên đăng nhập + mật khẩu giáo viên
#   (hoặc mã giáo viên `ABCDE-FGHJK` ở phần gập)

# cách 2 — khoá API, cho agent chạy không có trình duyệt
claude mcp add --transport http aiirob-soan https://aiirob.aiilab.vn/mcp-soan \
  --header "Authorization: Bearer <khoá>"
```

Có hai chỗ tạo khoá API: giáo viên tự tạo ở `/giao-vien` (nút "Tạo khoá API", chỉ hiện khi có `soan`
hoặc `sua_tat_ca`), hoặc admin tạo ở tab Lớp · Giáo viên. Mỗi giáo viên giữ tối đa 5 khoá gần nhất. Khoá là JWT `typ=gv_api` sống 1 năm. Server chỉ lưu `jti` vào bản ghi giáo viên, nên
thu hồi khoá là xoá `jti`. Khi đổi trạng thái giáo viên sang khoá, mọi khoá API và token của người đó
chết trong vòng `NHO_MA` (60 s).

## Quyền (`kho.QUYEN_GV`)

| quyền | cho phép |
|---|---|
| `soan` | tạo khoá mới, sửa khoá mình tạo (mặc định) |
| `dich` | lưu bản dịch (mặc định). Học viên chưa thấy bản dịch cho tới khi ngôn ngữ được duyệt |
| `duyet_dich` | duyệt ngôn ngữ cho khoá mình sửa được |
| `xuat_ban` | tự xuất bản sau khi thẩm định đạt. Không có quyền này thì `publish_course` chỉ đưa khoá vào hàng chờ admin (`cho_duyet`) |
| `sua_tat_ca` | sửa mọi khoá, kể cả khoá người khác tạo |

Không có kiểm quyền ở màn OAuth: giáo viên thiếu cả `soan` lẫn `sua_tat_ca` vẫn đăng nhập được, đọc
được (`list_courses`, `get_authoring_guide`…), nhưng tool ghi trả lỗi quyền và không tạo được khoá
API. Họ vẫn vào được `/giao-vien` để xem lớp.

## Tool phía giáo viên

16 tool dưới đây (`mcp_soan.py`), cộng 9 tool học viên (`mcp_hoc.py`) chạy ở chế độ học thử khi
người gọi là giáo viên — tổng 25.

| tool | loại | việc |
|---|---|---|
| `who_am_i` | đọc | vai (`hoc_vien`/`giao_vien`), tên, quyền (giáo viên), `tiep_theo`, `goi_y` (1–3 việc xếp ưu tiên: `viec` + `lesson` + `nhan`; bé đúng 1) và `loi_mo` (câu chào + đề xuất số 1 dạng có/không) — gọi đầu cuộc trò chuyện (#123) |
| `get_authoring_guide(kind, source_language, field)` | đọc | schema kịch bản, thư viện phương pháp, bộ tiêu chí thẩm định, quyền |
| `list_courses` | đọc | khoá sửa được, cộng các khoá đã xuất bản (chỉ xem) |
| `get_course(course)` | đọc | toàn bộ khoá **kèm đáp án**, `rev`, phiên bản, độ phủ bản dịch, tiến độ học thử, lý do bị trả lại |
| `create_course(...)` | ghi | khoá nháp mới, `tac_gia` = giáo viên; `address` {bot, learner} tuỳ chọn = `xung_ho` (#111) |
| `update_course_info(...)` | ghi | tên, master prompt, tài liệu nguồn, đối tượng, khối an toàn, chính sách chưa dịch, `address` {bot, learner} (#111, luật kiểm như /admin: `engine.chuan_xung_ho`) |
| `save_course(course, script, expected_rev?)` | ghi | lưu cả kịch bản qua cổng |
| `save_node(course, node, expected_rev?, position?)` | ghi | thêm hoặc thay một nút (`position` để chèn) |
| `get_translation_todo(course, lang)` | đọc | `{đường_dẫn: chữ gốc}` còn phải dịch, kèm luật dịch |
| `save_translation(course, lang, strings)` | ghi | ghi bản dịch, ngôn ngữ về trạng thái chờ duyệt |
| `approve_language(course, lang, approve)` | ghi | cần `duyet_dich` |
| `start_preview(course, reset)` | ghi | chuẩn bị học thử; sau đó dùng `start_lesson` / `get_step` / `render_page` |
| `review_course(course)` | đọc | gói thẩm định: kịch bản kèm đáp án, tài liệu nguồn, kiểm tự động, tiêu chí THEO LOẠI khoá (kiến thức / luyện nói, #112), phiên bản |
| `submit_review(course, version, verdict, criteria, summary?, issues?)` | ghi | nộp kết quả thẩm định |
| `publish_course(course, note)` | ghi | xuất bản, hoặc đưa vào hàng chờ |
| `get_course_feedback(course)` | đọc | số đo học viên thật và các báo lỗi nội dung |

### Luật khi lưu

- **`expected_rev`:** mỗi lần ghi kịch bản / thông tin khoá / bản dịch tăng `rev` lên 1
  (`approve_language` thì không). Nếu `rev` hiện tại khác `rev` client gửi kèm thì
  server từ chối, để hai cửa sổ không đè lên nhau.
- **Giữ bản dịch:** LLM thường gửi lại kịch bản chỉ có tiếng nguồn. `mcp_soan.giu_ban_dich` giữ bản
  dịch ở những chữ nguồn không đổi, và bỏ bản dịch ở chữ đã đổi (vì nó không còn đúng). Danh sách đối
  tượng ghép theo `id`; thuật ngữ ghép theo `goc`.
- **Ngôn ngữ đã duyệt:** nếu sau khi sửa ngôn ngữ đó thiếu bản dịch cho phần mới, nó bị rút khỏi
  `ngon_ngu_ho_tro` và người soạn được báo.
- **Khoá đang xuất bản** bị sửa (`save_course`, `save_node`, `save_translation`, hoặc
  `update_course_info` đổi `safety_note`) thì về **nháp**, giống luật cũ của /admin. Đổi tên, master
  prompt, tài liệu nguồn qua `update_course_info` thì không đổi trạng thái:
  - học viên mới không mở được khoá cho tới khi xuất bản lại;
  - học viên đang học dở vẫn học bản đã ghim.

  Đây là chỗ thô nhất của thiết kế hiện tại. Muốn sửa khoá mà không gỡ nó xuống thì phải tách
  "bản nháp" khỏi "bản sống" trong `kho`, việc này chưa làm.

## Thẩm định (`tham_dinh.py`)

Bài tự chấm thì kết quả dễ đẹp. Bộ tiêu chí thẩm định là **cố định**, không để model tự nghĩ ra. Có 10
tiêu chí, 6 tiêu chí bắt buộc:
- `dung_nguon`, `dap_an_dung`, `suy_ra_duoc`, `de_ro_rang`, `an_toan`, `muc_tieu_khop`.

`submit_review` bị từ chối khi gặp một trong các trường hợp sau:
- sai phiên bản;
- thiếu tiêu chí;
- bằng chứng ngắn dưới 15 ký tự;
- kết luận "đạt" mà một tiêu chí bắt buộc chưa đạt, hoặc còn vấn đề `nghiem_trong`.

**Phiên bản** là băm của bản chiếu kịch bản **về ngôn ngữ nguồn**:
- sửa một chữ thì thẩm định cũ hết hiệu lực;
- thêm bản dịch thì không bị thẩm định lại, vì bản dịch có cổng riêng là duyệt ngôn ngữ.

**Kiểm tự động** chạy cả khi đã thẩm định đạt. Kết quả "đạt" mà máy còn thấy lỗi thì vẫn không xuất
bản được. Máy bắt chắc được các lỗi sau:
- cổng schema;
- đáp án `tinh_so` hoặc `dien_cho_trong` nằm sẵn trong đề;
- hai lựa chọn giống hệt nhau;
- công thức mô phỏng không tính ra số ở giá trị mặc định;
- gán phương pháp `mo_phong` cho nút không khai mô phỏng.

Chỉ cảnh báo, không chặn: câu chọn có ít hơn 3 lựa chọn, khối `loai_dung` một loại mà thiếu
`gioi_han`.

Hướng dẫn trong `review_course` yêu cầu:
- mở cuộc trò chuyện **mới** để thẩm định;
- tự giải từng điểm kiểm trước khi nhìn đáp án;
- ghi bằng chứng cụ thể cho từng tiêu chí.

Server không biết lần thẩm định có diễn ra trong cuộc trò chuyện mới hay không. Đó là giới hạn thật.
Người đỡ ở khâu này là admin, ở hàng chờ duyệt, khi giáo viên chưa có quyền `xuat_ban`.

## Học thử

Khi người gọi là giáo viên (ở `/mcp` hay `/mcp-soan`), các tool học viên chạy với `NGUOI = {hv: "thu-<id giáo viên>", thu: <id giáo viên>}`:

- **Khoá học được:** khoá nháp mình sửa được, cộng mọi khoá đã xuất bản. Khoá nháp học trên **bản sống**. Số bản giả là
  `10^7 + băm(phiên bản)`, nên sửa nội dung xong thì học thử lại từ đầu.
- **Ngôn ngữ:** mọi ngôn ngữ đã dịch đủ đều coi như đã duyệt. Giáo viên thử được bản dịch trước khi
  bấm duyệt.
- **Tiến độ:** nằm ở học viên `thu-…`. `so_lieu.py` và `so_lieu_kt.py` bỏ qua học viên này, nên số
  liệu thật không bị bẩn.

## Admin

Tab **Chờ duyệt** là hàng chờ `cho_duyet`. Mỗi khoá có thẩm định lần cuối, kiểm tự động, ghi chú của
giáo viên. Admin có hai lựa chọn:
- **Xuất bản:** lệnh `xuat_ban` có sẵn.
- **Trả lại:** `kt_tra_lai` kèm lý do. Khoá về nháp, giáo viên thấy lý do trong `get_course`.

Tab **Lớp · Giáo viên** có thêm: quyền từng giáo viên, khoá API (tạo, thu hồi), lệnh `claude mcp add`
để chép.

Tab **Tài khoản** (#42): tạo tài khoản (vai học viên hoặc giáo viên, nối vào người sẵn có hoặc tạo mới),
đặt lại mật khẩu (kết nối cũ chết), khoá / mở khoá. Không bao giờ trả bản băm mật khẩu về trang.
