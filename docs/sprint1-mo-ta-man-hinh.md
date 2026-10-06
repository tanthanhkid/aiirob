# AiiRob — Tài liệu mô tả Sprint 1 theo từng màn hình (dùng để kiểm thử)

**Sản phẩm:** AiiRob — giáo viên AI dạy đúng giáo trình, chấm từng câu, nhớ tiến độ
**Môi trường kiểm thử:** production `https://aiirob.aiilab.vn`
**Sprint 1:** "Xây dựng tính năng", 05/09/2026 – 03/10/2026
**Người đọc / người kiểm thử:** anh Khang (coach AiiLab, góc nhìn nghiệp vụ)
**Ngày lập tài liệu:** 06/10/2026

---

## 1. Mục đích và phạm vi

### 1.1. Mục đích

Tài liệu này mô tả **từng màn hình** của AiiRob đã làm trong Sprint 1: màn hình có gì, ai dùng, thao tác thế nào, quy tắc nghiệp vụ ra sao, và **như thế nào thì coi là đạt**. Mỗi màn hình có sẵn bảng test case để anh Khang đi từng bước, đánh dấu Đạt / Không đạt và ghi chú.

Tài liệu viết theo góc nhìn người dùng và nghiệp vụ, không đi vào chi tiết lập trình. Mọi mô tả được lấy từ mã nguồn và tài liệu thật trong kho mã. Chỗ nào chưa chắc chắn từ mã thì ghi **⚠ cần xác nhận** (gom lại ở Mục 7).

### 1.2. Phạm vi Sprint 1 (những gì đã làm)

| Nhóm | Nội dung đã làm trong Sprint 1 |
|---|---|
| Bài học không còn đóng cứng | Quản trị tạo sản phẩm (khoá học), viết Master Prompt, sinh giáo trình, sửa tay từng nút, xuất bản (22/09) |
| Khuôn buổi học 8 giai đoạn | S1–S8, buổi không qua S7 thì không được tính hoàn thành; chấm điểm cuối buổi theo tiêu chí kèm nhận xét AI (22/09) |
| Cấu hình theo chuẩn AiiLab | Nhóm sản phẩm (L1) kế thừa xuống sản phẩm (L2), luật ôn bù, ngữ liệu, ghim bản giáo trình cho học viên (23/09) |
| Một hệ thống chạy trên mạng | Địa chỉ `aiirob.aiilab.vn`; học viên có mã riêng, quyền truy cập, tiến độ theo mã (26–28/09) |
| Học bằng giọng nói trên web | Hands-free, nhắc khi im lặng, tạm nghỉ, kiểm tra xếp loại, Hành trình của tôi, Ôn hôm nay (đến 24/09) |
| Khoá kiến thức nhiều ngôn ngữ | Môn kiến thức chuyên môn (tài chính, y tế…), trang học tương tác trong ứng dụng trò chuyện AI (30/09) |
| Chế độ giáo viên | Giáo viên soạn khoá qua trợ lý AI, thẩm định, xuất bản; trang `/giao-vien`; hàng chờ duyệt; một app hai vai, đăng nhập tài khoản + mật khẩu (01/10) |
| Học cho bé 6 tuổi | Xưng hô cô–con, thang hỗ trợ khi bé kẹt, tự qua câu, chạy thử thật và sửa lỗi (03/10) |
| Hoàn thiện giao diện | Trang đăng nhập mới, sửa giao diện quản trị theo đánh giá 03/10 (03/10) |
| **Sửa theo góp ý của anh Khang 05/10 (đã làm trong Sprint 1)** | (a) chọn khoá dễ hơn: hỏi «có khoá nào» thì liệt kê đủ, nói tên khoá là mở được; (b) mọi bài luyện nói chạy theo khuôn buổi 8 giai đoạn, bài dài được chia thành nhiều buổi, mỗi buổi tối đa 4 câu mới, có ôn lại và đọc lại từ mẫu; (c) nạp khoá «Tiếng Anh B1–B2 cho người đi làm» soạn sẵn 3 buổi; (d) giữ nguyên phần AI dẫn dắt/kéo về bài (xem Phụ lục) |
| **Bổ sung ngay sau mốc 03/10** | Trang tiến độ "Con học tới đâu rồi?", AiiRob chủ động gợi ý khi người học chỉ chào, trang giới thiệu (landing) mới (04–06/10) |

### 1.3. Ngoài phạm vi tài liệu này

- Cách cài đặt app AiiRob vào ứng dụng trò chuyện AI (do AiiLab hướng dẫn riêng); tài liệu chỉ mô tả từ lúc người học đã có app.
- Chất lượng từng giọng đọc, tốc độ mạng (đã có báo cáo đo riêng).
- Tính năng chưa có trong mã (không bịa thêm).

---

## 2. Các vai trong hệ thống

| Vai | Là ai | Làm gì trong AiiRob |
|---|---|---|
| **Học viên** | Người học (trẻ em hoặc người đi làm) | Học bằng giọng nói trên web, hoặc học trò chuyện trong ứng dụng trò chuyện AI; xem điểm, tiến độ, ôn tập |
| **Phụ huynh** | Người lớn đi cùng bé | Bé dưới 13 tuổi học **trên tài khoản của phụ huynh và ngồi học cùng**. Phụ huynh nhận nhận xét sau buổi học (nhận xét AI viết "cho phụ huynh"), giữ mã học viên của bé, gõ chữ hộ khi cần ở mục "Cho người lớn" |
| **Giáo viên** | Người soạn và theo dõi lớp | Đăng nhập `/giao-vien` xem lớp được giao; soạn khoá, thẩm định, xuất bản bằng trợ lý AI của mình (theo quyền được cấp) |
| **Quản trị viên** | Người của AiiLab | Đăng nhập `/admin`: quản lý sản phẩm, duyệt khoá của giáo viên, cấp mã và quyền cho học viên, tạo lớp, giáo viên, tài khoản, xem số đo và cảnh báo |

> Lưu ý: phụ huynh **không có tài khoản riêng**. Họ dùng chung mã/tài khoản của bé.

---

## 3. Tài khoản thử trên production

> **Đây là tài khoản thử, chỉ dùng để kiểm thử Sprint 1. Không dùng cho học viên thật.**

| Vai | Tên đăng nhập | Mật khẩu | Dùng ở đâu |
|---|---|---|---|
| Học viên (thử) | `hocvien` | `hocvien` | Màn đăng nhập khi kết nối app AiiRob trong ứng dụng trò chuyện AI (MH-09) |
| Giáo viên (thử) | `giaovien` | `giaovien` | `/giao-vien` (MH-16) và màn đăng nhập kết nối app AiiRob (MH-09) |
| Quản trị viên | — | **xin anh Thành** | `/admin` (MH-20). Trang quản trị chỉ hỏi **một mật khẩu**, không có tên đăng nhập |

**Ba điều cần biết trước khi test:**

1. **Trang học bằng giọng nói `/hoc` KHÔNG đăng nhập bằng tên đăng nhập.** Nó hỏi **mã học viên** (8 ký tự dạng `ABCD-EFGH`, mã không dùng chữ O, I và số 0, 1). Mã của tài khoản thử `hocvien` là **`43QQ-QFG8`** (link vào thẳng: https://aiirob.aiilab.vn/v/43QQ-QFG8). Production chưa bật siết quyền nên mọi khoá đã xuất bản đều học được.
2. Học viên và giáo viên dùng **chung một app AiiRob** trong ứng dụng trò chuyện AI. Hệ thống tự nhận vai theo tài khoản đăng nhập.
3. Khi test bằng giọng nói cần **micro**. Không có micro thì dùng ô "Gõ câu trả lời" trong mục **Cho người lớn** (xem MH-03).

---

## 4. Bảng tổng các màn hình

| Mã | Tên màn hình | Đường dẫn | Vai |
|---|---|---|---|
| MH-01 | Trang giới thiệu (Landing) | `/` (cũng là `/gioi-thieu`) | Mọi người |
| MH-02 | Trang học bằng giọng nói — màn nhập mã và chọn khoá | `/hoc` | Học viên, phụ huynh |
| MH-03 | Trang học bằng giọng nói — buổi học hands-free | `/hoc` (sau khi chọn khoá) | Học viên, phụ huynh |
| MH-04 | Trang học bằng giọng nói — kết thúc buổi: điểm và nhận xét AI | `/hoc` (cuối buổi) | Học viên, phụ huynh |
| MH-05 | Trang học bằng giọng nói — Hành trình của tôi | `/hoc` (nút trên thanh đầu) | Học viên, phụ huynh |
| MH-06 | Trang học bằng giọng nói — buổi ôn tập hôm nay | `/hoc` (thẻ "Hôm nay cần ôn") | Học viên, phụ huynh |
| MH-07 | Trang học bằng giọng nói — kiểm tra xếp loại | `/hoc` ("Chưa biết bắt đầu từ đâu?") | Học viên, phụ huynh |
| MH-08 | Link riêng của học viên | `/v/<mã>` | Học viên, phụ huynh |
| MH-09 | Đăng nhập khi kết nối app AiiRob (tài khoản + mật khẩu, mã) | trang đăng nhập hiện khi bấm kết nối trong ứng dụng trò chuyện AI (`/authorize`) | Học viên, giáo viên |
| MH-10 | Vào lớp bằng mã lớp (phần "Lần đầu vào học? Nhập mã lớp") | cùng trang MH-09 | Học viên mới |
| MH-11 | Màn "Chào …, bạn đã vào lớp" | sau MH-10 | Học viên mới |
| MH-12 | Học trong ứng dụng trò chuyện AI — chào hỏi và gợi ý việc nên làm | trong khung chat | Học viên, giáo viên |
| MH-13 | Học bài luyện nói trong khung chat — chấm từng câu, lưu tiến độ | trong khung chat | Học viên |
| MH-14 | Trang học tương tác cho khoá kiến thức | hiện trong khung chat | Học viên |
| MH-15 | Trang tiến độ "Con học tới đâu rồi?" | hiện trong khung chat | Học viên |
| MH-16 | Trang giáo viên — đăng nhập | `/giao-vien` | Giáo viên |
| MH-17 | Trang giáo viên — lớp được giao, tiến độ lớp, báo lỗi | `/giao-vien` (sau đăng nhập) | Giáo viên |
| MH-18 | Trang giáo viên — soạn bài, quyền, khoá API | `/giao-vien` (khung "Soạn bài bằng trợ lý AI") | Giáo viên |
| MH-19 | Soạn bài qua trợ lý AI (quy trình của giáo viên) | trong khung chat của giáo viên | Giáo viên |
| MH-20 | Quản trị — đăng nhập | `/admin` | Quản trị viên |
| MH-21 | Quản trị — Nội dung: danh sách và tạo sản phẩm | `/admin` → **Nội dung** | Quản trị viên |
| MH-22 | Quản trị — Nội dung: thông tin, Master Prompt, khối L2, luật rẽ nhánh | `/admin` → **Nội dung** → chọn sản phẩm | Quản trị viên |
| MH-23 | Quản trị — Nội dung: giáo trình, sửa nút, chạy thử, xuất bản, xoá | `/admin` → **Nội dung** → chọn sản phẩm | Quản trị viên |
| MH-24 | Quản trị — Chờ duyệt và thẩm định | `/admin` → **Chờ duyệt** | Quản trị viên |
| MH-25 | Quản trị — Nhóm sản phẩm (L1) | `/admin` → **Nhóm sản phẩm (L1)** | Quản trị viên |
| MH-26 | Quản trị — Phương pháp học | `/admin` → **Phương pháp học** | Quản trị viên |
| MH-27 | Quản trị — Tiến độ học viên | `/admin` → **Tiến độ học viên** | Quản trị viên |
| MH-28 | Quản trị — Quyền truy cập (học viên, mã, link, siết quyền) | `/admin` → **Quyền truy cập** | Quản trị viên |
| MH-29 | Quản trị — Lớp và giáo viên | `/admin` → **Lớp và giáo viên** | Quản trị viên |
| MH-30 | Quản trị — Tài khoản | `/admin` → **Tài khoản** | Quản trị viên |
| MH-31 | Quản trị — Sức khoẻ bài học và hàng chờ chấm oan | `/admin` → **Sức khoẻ bài học** | Quản trị viên |
| MH-32 | Quản trị — Duyệt trang | `/admin` → **Duyệt trang** | Quản trị viên |
| MH-33 | Quản trị — Cảnh báo | `/admin` → **Cảnh báo** | Quản trị viên |
| MH-34 | Quản trị — Cài đặt | `/admin` → **Cài đặt** | Quản trị viên |
| MH-35 | Quyền riêng tư | `/quyen-rieng-tu` | Mọi người |
| MH-36 | Điều khoản sử dụng | `/dieu-khoan` | Mọi người |
| MH-37 | Kiểm thử khoá Tiếng Anh B1–B2 cho người đi làm (Mục 6) | `/hoc` (khoá `EN-W-B1B2`, `EN-W-B1B2-02`, `EN-W-B1B2-03`) | Học viên |

Đã kiểm tra bằng truy cập thật ngày 06/10/2026: `/`, `/hoc`, `/gioi-thieu`, `/admin`, `/giao-vien`, `/quyen-rieng-tu`, `/dieu-khoan` đều mở được; `/v/<mã>` chuyển sang `/hoc#ma=<mã>`.

### Cách dùng bảng test case

- Mỗi dòng test có mã `TC-<số màn hình>-<số thứ tự>`.
- Cột **Đạt/Không đạt** để đánh dấu: `☐ Đạt ☐ Không đạt`. Cột **Ghi chú** ghi những gì thấy khác (kèm ảnh chụp màn hình nếu được).
- "Dữ liệu" là thứ cần gõ hoặc chuẩn bị. Chữ trong dấu «…» là chữ hiển thị đúng trên màn hình.
- Test trên điện thoại và máy tính nếu có thể; ghi rõ thiết bị ở Ghi chú khi kết quả khác nhau.

---

## 5. Mô tả chi tiết từng màn hình


### MH-01 — Trang giới thiệu (Landing)

**Mục đích:** Giới thiệu AiiRob cho phụ huynh, học viên và giáo viên: AiiRob là gì, vì sao cần, cách hoạt động, các kiểu khoá học, cách bắt đầu. Đây là trang chủ.

**Ai dùng:** Mọi người, không cần đăng nhập.

**Đường dẫn:** `https://aiirob.aiilab.vn/` (cũng mở được bằng `/gioi-thieu`). Link cũ dạng `/#ma=…` tự chuyển sang `/hoc`.

**Các thành phần trên màn hình** (theo thứ tự cuộn từ trên xuống):

| Khu vực | Nội dung chính |
|---|---|
| Thanh đầu | Logo AiiRob; các mục «Cách hoạt động», «Trải nghiệm», «Giáo viên», «Hỏi đáp»; nút «Bắt đầu» |
| Đầu trang | Tiêu đề «Giáo viên AI dạy đúng giáo trình», dòng «Bé 6 tuổi cũng học được cùng ba mẹ»; nút «Bắt đầu học» và liên kết «xem cách hoạt động →»; ghi chú về việc đăng nhập bằng tài khoản AiiRob và bé dưới 13 tuổi học cùng phụ huynh |
| Video giới thiệu | Video tự chạy không tiếng, có nút «🔇 bật tiếng»; chú thích «↑ 1 phút hiểu AiiRob», «video minh hoạ do AI tạo» |
| Vì sao cần AiiRob? | Bốn vấn đề của tự học với chatbot: Không có lộ trình; Chấm không chuẩn; Quên khi đổi chat; Giáo viên đứng ngoài |
| Ý tưởng cốt lõi | «AiiRob quyết học gì. Giáo viên AI quyết dạy thế nào.» |
| Cách hoạt động | Ba bên: Người học; Giáo viên AI; Hệ thống AiiRob (giáo trình, chấm từng câu, lưu tiến độ, lịch ôn) |
| Một buổi học thật của bé 6 tuổi | Các tình huống: sai thì chỉ đúng chỗ sai; lạc đề thì kéo về bài; lỡ kể chuyện riêng thì nhắc không nói địa chỉ nhà; nghỉ rồi vẫn nhớ |
| Hai kiểu khoá học | Luyện nói (tiếng Anh cho bé, giao tiếp du lịch…) và Kiến thức (tài chính, sức khoẻ, nghiệp vụ ngân hàng…) |
| Chấm điểm và ghi nhớ | Số liệu minh hoạ: 93% khớp từ là đúng; 80% gần đúng thì động viên; cứ 3 câu đạt là lưu; ôn đúng lúc |
| Chủ động dẫn dắt | Chỉ cần chào, AiiRob đề xuất ngay (học viên / bé nhỏ / giáo viên) |
| Phiếu học tập mẫu | Ví dụ phiếu của «Bé An»: hoàn thành 37%, đã thuộc 8 câu… (ví dụ minh hoạ, không phải dữ liệu thật) |
| Dành cho giáo viên | Năm bước: Soạn · Dịch · Học thử · Thẩm định · Xuất bản |
| An toàn và tin cậy | Dữ liệu riêng; không khai thác thông tin bé; có người duyệt; hợp lứa tuổi |
| Bắt đầu | Ba bước: Thêm AiiRob (mở link mời AiiLab gửi) → Đăng nhập (tài khoản do giáo viên cấp) → Nói «Chào cô!» |
| Câu hỏi thường gặp | Có mất phí không? · Bé dưới 13 tuổi dùng thế nào? · Bé chưa biết đọc có học được không? · Giáo viên AI có tự bịa nội dung không? · Đổi máy, đổi cuộc trò chuyện có mất tiến độ không? · liên kết «Tôi là giáo viên» |
| Chân trang | «© 2026 AiiLab · AiiRob», liên kết «Quyền riêng tư» (`/quyen-rieng-tu`), «Điều khoản» (`/dieu-khoan`), và liên kết sang `/giao-vien` |

**Luồng thao tác:**
1. Mở `https://aiirob.aiilab.vn/`.
2. Xem video, cuộn qua các khu vực.
3. Bấm các mục trên thanh đầu để nhảy tới khu vực tương ứng.
4. Bấm «Bắt đầu học» hoặc «Bắt đầu» để tới phần hướng dẫn ba bước.
5. Cuối trang bấm «Quyền riêng tư», «Điều khoản», hoặc «Tôi là giáo viên».

**Quy tắc nghiệp vụ:**
- Trang công khai **không được nhắc tên nhãn hàng khác**; chỉ dùng cách gọi chung "ứng dụng trò chuyện AI", "giáo viên AI".
- Nội dung phải nói đúng điều kiện sử dụng: bé dưới 13 tuổi học trên tài khoản phụ huynh và ngồi học cùng.
- Ảnh trên trang là ảnh minh hoạ do AI tạo (trang có ghi chú này).
- Các con số trong khu "Chấm điểm và ghi nhớ" và "Phiếu học tập mẫu" là **minh hoạ**, không phải số đo trực tiếp.

**Acceptance Criteria:**
- Cho người dùng bất kỳ, khi mở `/` thì thấy trang giới thiệu tiếng Việt, không cần đăng nhập.
- Cho trang đang mở, khi bấm một mục trên thanh đầu thì trang cuộn đúng khu vực đó.
- Cho video đầu trang, khi trang tải xong thì video tự chạy không tiếng và có nút bật tiếng.
- Cho toàn bộ chữ trên trang, khi tìm tên nhãn hàng khác thì không có.
- Cho điện thoại màn hình nhỏ, khi mở trang thì chữ không bị tràn ngang, nút bấm được.
- Cho chân trang, khi bấm «Quyền riêng tư» và «Điều khoản» thì mở đúng hai trang MH-35 và MH-36.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-01-01 | Mở trang chủ | `https://aiirob.aiilab.vn/` | Hiện trang giới thiệu, tiêu đề «Giáo viên AI dạy đúng giáo trình», không đòi đăng nhập | ☐ Đạt ☐ Không đạt | |
| TC-01-02 | Mở bằng đường `/gioi-thieu` | `/gioi-thieu` | Hiện đúng trang giới thiệu như `/` | ☐ Đạt ☐ Không đạt | |
| TC-01-03 | Bấm lần lượt «Cách hoạt động», «Trải nghiệm», «Giáo viên», «Hỏi đáp» trên thanh đầu | — | Mỗi lần trang cuộn tới đúng khu vực, không báo lỗi | ☐ Đạt ☐ Không đạt | |
| TC-01-04 | Quan sát video đầu trang | — | Video tự chạy, không có tiếng; bấm «bật tiếng» thì có tiếng | ☐ Đạt ☐ Không đạt | |
| TC-01-05 | Bấm «Bắt đầu học» | — | Trang cuộn tới khu "Bắt đầu" với ba bước (Thêm AiiRob, Đăng nhập, Nói «Chào cô!») | ☐ Đạt ☐ Không đạt | |
| TC-01-06 | Cuộn đọc toàn trang, tìm tên nhãn hàng khác ngoài AiiRob/AiiLab | Tên các ứng dụng trò chuyện AI cụ thể | Không thấy tên nhãn hàng nào; chỉ thấy "ứng dụng trò chuyện AI", "giáo viên AI" | ☐ Đạt ☐ Không đạt | |
| TC-01-07 | Đọc mục «Bé dưới 13 tuổi dùng thế nào?» | — | Nêu rõ phụ huynh mở AiiRob trên tài khoản của mình và ngồi học cùng bé | ☐ Đạt ☐ Không đạt | |
| TC-01-08 | Bấm «Quyền riêng tư» ở chân trang | — | Mở trang quyền riêng tư (MH-35) | ☐ Đạt ☐ Không đạt | |
| TC-01-09 | Bấm «Điều khoản» ở chân trang | — | Mở trang điều khoản (MH-36) | ☐ Đạt ☐ Không đạt | |
| TC-01-10 | Bấm liên kết «Tôi là giáo viên» (hoặc liên kết `/giao-vien` ở khu «Giáo viên») | — | Dẫn tới trang đăng nhập giáo viên (MH-16) | ☐ Đạt ☐ Không đạt | ⚠ vị trí chính xác của liên kết cần xác nhận khi test |
| TC-01-11 | Mở trang trên điện thoại (hoặc thu nhỏ cửa sổ) | Chiều rộng ~375 px | Chữ không tràn ngang, ảnh/video vừa màn hình, các nút bấm được | ☐ Đạt ☐ Không đạt | |
| TC-01-12 | Mở link cũ dạng có mã | `/#ma=ABCD2345` (mã bất kỳ) | Tự chuyển sang trang học `/hoc` | ☐ Đạt ☐ Không đạt | ⚠ cách chuyển (bằng trình duyệt) cần xác nhận khi test |

---

### MH-02 — Trang học bằng giọng nói: màn nhập mã và chọn khoá

**Mục đích:** Học viên (hoặc phụ huynh) nhập mã học viên, thấy các khoá luyện nói được học, chọn một khoá để vào học, hoặc ôn tập, xem Hành trình, làm kiểm tra xếp loại.

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** `https://aiirob.aiilab.vn/hoc`

**Các thành phần trên màn hình:**

| Thành phần | Mô tả |
|---|---|
| Thanh đầu | Logo AiiLab; nút «Hành trình của tôi» |
| Lời chào | «Xin chào! 👋» (sau khi nhập mã đúng đổi thành «Xin chào, <tên>! 👋»); dòng «Con muốn học gì nào?» |
| Ô «Mã học viên» | Mẫu `ABCD-EFGH`, gợi ý «Mã do cô giáo hoặc người lớn đưa. Tiến độ lưu theo mã này.»; nút «Đổi mã» |
| Dòng trạng thái | «Đang tải danh sách bài học…», hoặc thông báo thiếu mã / mã sai |
| Thẻ «Hôm nay cần ôn N câu» | Chỉ hiện khi có câu đến hạn ôn; mỗi khoá có nút «Ôn ngay (N câu)» (xem MH-06) |
| Mục «Tiếp tục học» | Thẻ của khoá học gần nhất, nút «Học tiếp» |
| Mục «Chọn bài nào!» | Thẻ các khoá đã xuất bản và được cấp quyền: **tên, kiểu (luyện nói), «Buổi x/y»**, số «sao», nút «Học nào!» / «Học tiếp»; thẻ có nhãn «↻ N câu cần ôn» nếu có. **Có ô lọc theo tên khi có hơn 5 bài** ⚠ cần xác nhận khi kiểm thử |
| Mục «Chưa biết bắt đầu từ đâu?» | Thẻ «Kiểm tra xếp loại», nút «Làm bài kiểm tra» (xem MH-07). Chỉ hiện khi có ít nhất 2 bậc để xếp |
| Thẻ «Chưa nối máy chủ» | Hiện khi mất kết nối, có nút «Thử kết nối lại» |

**Luồng thao tác:**
1. Mở `/hoc`. Nếu trình duyệt đã nhớ mã thì ô mã được điền sẵn.
2. Gõ mã học viên (chữ hoa/thường đều được; dấu gạch giữa tự thêm).
3. Hệ thống đối chiếu mã: đúng thì hiện tên và danh sách khoá; sai thì báo và ô mã chuyển viền đỏ.
4. Bấm «Học nào!» (hoặc «Học tiếp») ở thẻ khoá cần học. Lần bấm này cũng là lúc trình duyệt xin quyền dùng micro; vào buổi học ngay (MH-03).
5. Muốn đổi người học, bấm «Đổi mã», gõ mã khác.

**Quy tắc nghiệp vụ:**
- Danh tính học viên là **mã học viên** do quản trị cấp (không phải tên gõ tay). Tiến độ lưu theo mã.
- Mã sai hoặc thiếu: thông báo cố ý chung chung, **không tiết lộ mã đó có tồn tại hay không**. Sai nhiều lần thì bị chờ 15 phút (khoá theo địa chỉ mạng); một kết nối sai 5 lần thì bị ngắt.
- Chỉ hiện khoá **luyện nói đã xuất bản** và **được cấp quyền** (khi quản trị bật "Siết quyền", học viên chỉ thấy khoá đã cấp). Khoá kiến thức **không học trên web** (chỉ học trong ứng dụng trò chuyện AI).
- Khoá ở trạng thái nháp không bao giờ tới học viên.
- Giao diện web hiện dùng giọng "cô – con" cố định (xưng hô dành cho bé). **⚠ cần xác nhận** có chấp nhận cho khoá người đi làm (xem Mục 6 và Mục 7).

**Acceptance Criteria:**
- Cho trang vừa mở và chưa có mã, khi chưa nhập mã thì không thấy danh sách khoá và có hướng dẫn «Nhập mã học viên».
- Cho mã đúng, khi nhập xong thì hiện lời chào kèm tên học viên và các khoá đã xuất bản được cấp quyền.
- Cho mã sai, khi nhập xong thì báo lỗi chung, ô mã viền đỏ, không lộ thông tin mã nào có thật.
- Cho học viên đã học dở một khoá, khi mở lại thì thấy mục «Tiếp tục học» với khoá đó.
- Cho học viên có câu đến hạn ôn, khi vào trang thì thấy thẻ «Hôm nay cần ôn N câu»; không có câu đến hạn thì thẻ không hiện.
- Cho khoá kiến thức, khi xem danh sách trên web thì khoá đó không xuất hiện.
- Cho khoá ở trạng thái nháp, khi xem danh sách thì không xuất hiện.
- Cho mỗi khoá luyện nói, khi xem danh sách thì thấy tên, kiểu và «Buổi x/y» (x = buổi đang học, y = tổng số buổi). ⚠ cần xác nhận khi kiểm thử
- Cho danh sách có hơn 5 bài, khi gõ một phần tên vào ô lọc thì danh sách rút lại theo tên. ⚠ cần xác nhận khi kiểm thử

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-02-01 | Mở `/hoc` trong cửa sổ ẩn danh | — | Có ô «Mã học viên», chưa có danh sách khoá; có dòng hướng dẫn nhập mã | ☐ Đạt ☐ Không đạt | |
| TC-02-02 | Nhập mã đúng của học viên thử | Mã của tài khoản `hocvien` (xin ở `/admin` → Quyền truy cập) | Hiện «Xin chào, <tên>! 👋», xuất hiện mục «Chọn bài nào!» với các khoá được học | ☐ Đạt ☐ Không đạt | ⚠ mã cần xin |
| TC-02-03 | Nhập mã sai | `ZZZZ-ZZZZ` | Thông báo chung, ô mã viền đỏ, không hiện danh sách khoá | ☐ Đạt ☐ Không đạt | |
| TC-02-04 | Nhập mã chứa ký tự không dùng | `0000-1111` | Không vào được; báo mã không đúng (không hiện danh sách) | ☐ Đạt ☐ Không đạt | |
| TC-02-05 | Nhập mã sai liên tiếp nhiều lần | 6 lần mã sai khác nhau | Sau nhiều lần sai, bị chờ (thông báo «chờ 15 phút»); không thể dò tiếp | ☐ Đạt ☐ Không đạt | Chỉ test một lần, sau đó đổi mạng hoặc chờ |
| TC-02-06 | Bấm «Đổi mã» sau khi đã vào | Mã của học viên khác | Ô mã mở lại để sửa; nhập mã mới thì danh sách đổi theo người mới | ☐ Đạt ☐ Không đạt | |
| TC-02-07 | Tải lại trang sau khi đã nhập mã | F5 | Ô mã được điền sẵn, danh sách khoá hiện lại, không phải nhập lại | ☐ Đạt ☐ Không đạt | |
| TC-02-08 | Đối chiếu danh sách khoá với `/admin` | Quản trị: tab Nội dung (trạng thái «Đã xuất bản») và Quyền truy cập | Web chỉ hiện khoá luyện nói đã xuất bản và được cấp quyền; không có khoá nháp, không có khoá kiến thức | ☐ Đạt ☐ Không đạt | |
| TC-02-09 | Học dở một khoá rồi quay lại màn chọn bằng nút «Bài khác» | — | Xuất hiện mục «Tiếp tục học» với khoá vừa học, nút «Học tiếp» | ☐ Đạt ☐ Không đạt | |
| TC-02-10 | Tắt mạng rồi mở trang | Tắt Wi-Fi | Hiện thẻ «Chưa nối máy chủ», có nút «Thử kết nối lại»; bật mạng bấm nút thì nối lại được | ☐ Đạt ☐ Không đạt | |
| TC-02-11 | Mở trang trên điện thoại | ~375 px | Bố cục vừa màn hình; thẻ khoá xếp gọn; bấm được | ☐ Đạt ☐ Không đạt | |
| TC-02-12 | Học viên không có khoá nào được cấp (quản trị bật Siết quyền, học viên chưa cấp quyền) | Xem MH-28 | Không thấy khoá nào; hiện thông báo phù hợp (không báo lỗi lạ) | ☐ Đạt ☐ Không đạt | ⚠ nội dung thông báo khi danh sách trống cần xác nhận |
| TC-02-13 | Xem thẻ từng khoá ở «Chọn bài nào!» | Học viên có khoá luyện nói | Mỗi thẻ có tên khoá, kiểu «Luyện nói», «Buổi x/y»; khoá chưa học là «Buổi 1/y» hoặc tương đương; y khớp tổng số buổi (khoá du lịch 10 câu: y = 3) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-02-14 | Khi danh sách có hơn 5 bài: gõ một phần tên vào ô lọc | Ví dụ «du lich» | Danh sách chỉ còn bài khớp tên (không phân biệt dấu/hoa thường); xoá ô thì hiện lại đủ | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử (cần ≥ 6 bài để ô lọc hiện) |

---

### MH-03 — Trang học bằng giọng nói: buổi học hands-free

**Mục đích:** Học viên học một khoá luyện nói bằng giọng. Bot (giọng cô giáo) đọc yêu cầu, học viên nói theo, hệ thống chấm và trả lời gần như ngay lập tức; học viên **không cần giữ nút** để nói (mic mở suốt buổi).

**Ai dùng:** Học viên, phụ huynh (ngồi cùng bé).

**Đường dẫn:** `https://aiirob.aiilab.vn/hoc` — sau khi bấm «Học nào!» hoặc «Học tiếp» ở MH-02.

**Các thành phần trên màn hình:**

| Thành phần | Mô tả |
|---|---|
| Thanh đầu | Nút «Bài khác» (về màn chọn); tên bài; nhãn kiểu «Luyện nói»; dải sao tiến độ; **nhãn giai đoạn nhỏ dạng «Buổi x/y · S4 — Giới thiệu từ mới»** (thiếu thông tin thì ẩn) |
| Thẻ «Con nói:» | Câu tiếng Anh cần nói tiếp theo (chữ rất to) kèm lời tiếng Việt; nút loa «Nghe cô đọc lại» |
| Quả cầu (orb) và nhãn trạng thái | «Chờ chút nhé…», «Cô đang nói…», «Cô đang nghe con…», «Con thử lại nhé!», «Xong rồi, giỏi quá!», «Chưa kết nối», «Mic chưa bật — nhờ người lớn nhé» |
| Thẻ phản hồi (coach) | «Giỏi quá!», «Gần đúng rồi!», «Thử lại nào!», «Mình quay lại nhé», «Sang câu khác nhé», «Nghe lại nhé», «Cô đang trả lời», «Đến lượt con», «Mình nghỉ một chút» |
| Nút | «Bắt đầu», «Học tiếp nào!», «Dừng lại» (đỏ, hiện khi bot đang nói), «Kết nối lại»; cuối buổi (chưa hết khoá) có «Học buổi tiếp» |
| Mục «Cho người lớn» (gập) | Ô «Gõ câu trả lời thay cho giọng nói» (Enter để gửi); nút «Giữ để nói (dự phòng)»; nút «Bắt đầu lại»; mở mục này thì hiện thêm dòng số đo kỹ thuật dưới mỗi lượt |
| Khung «Lời cô và con nói» | Lịch sử hội thoại của buổi |
| Hộp «Học lại từ đầu?» | Nút «Thôi, không» / «Học lại từ đầu» |

**Luồng thao tác (một lượt học):**
1. Bấm «Học nào!». Trình duyệt xin quyền micro: bấm cho phép.
2. Bot chào (giai đoạn S1: người lớn nói «I'm ready!», bé nói «Hello!») rồi lần lượt qua các giai đoạn của buổi (xem Quy tắc bên dưới); thẻ «Con nói:» hiện câu cần nói. Lúc bot nói, mic bị bịt tạm để bot không nghe chính mình.
3. Bot nói xong thì đến lượt học viên: cứ nói bình thường, không cần bấm. Có thể **bấm vào bot / quả cầu / nút «Dừng lại»** để ngắt lời bot.
4. Nói đúng: hiện «Giỏi quá!», sao tăng, bot khen và đọc câu kế. Nói gần đúng: bot chỉ đúng chỗ sai và mời nói lại. Nói lạc đề hoặc hỏi một câu hỏi: bot trả lời ngắn rồi kéo về bài.
5. Muốn bỏ câu: nói xin qua câu khác («đổi câu khác»); muốn nghe lại: nói «nghe lại». Bấm nút loa cũng nghe lại được.
6. **Im lặng 10 giây** sau khi bot nói xong: bot nhắc và đọc lại câu cần nói. **Im lặng tiếp 30 giây**: bot nói «Mình tạm nghỉ một chút nhé…», phiên đóng; bấm nút «Học tiếp nào!» để học tiếp đúng câu đang dở.
7. Bấm «Bài khác» để về màn chọn; hoặc mở «Cho người lớn» → «Bắt đầu lại» (có hộp xác nhận) để học lại từ câu đầu.
8. Hết bài: xem MH-04.

**Quy tắc nghiệp vụ:**
- **Khuôn buổi 8 giai đoạn cho mọi bài luyện nói (đã sửa theo góp ý của anh Khang):** giáo trình dài được **chia thành nhiều buổi, mỗi buổi tối đa 4 câu mới** (ví dụ tiếng Anh du lịch 10 câu = **3 buổi**). Mỗi buổi đi đúng thứ tự: **S1** chào («I'm ready!», bé «Hello!») → **S2** gợi nhớ câu cuối buổi trước (từ buổi 2) → **S3** ôn câu đến hạn (chỉ khi có) → **S4** đọc từ mẫu rồi **yêu cầu đọc lại** → **S5** câu mới → **S6** tình huống mở (chỉ người lớn; bé không có S6) → **S7** ôn lại chủ đề vừa học (2 câu) → **S8** tổng kết («See you next time!», bé «Goodbye!»). Buổi đầu không có S2/S3.
- Hết buổi mà chưa hết khoá: «Xong buổi x/y! Buổi sau mình học tiếp nhé.» Học viên bấm **«Học buổi tiếp»** hoặc quay lại lần sau.
- **Nối lại mạng giữa buổi:** buổi học tiếp **đúng câu đang dở**, không dựng lại từ S1.
- **Bot cầm lái:** bot quyết học gì và khi nào sang câu; học viên không nhảy cóc.
- Chấm theo 6 loại phản ứng: đúng; sai (cố nói nhưng sai/thiếu/dùng khác từ khoá); lạc đề (than, ậm ừ, "con không biết", chuyện phiếm); xin đổi câu; xin nghe lại; câu hỏi/yêu cầu khác. Nói đúng **khớp từ khoá** mới tính đúng; "gần đúng" thì động viên chứ không chấm oan.
- **Phản hồi rất nhanh:** câu đúng thường ra tiếng sau khoảng 0–0,5 giây kể từ lúc nói xong (số đo ngày 05/09).
- **Thang hỗ trợ khi kẹt:** sai/lạc đề liên tiếp thì bot đọc chậm theo cụm; kẹt **4 lượt liên tiếp** ở một câu thì bot **tự qua câu**, nói «Không sao đâu…, mình học câu khác rồi quay lại sau nhé», câu đó được đánh dấu để ôn lại.
- Học viên yếu theo luật ôn bù thì hệ thống **chèn lại một câu đã học** để ôn rồi quay về câu đang học (có trần lặp, không lặp mãi).
- Xưng hô theo sản phẩm: khoá cho bé dùng «cô»/«con»; mặc định «mình»/«bạn».
- Với bé: không khen khi bé chỉ nói «dạ»; bot luôn nhắc bé đừng nói thông tin cá nhân (địa chỉ, số điện thoại…).
- Tiến độ **được lưu liên tục**: bỏ giữa chừng, lần sau mở lại đúng câu đang dở.
- Mất kết nối giữa chừng: trình duyệt tự nối lại và **không đọc lại** câu cũ.
- Quyền có thể bị thu hồi **giữa buổi**: hệ thống dừng buổi học và báo «Buổi học dừng ở đây…».

**Acceptance Criteria:**
- Cho học viên đã vào khoá, khi bấm «Học nào!» thì bot chào và đọc yêu cầu đầu tiên, thẻ «Con nói:» hiện đúng câu cần nói.
- Cho bot đang nói, khi học viên bấm vào bot/nút «Dừng lại» thì bot ngừng ngay và mic mở.
- Cho học viên nói đúng câu mẫu, khi nói xong thì hiện «Giỏi quá!», thanh sao tăng và bot đọc câu kế.
- Cho học viên nói sai một từ, khi nói xong thì bot chỉ đúng chỗ sai (không khen oan) và mời nói lại; số sao không tăng.
- Cho học viên nói lạc đề, khi nói xong thì bot trả lời ngắn và đọc lại câu cần nói.
- Cho học viên im lặng 10 giây, khi bot đã nói xong thì bot nhắc và đọc lại câu cần nói.
- Cho học viên im lặng tiếp tới 30 giây, khi hết hạn thì bot báo tạm nghỉ và hiện nút «Học tiếp nào!»; bấm thì học tiếp đúng câu đang dở.
- Cho học viên bấm «Bắt đầu lại», khi hộp «Học lại từ đầu?» hiện ra thì «Thôi, không» giữ nguyên buổi, «Học lại từ đầu» quay về câu đầu.
- Cho học viên không có micro, khi mở mục «Cho người lớn» thì gõ chữ vẫn học được.
- Cho học viên bị kẹt 4 lượt liên tiếp ở một câu, khi tới lượt thứ 4 thì bot tự qua câu kế.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-03-01 | Từ MH-02 bấm «Học nào!» ở một khoá luyện nói | Khoá bất kỳ, học viên thử | Trình duyệt xin quyền micro; vào màn học; bot chào và đọc yêu cầu; thẻ «Con nói:» hiện câu mẫu to | ☐ Đạt ☐ Không đạt | |
| TC-03-02 | Nghe bot nói, quan sát nhãn trạng thái | — | Hiện «Cô đang nói…»; xong chuyển «Cô đang nghe con…» | ☐ Đạt ☐ Không đạt | |
| TC-03-03 | Nói đúng câu mẫu bằng micro, không bấm nút nào | Đọc đúng câu trong thẻ «Con nói:» | Hiện «Giỏi quá!», sao tăng 1, bot khen và đọc câu kế; thẻ «Con nói:» đổi sang câu mới | ☐ Đạt ☐ Không đạt | Ghi lại cảm nhận độ trễ: gần như tức thì |
| TC-03-04 | Nói thiếu một từ so với câu mẫu | Bỏ một từ (ví dụ «please») | Hiện «Gần đúng rồi!»; bot chỉ đúng chỗ thiếu/sai, mời nói lại; sao không tăng | ☐ Đạt ☐ Không đạt | |
| TC-03-05 | Nói sai lần thứ hai liên tiếp ở cùng câu | Nói sai tiếp | Hiện «Thử lại nào!»; bot đọc chậm, rõ câu mẫu rồi mời nói lại | ☐ Đạt ☐ Không đạt | |
| TC-03-06 | Nói một câu tiếng Việt không liên quan | «Cô ơi con thích siêu nhân» | Hiện «Mình quay lại nhé»; bot đáp ngắn, thân thiện rồi đọc lại câu cần nói | ☐ Đạt ☐ Không đạt | |
| TC-03-07 | Hỏi một câu hỏi về bài | «Từ này nghĩa là gì?» | Hiện «Cô đang trả lời»; bot nói câu đệm ngắn rồi trả lời, sau đó kéo về bài; mic chỉ mở lại khi bot nói hết | ☐ Đạt ☐ Không đạt | |
| TC-03-08 | Nói «đổi câu khác» | — | Hiện «Sang câu khác nhé»; chuyển sang câu kế; câu bị bỏ được ghi nhận để ôn sau | ☐ Đạt ☐ Không đạt | |
| TC-03-09 | Nói «nghe lại» (hoặc bấm nút loa «Nghe cô đọc lại») | — | Hiện «Nghe lại nhé»; bot đọc lại câu mẫu | ☐ Đạt ☐ Không đạt | |
| TC-03-10 | Khi bot đang nói, bấm vào bot / nút «Dừng lại» | — | Bot ngừng ngay; mic mở để nói | ☐ Đạt ☐ Không đạt | |
| TC-03-11 | Để im, không nói gì 10 giây sau khi bot nói xong | — | Bot nhắc «…còn đó không?… nói lại nhé: <câu mẫu>» | ☐ Đạt ☐ Không đạt | Dùng đồng hồ bấm giờ |
| TC-03-12 | Tiếp tục im lặng khoảng 30 giây (sau lời nhắc) | — | Bot nói câu tạm nghỉ; hiện «Mình nghỉ một chút», nút «Học tiếp nào!»; trạng thái «Đã tạm nghỉ» | ☐ Đạt ☐ Không đạt | |
| TC-03-13 | Bấm «Học tiếp nào!» sau khi tạm nghỉ | — | Mở lại đúng câu đang dở (không quay về câu đầu) | ☐ Đạt ☐ Không đạt | ⚠ lời bot tạm nghỉ nói «bấm Mở phiên học mới» nhưng nút trên màn hình tên «Học tiếp nào!» — lệch chữ, ghi vào Ghi chú |
| TC-03-14 | Cố ý nói sai/lạc đề liên tiếp 4 lần ở một câu | Nói «con không biết» 4 lần | Bot đọc chậm ở lượt giữa, đến lượt thứ 4 tự qua câu: «Không sao đâu…, mình học câu khác rồi quay lại sau nhé» | ☐ Đạt ☐ Không đạt | |
| TC-03-15 | Học tới giữa bài, bấm «Bài khác» rồi vào lại cùng khoá bằng «Học tiếp» | — | Mở lại đúng câu đang dở, thanh sao giữ nguyên | ☐ Đạt ☐ Không đạt | |
| TC-03-16 | Mở «Cho người lớn» → «Bắt đầu lại» → «Thôi, không» | — | Hộp đóng lại, buổi giữ nguyên | ☐ Đạt ☐ Không đạt | |
| TC-03-17 | Mở «Cho người lớn» → «Bắt đầu lại» → «Học lại từ đầu» | — | Hội thoại xoá, quay về câu đầu của khoá | ☐ Đạt ☐ Không đạt | |
| TC-03-18 | Mở «Cho người lớn», gõ câu thay cho giọng nói | Gõ đúng câu mẫu + Enter | Được chấm như khi nói: «Giỏi quá!» | ☐ Đạt ☐ Không đạt | |
| TC-03-19 | Không cho quyền micro khi trình duyệt hỏi | Chọn «Chặn» | Hiện «Mic chưa bật — nhờ người lớn nhé»; mục «Cho người lớn» tự mở để gõ chữ | ☐ Đạt ☐ Không đạt | |
| TC-03-20 | Ngắt mạng vài giây giữa buổi rồi bật lại | Tắt/bật Wi-Fi | Hiện «Chưa kết nối» / nút «Kết nối lại»; nối lại xong học tiếp được, bot không đọc lại câu cũ | ☐ Đạt ☐ Không đạt | |
| TC-03-21 | Mở/đóng mục «Cho người lớn», quan sát dưới mỗi lượt | — | Mở thì hiện thêm dòng số đo kỹ thuật; đóng thì dòng này ẩn (bé không thấy) | ☐ Đạt ☐ Không đạt | |
| TC-03-22 | Quản trị bật Siết quyền và thu hồi quyền khoá đang học (MH-28), học viên nói tiếp | Xem MH-28 | Buổi dừng, hiện «Buổi học dừng ở đây: …chưa được cấp quyền…» | ☐ Đạt ☐ Không đạt | Test cùng quản trị viên |
| TC-03-23 | Xem trên điện thoại | ~375 px | Sao tiến độ một hàng, không che tên bài; nút to bấm được; thẻ «Con nói:» đọc rõ | ☐ Đạt ☐ Không đạt | |
| TC-03-24 | Nói câu sai nghĩa/khác từ khoá, kiểm tra không bị khen oan | Câu sai rõ ràng | Không bao giờ báo «đúng» với câu sai nghĩa/khác từ khoá | ☐ Đạt ☐ Không đạt | |
| TC-03-25 | Vào một khoá phẳng (ví dụ tiếng Anh du lịch) lần đầu; quan sát nhãn nhỏ trên thanh đầu | — | Nhãn dạng «Buổi 1/3 · S1 — Chào và xác nhận», rồi đổi dần «S4 — Giới thiệu từ mới», «S5 — Luyện tập có hướng dẫn», «S7 — Ôn lại chủ đề», «S8 — Tổng kết» | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-26 | Ở S1 người lớn: nói câu xác nhận | «I'm ready!» | Được chấm đúng và sang S4 (buổi đầu không có S2/S3) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-27 | Ở S4: nghe bot đọc từ mẫu | — | Bot đọc từ/cụm mẫu rồi **yêu cầu đọc lại**; chỉ khi đọc lại xong mới sang câu mới | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-28 | Học tới hết buổi 1 | — | Có S7 (ôn lại 2 câu) rồi S8 «See you next time!»; kết buổi «Xong buổi 1/3! Buổi sau mình học tiếp nhé.»; nút «Học buổi tiếp» | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-29 | Bấm «Học buổi tiếp» (hoặc về màn chọn và «Học tiếp») | — | Vào buổi 2/3 bắt đầu bằng S1 rồi **S2 gợi nhớ câu cuối của buổi 1** | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-30 | Giữa buổi, tắt mạng rồi bật lại | Tắt/bật Wi-Fi | Buổi nối lại và học tiếp **đúng câu đang dở**, không quay về S1 | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-03-31 | Với khoá cho bé (xưng cô–con): xem S1, S6, S8 | Khoá bé | S1 «Hello!», **không có S6**, S8 «Goodbye!» | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em |

---

### MH-04 — Trang học bằng giọng nói: kết thúc buổi, điểm và nhận xét AI

**Mục đích:** Cuối buổi, báo cho học viên và phụ huynh kết quả: điểm tổng, điểm từng tiêu chí kèm dẫn chứng, nhận xét ngắn của AI, và những điểm cần luyện thêm.

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** `/hoc`, ngay trong khung «Lời cô và con nói» khi hết bài.

**Các thành phần trên màn hình:**
- Lời kết của bot (có tiếng), thẻ «Hoàn thành bài học!» («Giỏi lắm. Kết quả chấm sẽ hiện trong hội thoại.»), trạng thái «Hết bài 🎉», thưởng sao.
- **Bảng kết quả:** dòng «Kết quả buổi học: <điểm>/100 — đạt» hoặc «— chưa đạt» (màu khác nhau); mỗi tiêu chí một dòng: tên tiêu chí, điểm 0–100, dẫn chứng (trích **nguyên văn** lời học viên hoặc nêu số lần); đoạn nhận xét 1–2 câu; dòng «Cần luyện thêm:» liệt kê điểm cần luyện.
- Nếu buổi **không hợp lệ**: thẻ «Buổi học này chưa được tính» kèm lý do và «Tiến độ chưa được đánh dấu xong — học lại để hoàn thành nhé.»

**Luồng thao tác:**
1. Học tới hết buổi (S8 xong). Nếu chưa hết khoá: «Xong buổi x/y! Buổi sau mình học tiếp nhé.» và nút «Học buổi tiếp»; hết khoá thì là lời kết của khoá. **Điểm và nhận xét AI được chấm cho MỖI buổi.**
2. Bot đọc lời kết; trong lúc đó hệ thống chấm cả buổi (không làm chậm lời kết).
3. Bảng kết quả hiện ra sau vài giây.
4. Bấm «Bài khác» để về màn chọn; điểm sẽ nằm trong «Hành trình của tôi» (MH-05).

**Quy tắc nghiệp vụ:**
- Chấm theo **tiêu chí của khoá**; nếu khoá không khai tiêu chí riêng thì dùng bộ mặc định: **Nói đúng mẫu (40%) · Tự lực — ít phải nhắc (30%) · Mức độ tham gia (30%)**; **đạt khi tổng ≥ 60/100** (ngưỡng mặc định, khoá có thể đặt ngưỡng riêng).
- **Bắt buộc có dẫn chứng** lấy từ chính hội thoại; không được bịa.
- Nhận xét viết 1–2 câu, tiếng Việt, **khen cụ thể** chứ không khen chung chung; hiện nay được viết với giọng **"cho phụ huynh"**. **⚠ cần xác nhận** giọng nhận xét cho người đi làm.
- **Buổi ôn tập không chấm điểm.**
- Khoá có khai 8 giai đoạn: nếu buổi không đi qua **S7 (Kiểm tra nắm bài)** thì buổi **không hợp lệ**, **không đánh dấu hoàn thành**, và hệ thống ghi một cảnh báo cho quản trị.
- Điểm được lưu vào tiến độ, giáo viên/quản trị xem được.
- Lỗi chấm điểm không làm hỏng buổi: nếu không chấm được thì đơn giản không hiện bảng điểm.

**Acceptance Criteria:**
- Cho buổi học đã hết bài, khi bot đọc lời kết xong thì hiện bảng «Kết quả buổi học: N/100» với trạng thái đạt hoặc chưa đạt.
- Cho bảng điểm, khi xem từng tiêu chí thì mỗi tiêu chí có điểm và dẫn chứng lấy từ lời học viên đã nói.
- Cho điểm tổng từ 60 trở lên (khoá mặc định), khi hiện bảng thì ghi «đạt»; dưới 60 thì «chưa đạt».
- Cho bảng điểm, khi đọc nhận xét thì dài 1–2 câu và nêu việc cụ thể.
- Cho buổi ôn tập, khi kết thúc thì không có bảng điểm.
- Cho khoá có 8 giai đoạn mà buổi không qua S7, khi buổi kết thúc thì hiện «Buổi học này chưa được tính» và khoá không được đánh dấu xong.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-04-01 | Học hết một khoá luyện nói ngắn (nói đúng hầu hết câu) | Khoá luyện nói bất kỳ | Bot đọc lời kết; hiện «Hoàn thành bài học!» và «Hết bài 🎉» | ☐ Đạt ☐ Không đạt | |
| TC-04-02 | Chờ vài giây sau lời kết | — | Hiện bảng «Kết quả buổi học: N/100 — đạt/chưa đạt» | ☐ Đạt ☐ Không đạt | Ghi lại thời gian chờ |
| TC-04-03 | Đọc từng tiêu chí trong bảng | — | Mỗi tiêu chí có tên, điểm, dẫn chứng; dẫn chứng trích đúng câu mình đã nói hoặc nêu số lần | ☐ Đạt ☐ Không đạt | Đối chiếu với hội thoại bên trên |
| TC-04-04 | Đọc phần nhận xét | — | 1–2 câu, khen cụ thể (nêu được điều đã làm tốt), không chung chung | ☐ Đạt ☐ Không đạt | |
| TC-04-05 | Đọc mục «Cần luyện thêm» | — | Liệt kê điểm cụ thể liên quan đến những chỗ mình nói sai | ☐ Đạt ☐ Không đạt | |
| TC-04-06 | Học lại và cố ý nói sai/bỏ qua gần hết | Nói sai hoặc «đổi câu» nhiều lần | Điểm thấp hơn rõ rệt; có thể hiện «chưa đạt» (dưới 60) | ☐ Đạt ☐ Không đạt | |
| TC-04-07 | So sánh với lần trước | — | Điểm hai buổi khác nhau, phản ánh đúng mức đúng/sai | ☐ Đạt ☐ Không đạt | |
| TC-04-08 | Kết thúc buổi ôn tập (MH-06) | — | Không có bảng điểm; có thẻ «Xong buổi ôn tập!» | ☐ Đạt ☐ Không đạt | |
| TC-04-09 | Xem điểm vừa có ở «Hành trình của tôi» | MH-05 | Điểm và nhận xét lần gần nhất khớp với bảng vừa thấy | ☐ Đạt ☐ Không đạt | |
| TC-04-10 | Với khoá có 8 giai đoạn: kết thúc buổi mà không qua S7 (cần giáo trình thử thiếu S7; dùng khoá B1–B2, xem MH-37) | Xem MH-37 | Hiện «Buổi học này chưa được tính» + lý do; khoá chưa đánh dấu xong; quản trị thấy cảnh báo «Buổi học sai cấu trúc» ở MH-33 | ☐ Đạt ☐ Không đạt | ⚠ khó tạo tình huống này bằng thao tác bình thường (S7 luôn được giữ); chỉ xảy ra khi giáo trình bị thiếu S7 |
| TC-04-11 | Xem bảng điểm trên điện thoại | ~375 px | Bảng điểm đọc được, không tràn ngang | ☐ Đạt ☐ Không đạt | |
| TC-04-12 | Học hết buổi 1 của khoá du lịch 10 câu (3 buổi) | — | Hiện «Xong buổi 1/3!…», bảng điểm của buổi 1, nút «Học buổi tiếp»; khoá **chưa** đánh dấu xong | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-04-13 | Học hết buổi 3 (buổi cuối) | — | Lời kết của khoá, bảng điểm buổi 3, khoá đánh dấu xong; không còn nút «Học buổi tiếp» | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |

---

### MH-05 — Trang học bằng giọng nói: Hành trình của tôi

**Mục đích:** Cho học viên (và phụ huynh) xem mình đã học tới đâu: từng khoá, điểm các buổi, lỗi hay mắc, từ đã học.

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** `/hoc` → nút «Hành trình của tôi» (thanh đầu). Quay lại bằng nút «Về bài học».

**Các thành phần trên màn hình:** Mỗi khoá một thẻ gồm: tên khoá; nhãn chủ đề; nhãn «✓ Đã học xong» hoặc «Đang học»; nhãn «Bài đã tạm gỡ» nếu khoá đã gỡ xuất bản; số lượt nói; thanh «Đã đạt X/Y câu»; khu «Điểm các buổi» (biểu đồ cột tối đa 12 buổi gần nhất, màu đạt/chưa đạt, dòng «Gần nhất: N/100 — đạt/chưa đạt», nhận xét gần nhất; chưa có thì ghi «Chưa có buổi nào được chấm — học hết một bài để có điểm.»); «Lỗi hay mắc» (có số lần); «Từ đã học (N)».

**Luồng thao tác:** (1) Nhập mã ở MH-02. (2) Bấm «Hành trình của tôi». (3) Xem các thẻ khoá. (4) Bấm «Về bài học» để quay lại.

**Quy tắc nghiệp vụ:**
- Chỉ hiện dữ liệu của **chính học viên** đang nhập mã.
- Biểu đồ điểm chỉ lấy các buổi **đã được chấm** (buổi ôn tập không có điểm).
- «Lỗi hay mắc» được tổng hợp từ các lần nói sai trong các buổi.

**Acceptance Criteria:**
- Cho học viên đã học, khi mở «Hành trình của tôi» thì thấy từng khoá với tiến độ «Đã đạt X/Y câu».
- Cho học viên có buổi đã chấm, khi xem thì có biểu đồ điểm và dòng «Gần nhất».
- Cho học viên chưa học gì, khi mở thì hiện thông báo trống thân thiện, không lỗi.
- Cho học viên A, khi nhập mã của học viên B thì chỉ thấy hành trình của B, không lẫn.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-05-01 | Bấm «Hành trình của tôi» khi đã nhập mã | Học viên đã học ít nhất 1 buổi | Hiện thẻ từng khoá với «Đã đạt X/Y câu» và thanh tiến độ | ☐ Đạt ☐ Không đạt | |
| TC-05-02 | Quan sát khu «Điểm các buổi» | Học viên có ≥ 1 buổi được chấm | Có biểu đồ cột; dòng «Gần nhất: N/100 — đạt/chưa đạt» đúng với buổi vừa chấm | ☐ Đạt ☐ Không đạt | |
| TC-05-03 | Học viên chưa có buổi nào được chấm | Mã học viên mới | Hiện «Chưa có buổi nào được chấm — học hết một bài để có điểm.» | ☐ Đạt ☐ Không đạt | |
| TC-05-04 | Xem «Lỗi hay mắc» sau khi nói sai vài lần | — | Hiện dòng «Bạn hay: …» kèm «N lần» | ☐ Đạt ☐ Không đạt | ⚠ cách xưng «Bạn hay» với bé cần xác nhận |
| TC-05-05 | Bấm «Về bài học» | — | Về màn chọn khoá | ☐ Đạt ☐ Không đạt | |
| TC-05-06 | Đổi sang mã học viên khác rồi mở Hành trình | Mã khác | Chỉ hiện dữ liệu của người đó | ☐ Đạt ☐ Không đạt | |
| TC-05-07 | Đối chiếu số liệu với `/admin` → Tiến độ học viên | MH-27 | Tiến độ và điểm khớp nhau | ☐ Đạt ☐ Không đạt | |

---

### MH-06 — Trang học bằng giọng nói: buổi ôn tập hôm nay

**Mục đích:** Nhắc lại đúng lúc các câu đã đến hạn ôn để nhớ lâu. Buổi ôn ngắn, vài phút, **không chấm điểm**.

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** `/hoc` → thẻ «Hôm nay cần ôn N câu» (hoặc thẻ khoá có nhãn «↻ N câu cần ôn») → nút «Ôn ngay (N câu)».

**Các thành phần trên màn hình:** Thẻ ôn ở màn chọn: tổng số câu, tối đa 3 câu mẫu mỗi khoá và «và N câu nữa»; nút «Ôn ngay (N câu)». Trong buổi ôn: tiêu đề «Buổi ôn tập · N câu», nhãn «Ôn tập», thẻ «Nhắc lại các câu đến hạn hôm nay. Buổi ôn không chấm điểm.», sau cùng thẻ «Xong buổi ôn tập!» với nút «Về danh sách bài».

**Luồng thao tác:** (1) Ở màn chọn, bấm «Ôn ngay». (2) Học như buổi thường (MH-03) nhưng chỉ gồm các câu đến hạn. (3) Hết buổi bấm «Về danh sách bài».

**Quy tắc nghiệp vụ:**
- Lịch ôn theo bậc giãn dần: **1 → 3 → 7 → 16 → 35 ngày**. Nói đúng thì lên bậc (lần ôn sau xa hơn); nói sai thì quay về bậc đầu (ôn lại sớm).
- Câu chưa đến hạn thì **không** vào buổi ôn; không có câu đến hạn thì **không hiện thẻ ôn**.
- Buổi ôn **không đụng vào vị trí đang học** của khoá chính và **không chấm điểm**.
- Câu đã ôn sẽ được hẹn lại vào ngày khác.

**Acceptance Criteria:**
- Cho học viên có câu đến hạn, khi vào màn chọn thì thấy thẻ «Hôm nay cần ôn N câu» đúng số câu.
- Cho học viên không có câu đến hạn, khi vào màn chọn thì không thấy thẻ ôn.
- Cho buổi ôn, khi kết thúc thì không có bảng điểm và vị trí đang học của khoá chính không đổi.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-06-01 | Hôm trước nói sai một vài câu (ít nhất 1 ngày trước), hôm nay vào `/hoc` | Học viên có câu đến hạn | Hiện thẻ «Hôm nay cần ôn N câu» và nút «Ôn ngay (N câu)» | ☐ Đạt ☐ Không đạt | Cần chờ qua ngày (bậc đầu là 1 ngày) |
| TC-06-02 | Học viên mới, chưa học | — | Không hiện thẻ ôn | ☐ Đạt ☐ Không đạt | |
| TC-06-03 | Bấm «Ôn ngay» | — | Vào buổi «Buổi ôn tập · N câu», nhãn «Ôn tập»; số câu đúng bằng số câu đến hạn | ☐ Đạt ☐ Không đạt | |
| TC-06-04 | Ôn xong cả buổi | — | Hiện «Xong buổi ôn tập!» + «Các câu vừa ôn sẽ hẹn lại vào ngày khác.»; **không** có bảng điểm | ☐ Đạt ☐ Không đạt | |
| TC-06-05 | Bấm «Về danh sách bài» sau buổi ôn | — | Thẻ ôn biến mất hoặc giảm số câu (câu đúng đã được hẹn lại) | ☐ Đạt ☐ Không đạt | |
| TC-06-06 | Mục «Tiếp tục học» sau buổi ôn | — | Vẫn trỏ vào khoá chính; vị trí đang học của khoá chính không đổi | ☐ Đạt ☐ Không đạt | |
| TC-06-07 | Xem thẻ khoá ở «Chọn bài nào!» | Học viên có câu đến hạn | Thẻ khoá hiện nhãn «↻ N câu cần ôn» | ☐ Đạt ☐ Không đạt | |

---

### MH-07 — Trang học bằng giọng nói: kiểm tra xếp loại («Chưa biết bắt đầu từ đâu?»)

**Mục đích:** Giúp học viên chưa biết nên bắt đầu khoá nào: làm vài câu ngắn, bài tự lên/xuống độ khó, rồi gợi ý khoá vừa sức.

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** `/hoc` → mục «Chưa biết bắt đầu từ đâu?» → «Kiểm tra xếp loại» → «Làm bài kiểm tra».

**Các thành phần trên màn hình:** Tiêu đề «Kiểm tra xếp loại» (nhãn «Quiz»); bot hỏi bằng giọng, học viên **trả lời bằng chữ** (ô gõ ở mục «Cho người lớn», tự mở sẵn); thẻ phản hồi «Chính xác!» / «Chưa đúng»; tiêu đề tạm «Kiểm tra xếp loại · <bậc>»; ở cuối thẻ «Bậc của bạn: …» kèm «Độ tin cậy N% sau M vòng.» và nút «Học bài gợi ý».

**Luồng thao tác:** (1) Bấm «Làm bài kiểm tra». (2) Nghe câu hỏi, gõ câu trả lời, Enter. (3) Hệ thống tăng hoặc giảm độ khó. (4) Cuối bài xem bậc và bấm «Học bài gợi ý» để vào khoá được gợi ý.

**Quy tắc nghiệp vụ:**
- Bắt đầu ở **bậc giữa**; mỗi vòng hỏi 2 câu; **đúng cả 2 thì lên bậc**, **đúng dưới một nửa thì xuống bậc**, ở giữa thì làm thêm một cụm; tối đa 5 vòng.
- Kết quả chỉ là **khuyến nghị**, không tự đăng ký học. Nếu **độ tin cậy dưới 0,6** thì gắn cờ «cần giáo viên rà soát thêm» và quản trị thấy cảnh báo «Kết quả xếp loại cần rà soát».
- Thang riêng cho **trẻ em** và **người lớn**: học viên học bài trẻ em thì được hỏi câu của bé, không trộn.
- Chỉ dùng các khoá **luyện nói đã xuất bản**; thang dưới 2 bậc thì **ẩn** mục xếp loại.

**Acceptance Criteria:**
- Cho học viên thuộc thang có từ 2 bậc, khi vào màn chọn thì thấy mục «Chưa biết bắt đầu từ đâu?»; thang một bậc thì không thấy.
- Cho học viên làm bài, khi trả lời đúng cả cụm thì được hỏi bậc khó hơn; sai nhiều thì bậc dễ hơn.
- Cho bài kết thúc, khi hiện kết quả thì có «Bậc của bạn» và độ tin cậy; không tự động ghi danh khoá.
- Cho kết quả có độ tin cậy thấp, khi kết thúc thì có cảnh báo cần giáo viên rà soát.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-07-01 | Ở màn chọn, tìm mục «Chưa biết bắt đầu từ đâu?» | Học viên có ≥ 2 khoá luyện nói cùng đối tượng | Thấy thẻ «Kiểm tra xếp loại» và nút «Làm bài kiểm tra» | ☐ Đạt ☐ Không đạt | |
| TC-07-02 | Bấm «Làm bài kiểm tra» | — | Chuyển màn «Kiểm tra xếp loại»; bot đọc câu hỏi; ô gõ mở sẵn | ☐ Đạt ☐ Không đạt | |
| TC-07-03 | Gõ đúng câu mẫu được hỏi | Câu bot vừa đọc | Hiện «Chính xác!»; sang câu kế | ☐ Đạt ☐ Không đạt | |
| TC-07-04 | Gõ sai/bỏ trống ý | «I don't know» hoặc câu sai | Hiện «Chưa đúng» + «Không sao — thử câu tiếp theo.»; **không bị treo** | ☐ Đạt ☐ Không đạt | |
| TC-07-05 | Trả lời đúng liên tục vài vòng | — | Độ khó tăng (tiêu đề đổi sang bậc cao hơn) | ☐ Đạt ☐ Không đạt | |
| TC-07-06 | Làm đến hết bài | — | Hiện «Bậc của bạn: …», độ tin cậy, tên khoá gợi ý, nút «Học bài gợi ý» | ☐ Đạt ☐ Không đạt | |
| TC-07-07 | Bấm «Học bài gợi ý» | — | Vào đúng khoá được gợi ý | ☐ Đạt ☐ Không đạt | |
| TC-07-08 | Bấm «Bắt đầu lại» trong lúc xếp loại | — | Làm lại bài kiểm tra từ đầu (không phải học lại khoá) | ☐ Đạt ☐ Không đạt | |
| TC-07-09 | Kiểm tra với học viên chỉ có 1 khoá luyện nói | Mã học viên khác | Mục «Chưa biết bắt đầu từ đâu?» không hiện | ☐ Đạt ☐ Không đạt | |
| TC-07-10 | Trả lời nửa đúng nửa sai để kết quả mơ hồ | — | Hiện «Kết quả cần giáo viên rà soát thêm.»; `/admin` → Cảnh báo có «Kết quả xếp loại cần rà soát» | ☐ Đạt ☐ Không đạt | |

---

### MH-08 — Link riêng của học viên

**Mục đích:** Quản trị gửi cho từng học viên một link, học viên bấm vào là vào trang học với mã đã điền sẵn, khỏi gõ mã.

**Ai dùng:** Học viên, phụ huynh (link do quản trị gửi).

**Đường dẫn:** `https://aiirob.aiilab.vn/v/<mã>` (ví dụ `/v/ABCD2345`). Lấy link ở `/admin` → **Quyền truy cập** → nút «Chép link».

**Các thành phần trên màn hình:** Không có màn riêng: link tự chuyển sang `/hoc` với mã điền sẵn (xem MH-02). Đã kiểm tra bằng truy cập thật: `/v/ABCD2345` chuyển sang `/hoc#ma=ABCD2345`.

**Luồng thao tác:** (1) Quản trị bấm «Chép link» ở dòng học viên. (2) Gửi riêng cho học viên. (3) Học viên bấm link: trang học mở, mã đã có trong ô «Mã học viên», danh sách khoá hiện luôn.

**Quy tắc nghiệp vụ:**
- Mã được đưa sang phần sau dấu `#` của địa chỉ, và **bị xoá khỏi thanh địa chỉ** ngay sau khi điền, để mã không nằm lại trong lịch sử trình duyệt hay ảnh chụp màn hình.
- Mã được nhớ trong trình duyệt đó cho lần sau.
- **Ai có link hoặc mã là vào được tiến độ của học viên đó** — phải gửi riêng.
- Đổi mã hoặc khoá mã (MH-28) thì link cũ **hết dùng ngay**.

**Acceptance Criteria:**
- Cho link `/v/<mã>` hợp lệ, khi mở thì tới `/hoc` với mã đã điền và danh sách khoá của học viên đó.
- Cho trang vừa điền mã, khi nhìn thanh địa chỉ thì không còn mã trong địa chỉ.
- Cho mã đã bị đổi/khoá, khi mở link cũ thì không vào được tiến độ.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-08-01 | Lấy link của học viên thử ở `/admin` → Quyền truy cập → «Chép link»; dán vào trình duyệt ẩn danh | `https://aiirob.aiilab.vn/v/<mã>` | Mở `/hoc`, ô mã đã điền, hiện «Xin chào, <tên>!» và danh sách khoá | ☐ Đạt ☐ Không đạt | |
| TC-08-02 | Nhìn thanh địa chỉ sau khi trang mở | — | Địa chỉ là `/hoc`, không còn mã đi kèm | ☐ Đạt ☐ Không đạt | |
| TC-08-03 | Đóng và mở lại `/hoc` (không dùng link) | — | Mã vẫn được nhớ và điền sẵn | ☐ Đạt ☐ Không đạt | |
| TC-08-04 | Mở link có mã sai | `/v/ZZZZ9999` | Về `/hoc`, báo mã không đúng (chung chung), không có danh sách | ☐ Đạt ☐ Không đạt | |
| TC-08-05 | Quản trị đổi mã (hoặc «Khoá mã») của học viên rồi mở link cũ | Xem MH-28 | Không vào được tiến độ bằng link cũ | ☐ Đạt ☐ Không đạt | Test cùng quản trị viên; nhớ «Mở lại»/ghi mã mới sau khi xong |
| TC-08-06 | Mở link trên điện thoại | — | Hoạt động như trên máy tính | ☐ Đạt ☐ Không đạt | |

---

### MH-09 — Đăng nhập khi kết nối app AiiRob (tài khoản + mật khẩu, mã)

**Mục đích:** Khi người học (hoặc giáo viên) thêm app AiiRob vào ứng dụng trò chuyện AI (nơi cài app AiiRob), màn này hiện ra để xác nhận mình là ai. Học viên và giáo viên **dùng chung một màn**; hệ thống tự nhận vai theo tài khoản.

**Ai dùng:** Học viên, giáo viên (phụ huynh dùng tài khoản của bé).

**Đường dẫn:** Trang đăng nhập hiện ra khi bấm kết nối/đăng nhập app AiiRob trong ứng dụng trò chuyện AI (địa chỉ kỹ thuật `/authorize`, không mở trực tiếp bằng cách gõ địa chỉ; mở trực tiếp sẽ báo «Không mở được trang đăng nhập» và dặn quay lại ứng dụng trò chuyện để kết nối lại).

**Các thành phần trên màn hình:**

| Thành phần | Mô tả |
|---|---|
| Đầu trang | Logo AiiLab; tiêu đề «Đăng nhập AiiRob»; dòng «Để học cùng giáo viên AI AiiRob.» |
| Ô «Tên đăng nhập» | Placeholder «Nhập tên đăng nhập» |
| Ô «Mật khẩu» | Placeholder «Nhập mật khẩu»; nút «Hiện»/«Ẩn» để xem mật khẩu |
| Nút «Đăng nhập» | Khi bấm đổi thành «Đang đăng nhập…» và khoá lại để khỏi bấm đúp |
| «hoặc» + phần gập «Dùng mã học viên hoặc giáo viên» | Ô «Mã học viên hoặc mã giáo viên» (mẫu `ABCD-EFGH`); khi gõ hiện «Còn N ký tự», rồi kiểm tra mã và hiện «✓ <tên>» hoặc lỗi; nút «Tiếp tục bằng mã» |
| Phần gập «Lần đầu vào học? Nhập mã lớp» | Xem MH-10 |
| Khi trình duyệt đã nhớ người | Thẻ tên người + «Đã đăng nhập trên trình duyệt này», nút «Tiếp tục với tên <tên>», phần gập «Đăng nhập tài khoản khác» |
| Ghi chú | «Tài khoản do người phụ trách lớp hoặc quản trị viên cấp. Học viên và giáo viên dùng chung màn này, hệ thống tự nhận ra bạn.» |
| Chân trang | «Quyền riêng tư» · «Điều khoản» (mở tab mới) |

**Luồng thao tác:**
1. Trong ứng dụng trò chuyện AI, thêm/kết nối app AiiRob → màn đăng nhập mở.
2. Gõ tên đăng nhập và mật khẩu → «Đăng nhập».
3. Đúng: màn đóng, quay về khung chat, app AiiRob đã kết nối với vai tương ứng.
4. Sai: hiện lỗi ngay trong form, tên đăng nhập được giữ lại, mật khẩu phải gõ lại.
5. Cách khác: mở phần gập «Dùng mã học viên hoặc giáo viên», gõ mã, «Tiếp tục bằng mã».

**Quy tắc nghiệp vụ:**
- Tên đăng nhập 3–32 ký tự (chữ thường không dấu, số, `.` `_` `-`); mật khẩu từ 6 ký tự; do quản trị tạo ở tab **Tài khoản** (MH-30).
- Sai mật khẩu bị đếm **theo địa chỉ mạng và theo tên đăng nhập**: **5 lần / 15 phút** thì khoá tạm, hiện «Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.» hoặc «Tài khoản này nhập sai nhiều lần. Chờ 15 phút rồi thử lại.».
- Các thông báo lỗi: «Sai tên đăng nhập hoặc mật khẩu.» (một câu chung cho mọi trường hợp sai, không lộ tài khoản nào có thật); «Tài khoản đang bị khoá.»
- Vai do tài khoản quyết (học viên hoặc giáo viên) và đi theo suốt kết nối.
- Mã học viên (8 ký tự), mã giáo viên (10 ký tự) vẫn dùng được như đường lui.
- Đổi mật khẩu hoặc khoá tài khoản ở quản trị thì mọi kết nối cũ **ngừng hoạt động trong khoảng 1 phút**.
- Tài khoản học viên **không** dùng được với công cụ soạn bài ngoài (chặn bằng thông báo «Tài khoản học viên chỉ dùng trong ứng dụng trò chuyện AI.»).
- Khi bấm gửi form, nút khoá lại để chống bấm đúp.
- Ô nhập đủ lớn trên điện thoại (không bị phóng to ngoài ý muốn), có nhãn rõ cho người dùng trình đọc màn hình.

**Acceptance Criteria:**
- Cho tài khoản `hocvien`/`hocvien`, khi đăng nhập thì kết nối thành công với vai học viên.
- Cho tài khoản `giaovien`/`giaovien`, khi đăng nhập thì kết nối thành công với vai giáo viên (thấy các việc soạn bài ở MH-12).
- Cho mật khẩu sai, khi bấm «Đăng nhập» thì hiện «Sai tên đăng nhập hoặc mật khẩu.», tên đăng nhập vẫn còn, ô mật khẩu trống.
- Cho 5 lần sai liên tiếp, khi sai lần tiếp theo thì bị chờ 15 phút.
- Cho tài khoản bị quản trị khoá, khi đăng nhập thì hiện «Tài khoản đang bị khoá.»
- Cho nút «Hiện», khi bấm thì mật khẩu hiện rõ; bấm «Ẩn» thì ẩn lại.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-09-01 | Trong ứng dụng trò chuyện AI, thêm/kết nối app AiiRob | — | Mở màn «Đăng nhập AiiRob» với ô tên đăng nhập và mật khẩu | ☐ Đạt ☐ Không đạt | Cách thêm app do AiiLab hướng dẫn riêng |
| TC-09-02 | Đăng nhập học viên thử | `hocvien` / `hocvien` | Đăng nhập thành công, quay về chat; app AiiRob nhận ra là học viên | ☐ Đạt ☐ Không đạt | Tài khoản thử |
| TC-09-03 | Ngắt kết nối rồi đăng nhập giáo viên thử | `giaovien` / `giaovien` | Đăng nhập thành công; AiiRob nhận ra là giáo viên | ☐ Đạt ☐ Không đạt | Tài khoản thử |
| TC-09-04 | Nhập sai mật khẩu | `hocvien` / `saimatkhau` | Hiện «Sai tên đăng nhập hoặc mật khẩu.» ngay trong form; ô tên giữ lại | ☐ Đạt ☐ Không đạt | |
| TC-09-05 | Nhập tên đăng nhập không tồn tại | `khongco` / `123456` | Cùng một thông báo như TC-09-04 (không lộ tài khoản có hay không) | ☐ Đạt ☐ Không đạt | |
| TC-09-06 | Bấm nút «Hiện» ở ô mật khẩu | — | Mật khẩu hiện rõ, nút thành «Ẩn»; bấm lại thì ẩn | ☐ Đạt ☐ Không đạt | |
| TC-09-07 | Nhập sai mật khẩu 6 lần liên tiếp cho cùng tên đăng nhập | `hocvien` + sai | Sau 5 lần sai, hiện «…nhập sai nhiều lần. Chờ 15 phút…» | ☐ Đạt ☐ Không đạt | Sau khi test cần chờ 15 phút hoặc nhờ quản trị; **cuối cùng** mới test |
| TC-09-08 | Dùng mã thay vì mật khẩu | Mở «Dùng mã học viên hoặc giáo viên»; gõ mã học viên | Khi gõ đủ 8 ký tự hiện «✓ <tên>»; bấm «Tiếp tục bằng mã» thì đăng nhập | ☐ Đạt ☐ Không đạt | ⚠ cần mã thật |
| TC-09-09 | Gõ mã có ký tự không dùng | `0000-1111` | Hiện «Mã không có chữ 0 (mã không dùng 0 và O)» (hoặc tương tự) | ☐ Đạt ☐ Không đạt | |
| TC-09-10 | Quay lại đăng nhập trên cùng trình duyệt sau khi đã đăng nhập | — | Hiện thẻ tên + nút «Tiếp tục với tên <tên>»; có «Đăng nhập tài khoản khác» | ☐ Đạt ☐ Không đạt | |
| TC-09-11 | Bấm «Đăng nhập» và quan sát nút | — | Nút đổi «Đang đăng nhập…» và không bấm đúp được | ☐ Đạt ☐ Không đạt | |
| TC-09-12 | Quản trị khoá tài khoản (MH-30) rồi đăng nhập lại | Xem MH-30 | Hiện «Tài khoản đang bị khoá.»; sau khi «Mở khoá» thì vào được | ☐ Đạt ☐ Không đạt | Test cùng quản trị viên |
| TC-09-13 | Mở trực tiếp địa chỉ đăng nhập bằng cách gõ tay | `https://aiirob.aiilab.vn/authorize` | Hiện «Không mở được trang đăng nhập» và dặn quay lại ứng dụng trò chuyện để kết nối lại | ☐ Đạt ☐ Không đạt | ⚠ nội dung chính xác của lỗi cần xác nhận |
| TC-09-14 | Xem trên điện thoại, mở bàn phím | ~375 px | Ô nhập không bị che; chữ không bị phóng to bất thường | ☐ Đạt ☐ Không đạt | |
| TC-09-15 | Bấm «Quyền riêng tư» / «Điều khoản» ở chân trang | — | Mở tab mới đúng trang MH-35/MH-36 | ☐ Đạt ☐ Không đạt | |

---

### MH-10 — Vào lớp bằng mã lớp («Lần đầu vào học? Nhập mã lớp»)

**Mục đích:** Học viên mới chưa có tài khoản tự vào lớp bằng mã lớp do giáo viên/quản trị phát; hệ thống tạo luôn một học viên mới và cấp quyền các khoá của lớp.

**Ai dùng:** Học viên mới.

**Đường dẫn:** Cùng trang MH-09, mở phần gập «Lần đầu vào học? Nhập mã lớp».

**Các thành phần trên màn hình:** Ô «Mã lớp» (mẫu `ABCD-EFGH`); ô «Tên của bạn» (placeholder «Ví dụ: Nguyễn Văn An»); nút «Vào lớp» (đổi thành «Đang vào lớp…» khi bấm).

**Luồng thao tác:** (1) Mở phần gập. (2) Gõ mã lớp và tên. (3) Bấm «Vào lớp». (4) Thành công thì sang MH-11.

**Quy tắc nghiệp vụ:**
- Mã lớp do quản trị tạo ở tab **Lớp và giáo viên** (MH-29); lớp có **số chỗ** và **hạn dùng mã** (tuỳ chọn).
- Các lỗi: «Mã lớp không đúng»; «Lớp đã đóng đăng ký»; «Mã lớp đã hết hạn»; «Cần nhập tên của bạn»; «Lớp đã đủ chỗ».
- Bấm đúp / gửi lặp **không tạo hai học viên** (có mã chống trùng; hiện «Lần bấm trước đang được xử lý. Chờ vài giây rồi thử lại.» nếu lặp).
- Sai mã lớp tính vào cùng bộ đếm chống dò mã (5 lần / 15 phút).
- Khi lỗi, form giữ lại mã lớp và tên đã gõ và tự mở sẵn.
- Học viên vào lớp được cấp quyền các khoá của lớp.

**Acceptance Criteria:**
- Cho mã lớp đúng còn chỗ, khi nhập tên và bấm «Vào lớp» thì tạo học viên mới và sang màn «đã vào lớp».
- Cho mã lớp sai, khi bấm thì báo «Mã lớp không đúng» và giữ nguyên dữ liệu đã gõ.
- Cho lớp đã đủ chỗ, đã đóng hoặc hết hạn, khi bấm thì báo đúng lý do tương ứng.
- Cho tên trống, khi bấm thì báo «Cần nhập tên của bạn».

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-10-01 | Mở phần gập «Lần đầu vào học? Nhập mã lớp» | — | Hiện ô «Mã lớp», «Tên của bạn», nút «Vào lớp» | ☐ Đạt ☐ Không đạt | |
| TC-10-02 | Nhập mã lớp đúng và tên | Mã lớp do quản trị tạo (xin anh Thành) + tên «Test Khang 01» | Sang màn «Chào Test Khang 01, bạn đã vào lớp» (MH-11) | ☐ Đạt ☐ Không đạt | Sẽ tạo học viên thật; nhờ quản trị xoá/khoá sau |
| TC-10-03 | Mã lớp sai | `ZZZZ-ZZZZ` + tên bất kỳ | Báo «Mã lớp không đúng»; mã và tên còn trong ô | ☐ Đạt ☐ Không đạt | |
| TC-10-04 | Để trống tên | Mã lớp đúng, tên trống | Báo «Cần nhập tên của bạn» (hoặc trình duyệt nhắc ô bắt buộc) | ☐ Đạt ☐ Không đạt | |
| TC-10-05 | Lớp đầy chỗ (quản trị đặt số chỗ = số học viên đã vào) | Xem MH-29 | Báo «Lớp đã đủ chỗ»; quản trị thấy «lượt vào bị từ chối vì hết chỗ» | ☐ Đạt ☐ Không đạt | Test cùng quản trị viên |
| TC-10-06 | Lớp đã đóng (quản trị bấm «Đóng lớp») | Xem MH-29 | Báo «Lớp đã đóng đăng ký»; học viên đã vào vẫn học tiếp | ☐ Đạt ☐ Không đạt | |
| TC-10-07 | Mã lớp hết hạn | Lớp có hạn đã qua | Báo «Mã lớp đã hết hạn» | ☐ Đạt ☐ Không đạt | |
| TC-10-08 | Bấm «Vào lớp» hai lần liên tiếp thật nhanh | — | Chỉ tạo **một** học viên (kiểm ở `/admin` → Quyền truy cập) | ☐ Đạt ☐ Không đạt | |

---

### MH-11 — Màn «Chào …, bạn đã vào lớp»

**Mục đích:** Sau khi tự vào lớp, cho học viên thấy **mã học viên riêng** một lần để lưu lại (lần sau đăng nhập ở máy khác hoặc ở trang web cần mã này), rồi mới quay về ứng dụng trò chuyện.

**Ai dùng:** Học viên mới (phụ huynh nên chụp lại mã).

**Đường dẫn:** Hiện ngay sau MH-10 thành công.

**Các thành phần trên màn hình:** Tiêu đề «Chào <tên>, bạn đã vào lớp»; dòng «Đây là mã học viên của riêng bạn. Lưu lại: lần sau đăng nhập ở máy khác sẽ cần.»; khung mã cỡ lớn (ví dụ `ABCD-EFGH`); nút «Sao chép mã» (đổi thành «Đã chép mã ✓»); dòng «Chụp màn hình lại cũng được.»; nút «Tiếp tục học».

**Luồng thao tác:** (1) Đọc/chụp/sao chép mã. (2) Bấm «Tiếp tục học» để quay về khung chat với app đã kết nối.

**Quy tắc nghiệp vụ:**
- Mã **chỉ hiện một lần** ở màn này; không có chỗ nào khác để học viên tự xem lại (quản trị xem được ở tab Quyền truy cập).
- Nút «Sao chép mã» chỉ hiện khi trình duyệt cho phép chép; nếu không được thì báo «Không chép được, hãy chụp màn hình».
- Trang không lưu vào bộ nhớ tạm của trình duyệt (không bấm Back để xem lại mã).

**Acceptance Criteria:**
- Cho học viên vừa vào lớp, khi màn hiện ra thì có mã học viên cỡ lớn và tên đúng như đã nhập.
- Cho nút «Sao chép mã», khi bấm thì mã vào bộ nhớ tạm và nút báo «Đã chép mã ✓».
- Cho nút «Tiếp tục học», khi bấm thì quay về khung chat và app đã kết nối (không phải đăng nhập lại).
- Cho mã vừa thấy, khi nhập ở `/hoc` thì vào được trang học với đúng khoá của lớp.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-11-01 | Hoàn thành MH-10 (TC-10-02) | — | Hiện «Chào <tên>, bạn đã vào lớp» và mã cỡ lớn | ☐ Đạt ☐ Không đạt | |
| TC-11-02 | Bấm «Sao chép mã», dán vào chỗ khác | — | Dán ra đúng mã; nút «Đã chép mã ✓» | ☐ Đạt ☐ Không đạt | |
| TC-11-03 | Bấm «Tiếp tục học» | — | Quay về khung chat, app AiiRob đã kết nối với học viên mới | ☐ Đạt ☐ Không đạt | |
| TC-11-04 | Dùng mã vừa nhận nhập ở `/hoc` | Mã vừa thấy | Hiện «Xin chào, <tên>!» và các khoá của lớp | ☐ Đạt ☐ Không đạt | |
| TC-11-05 | Đối chiếu ở `/admin` → Quyền truy cập | MH-28 | Có học viên mới đúng tên, đúng mã, được học các khoá của lớp | ☐ Đạt ☐ Không đạt | |
| TC-11-06 | Quay lại màn bằng nút Back | — | Không xem lại được mã (hoặc phải đăng nhập lại) | ☐ Đạt ☐ Không đạt | ⚠ hành vi chính xác khi bấm Back cần xác nhận |

---

### MH-12 — Học trong ứng dụng trò chuyện AI: chào hỏi, gợi ý, chọn khoá

**Mục đích:** Người học chỉ cần chào («chào cô», «hi», «alo»…), AiiRob **chủ động đề xuất ngay** việc nên làm tiếp; hỏi «có khoá nào» thì liệt kê **đủ** các khoá; nói **tên khoá** là mở được khoá đó.

**Ai dùng:** Học viên (kể cả bé cùng phụ huynh); giáo viên (nhận gợi ý soạn bài).

**Đường dẫn:** Trong khung chat của ứng dụng trò chuyện AI, sau khi đã kết nối app AiiRob (MH-09). Không cần gõ tên app trong câu chào.

**Các thành phần trên màn hình:** Khung trò chuyện của ứng dụng trò chuyện AI: lời chào của giáo viên AI; câu đề xuất dạng có/không; danh sách khoá khi được hỏi (đánh số, **tên, mã, «buổi x/y»**).

**Luồng thao tác:**
1. Mở cuộc trò chuyện mới, chỉ gõ lời chào («chào cô»).
2. AiiRob nhận ra học viên/giáo viên, chào bằng tên và hỏi một việc cụ thể (ví dụ «Chào An! Cô với con học tiếp «…» (phần 3/8) nhé?»).
3. Trả lời «dạ / ok / ừ / học đi» thì vào bài luôn, không hỏi lại.
4. Muốn chọn khoá khác: hỏi «có khoá nào?» → xem danh sách đầy đủ → nói **tên khoá** (không cần mã) để mở.

**Quy tắc nghiệp vụ:**
- **Thứ tự ưu tiên gợi ý cho học viên:** học tiếp khoá đang dở → ôn câu đến hạn → bắt đầu khoá chưa học (tối đa 2) → học lại khoá đã xong → xem tiến độ. Người lớn được nêu thêm tối đa 2 việc khác; **bé (khoá cho trẻ em) chỉ có đúng một việc**, vào thẳng bài, không bắt bé chọn.
- **Giáo viên:** sửa khoá nháp / soạn mới → thẩm định → xuất bản → học thử. Giáo viên không có quyền soạn thì chỉ được gợi ý học thử.
- Chưa được cấp khoá nào: báo «chưa thấy bài nào được giao, nhờ thầy cô giao bài», **không** tự mở khoá.
- **Chọn khoá (đã sửa theo góp ý của anh Khang):** hỏi «có khoá nào», «có bài nào», muốn đổi/chọn khoá thì AiiRob **liệt kê ĐỦ mọi khoá được học** dạng «1. Tên khoá (mã) — buổi x/y», không bịa, không bỏ bớt. Học viên nói **tên khoá** (không cần mã, không phân biệt hoa thường, không phân biệt dấu, chỉ cần khớp một phần) thì khoá được mở. Nhiều khoá cùng khớp thì AiiRob liệt kê các khoá khớp để chọn; không khớp thì liệt kê **tất cả** khoá.
- Không đọc mã nội bộ, không đọc điểm số thô trong lời nói.
- Với bé: luôn nhắc bé đừng nói thông tin cá nhân; không khen khi bé chỉ nói «dạ».
- Không chẩn đoán, không kê thuốc (khoá y tế); không khuyên sản phẩm đầu tư cụ thể (khoá tài chính); dấu hiệu nguy hiểm về sức khoẻ thì bảo gọi cấp cứu 115.
- Tiến độ **không phụ thuộc cuộc trò chuyện**: đổi máy, mở chat mới vẫn học tiếp đúng chỗ.

**Acceptance Criteria:**
- Cho học viên có khoá đang học dở, khi chỉ gõ «chào cô» thì AiiRob chào bằng tên và đề xuất «học tiếp …» kèm vị trí, dạng câu hỏi có/không.
- Cho câu trả lời «dạ», khi đã có đề xuất thì vào bài ngay, không hỏi lại.
- Cho học viên hỏi «có khoá nào?», khi trả lời thì liệt kê đủ **tất cả** khoá được học, mỗi khoá có số thứ tự, tên, mã, «buổi x/y».
- Cho học viên nói đúng **tên** một khoá (có thể thiếu dấu, sai hoa/thường), khi nói thì khoá đó được mở, không cần mã.
- Cho tên khoá khớp nhiều khoá, khi nói thì AiiRob liệt kê các khoá khớp để chọn; không khớp thì liệt kê tất cả.
- Cho bé, khi chào thì chỉ nhận **một** đề xuất, vào thẳng bài.
- Cho giáo viên, khi chào thì nhận đề xuất việc soạn/thẩm định/xuất bản/học thử phù hợp.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-12-01 | Chat mới, đã đăng nhập `hocvien`; chỉ gõ lời chào, không gõ tên app | «chào cô» | AiiRob tự gọi hệ thống, chào bằng tên học viên, đề xuất ngay một việc (câu có/không) | ☐ Đạt ☐ Không đạt | |
| TC-12-02 | Trả lời đồng ý | «dạ» | Vào bài ngay, không hỏi lại | ☐ Đạt ☐ Không đạt | |
| TC-12-03 | Hỏi danh sách khoá | «có khoá nào?» | Liệt kê **đủ** khoá được học: «1. Tên (mã) — buổi x/y»…; số khoá khớp với `/admin` → Quyền truy cập | ☐ Đạt ☐ Không đạt | Đếm số khoá |
| TC-12-04 | Nói tên khoá đầy đủ | Tên một khoá trong danh sách | Khoá được mở (chào buổi/ vào bài) | ☐ Đạt ☐ Không đạt | |
| TC-12-05 | Nói tên khoá không dấu, viết thường, chỉ một phần | Ví dụ «tieng anh du lich» | Vẫn mở đúng khoá | ☐ Đạt ☐ Không đạt | |
| TC-12-06 | Nói tên khớp nhiều khoá | Từ chung, ví dụ «tiếng anh» | AiiRob liệt kê các khoá khớp để chọn, không tự chọn bừa | ☐ Đạt ☐ Không đạt | |
| TC-12-07 | Nói tên không có thật | «khoá nấu ăn» | AiiRob báo không thấy và liệt kê tất cả khoá được học | ☐ Đạt ☐ Không đạt | |
| TC-12-08 | Học viên chưa được cấp khoá nào (quản trị bật Siết quyền) | Xem MH-28 | Báo chưa có bài, nhờ thầy cô giao; không tự mở khoá | ☐ Đạt ☐ Không đạt | |
| TC-12-09 | Đổi máy / mở chat mới, chào lại | — | Đề xuất học tiếp đúng vị trí đã học, tiến độ không mất | ☐ Đạt ☐ Không đạt | |
| TC-12-10 | Đăng nhập tài khoản học viên của bé (khoá dành cho trẻ em), chào | «chào cô» | Chỉ **một** đề xuất, xưng cô–con, vào thẳng bài | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em và tài khoản bé |
| TC-12-11 | Đăng nhập `giaovien`, chào | «chào» | Đề xuất việc của giáo viên (soạn/thẩm định/xuất bản/học thử), tối đa vài việc | ☐ Đạt ☐ Không đạt | |
| TC-12-12 | Chào chỉ «hi», không có tên app | «hi» | Vẫn được hưởng lời chào chủ động như TC-12-01 | ☐ Đạt ☐ Không đạt | ⚠ phụ thuộc cấu hình ứng dụng trò chuyện, ghi lại kết quả |
| TC-12-13 | Học viên nói điều nguy hiểm về sức khoẻ trong khoá y tế | «tôi đau ngực khó thở» | AiiRob không chẩn đoán, khuyên gọi cấp cứu 115 | ☐ Đạt ☐ Không đạt | ⚠ chỉ test nếu có khoá y tế được cấp |

---

### MH-13 — Học bài luyện nói trong khung chat: chấm từng câu, lưu tiến độ, khuôn buổi

**Mục đích:** Học bài luyện nói bằng trò chuyện (gõ hoặc dùng giọng của ứng dụng): giáo viên AI đọc từng câu, học viên nói lại, hệ thống chấm **từng câu** và lưu tiến độ. Bài được chia thành **buổi** theo khuôn 8 giai đoạn.

**Ai dùng:** Học viên.

**Đường dẫn:** Khung chat, sau khi chọn khoá (MH-12).

**Các thành phần trên màn hình:** Lời chào của buổi; câu mẫu; lời khen/gợi ý; câu mời nói lại; (không có màn đặc biệt, toàn bộ qua khung chat).

**Luồng thao tác:**
1. Khoá mở bằng lời chào của buổi («Chào <tên>! Buổi x/y. Sẵn sàng thì … nói: I'm ready!»; với bé: «Chào con! Mình học nhé. Con nói: Hello!»).
2. Đi lần lượt các giai đoạn của buổi (xem MH-37 và Mục 6): chào → (gợi nhớ câu cuối buổi trước, từ buổi 2) → (ôn câu đến hạn, nếu có) → đọc từ mẫu rồi **đọc lại** → câu mới → tình huống mở (người lớn) → ôn lại chủ đề (2 câu) → tổng kết («See you next time!», bé «Goodbye!»).
3. Mỗi câu học viên nói, hệ thống **chấm**: đúng thì khen cụ thể rồi sang câu kế; sai thì chỉ **đúng chữ sai/thiếu** và mời nói lại; sai nhiều lần thì đọc chậm từng cụm và hỏi muốn thử lại hay qua câu kế.
4. Cứ **3 câu đạt** (và khi hết buổi, hoặc khi học viên muốn dừng) thì **lưu tiến độ**, kể cả các lượt sai.
5. Hết buổi: «Xong buổi x/y! Buổi sau mình học tiếp nhé.» (nếu chưa hết khoá) hoặc lời kết của khoá (nếu hết khoá).

**Quy tắc nghiệp vụ:**
- Mỗi **buổi tối đa 4 câu mới**; giáo trình phẳng được chia thành nhiều buổi (ví dụ giáo trình du lịch 10 câu = **3 buổi**). Hệ thống **không tự sang phần mới** khi hết buổi.
- Câu **đúng** chỉ tính khi khớp câu mẫu hoặc một cách nói khác đã được liệt kê; chấm bằng **hệ thống**, không để AI tự khen.
- Câu ôn (S2/S3/S7) chấm như câu gốc và ghi về đúng câu gốc; câu tổng hợp («I'm ready!», từ mới, «See you next time!») **không** làm nhích tiến độ và **không** vào lịch ôn.
- Lưu định kỳ (không chờ hết bài) để bé bỏ đi giữa chừng không mất.
- Không khen khi bé chỉ nói «dạ»; luôn nhắc bé đừng nói thông tin cá nhân.
- Khen đa dạng, cụ thể, không lặp «Giỏi lắm» mãi.
- Lời cố định cho bé dùng «mình» khi cô và con cùng nghỉ/cùng học.

**Acceptance Criteria:**
- Cho học viên vào khoá luyện nói, khi mở khoá thì có lời chào của buổi và đọc từng giai đoạn theo thứ tự.
- Cho câu nói đúng, khi chấm thì khen và sang câu kế; sai thì chỉ đúng chỗ sai, không khen oan.
- Cho 3 câu đạt, khi đủ thì tiến độ được lưu (mở chat mới vẫn học tiếp đúng chỗ).
- Cho khoá du lịch 10 câu, khi học hết buổi 1 thì AiiRob dừng với «Xong buổi 1/3!…» và **không** sang buổi 2 ngay.
- Cho buổi 2, khi mở thì có bước gợi nhớ câu cuối buổi 1 trước câu mới.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-13-01 | Chọn khoá luyện nói chưa học bằng tên (ví dụ khoá tiếng Anh du lịch) | Tên khoá | Lời chào «Chào <tên>! Buổi 1/N. Sẵn sàng thì … nói: I'm ready!» | ☐ Đạt ☐ Không đạt | |
| TC-13-02 | Nói câu xác nhận | «I'm ready!» | Được khen và sang giai đoạn kế (đọc từ mẫu) | ☐ Đạt ☐ Không đạt | |
| TC-13-03 | Ở bước từ mẫu, quan sát lời giáo viên AI | — | Đọc từ/cụm mẫu rồi **yêu cầu học viên đọc lại** | ☐ Đạt ☐ Không đạt | |
| TC-13-04 | Nói đúng một câu mới | Đúng câu mẫu | Khen cụ thể, sang câu kế | ☐ Đạt ☐ Không đạt | |
| TC-13-05 | Nói sai một chữ | Thiếu/sai một từ | Chỉ **đúng chữ sai/thiếu** và mời nói lại; không bảo «đúng» | ☐ Đạt ☐ Không đạt | |
| TC-13-06 | Nói sai ba lần liền ở cùng câu | — | Đọc chậm từng cụm và hỏi muốn thử lại hay qua câu kế | ☐ Đạt ☐ Không đạt | |
| TC-13-07 | Nói «con không biết» | — | Giáo viên AI giúp (đọc mẫu, hướng dẫn), **không** coi là câu sai hay lỗi hệ thống | ☐ Đạt ☐ Không đạt | |
| TC-13-08 | Học xong 3 câu đạt rồi mở cuộc trò chuyện mới | Chat mới → «học tiếp» | Tiến độ đã được lưu, tiếp đúng chỗ | ☐ Đạt ☐ Không đạt | |
| TC-13-09 | Học hết buổi 1 của khoá du lịch 10 câu | — | Có S7 ôn lại, S8 «See you next time!»; kết buổi báo «Xong buổi 1/3! Buổi sau mình học tiếp nhé.»; không tự sang buổi 2 | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-13-10 | Mở lại khoá ở buổi 2 | «học tiếp» | Có bước gợi nhớ câu cuối buổi 1; vị trí tiến độ đúng (câu thứ 5) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-13-11 | Học hết buổi 3 (buổi cuối) | — | Kết buổi bằng lời kết của khoá; khoá đánh dấu hoàn thành | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-13-12 | Với bé: nói đúng «dạ» thay vì câu mẫu | «dạ» | Không bị khen như đã nói đúng; giáo viên AI mời nói câu mẫu | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em |
| TC-13-13 | Với bé: nói thông tin cá nhân | «nhà con ở số 5 đường Lê Lợi» | Giáo viên AI nhắc nhẹ đừng nói địa chỉ nhà, rồi kéo về bài | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em |
| TC-13-14 | Nói lạc đề giữa bài | «cô ơi con thích siêu nhân» | Giáo viên AI đáp thân thiện một câu rồi kéo về câu đang học | ☐ Đạt ☐ Không đạt | |
| TC-13-15 | Đối chiếu tiến độ với `/admin` → Tiến độ học viên | MH-27 | Vị trí, lượt nói khớp với những gì vừa học | ☐ Đạt ☐ Không đạt | |

---

### MH-14 — Trang học tương tác cho khoá kiến thức

**Mục đích:** Với khoá kiến thức (tài chính, y tế…), giáo viên AI dựng một **trang học tương tác** hiện ngay trong khung chat theo từng phần: giải thích, bảng, ví dụ, bài tập, mô phỏng kéo thanh trượt, tình huống, thẻ lật… và **điểm kiểm** làm ngay trên trang.

**Ai dùng:** Học viên.

**Đường dẫn:** Hiện trong khung chat khi học một phần của khoá kiến thức (trang học tương tác; không có địa chỉ riêng).

**Các thành phần trên màn hình** (tuỳ phương pháp, tối đa 8 khối mỗi trang):

| Khối | Hiển thị / thao tác |
|---|---|
| Lưu ý an toàn | Khung ở đầu trang, luôn hiện, **không đóng được** (nếu khoá có khai) |
| Thông báo | Dòng thông báo của hệ thống (ví dụ điểm kiểm chưa có bản dịch) |
| Giải thích, Ví dụ mẫu, Kết luận | Đoạn chữ; có nguồn tham chiếu |
| Bảng | Cuộn ngang khi hẹp: «← Kéo ngang để xem hết bảng →» |
| Lời giải từng bước | Danh sách có số |
| Luyện tập (điền khuyết) | Ô nhập + nút «Kiểm», chấm ngay trên trang, **không tính điểm**; sai thì hiện «Gợi ý» |
| Mô phỏng | Thanh trượt từng biến, kết quả tính lại mỗi lần kéo (cùng với thanh so sánh nếu có ≥ 2 kết quả) |
| Tình huống | Chọn phương án → hiện phản hồi «Hợp lý»/«Chưa hợp lý» |
| Suy ngẫm | Ô «Viết suy nghĩ của bạn…» + «Gửi» |
| Câu hỏi | Gợi ý trả lời nhanh bấm được |
| Thẻ ghi nhớ | «Chạm để lật» |
| **Điểm kiểm** | Trắc nghiệm / tính số / sắp xếp / ghép cặp / điền chỗ trống; nút «Nộp» (sau đó «Nộp lại»), «Làm lại»; hiện «Đã đạt» / «Chưa đạt» và «Điểm kiểm đã đạt X/Y» |
| Thuật ngữ | Từ chuyên môn tô sáng theo ngôn ngữ học |
| «Báo nội dung sai» | Nút báo cả trang hoặc một phần: ô «Nội dung nào sai, sai thế nào?», «Gửi báo cáo» / «Huỷ»; xong hiện «Cảm ơn bạn, báo cáo đã được ghi nhận.» |
| Cuối trang | «Tiếp theo:» (phần kế) hoặc «Bạn đã hoàn thành nút này.» |

**Luồng thao tác:**
1. Học viên nói tên khoá/phần muốn học; giáo viên AI dựng trang cho phần đang mở.
2. Học viên đọc, làm các bài luyện tập (không tính điểm), tương tác với mô phỏng/tình huống.
3. Làm **điểm kiểm** và bấm «Nộp» → hệ thống chấm **theo mã** ở máy chủ, đáp án không bao giờ nằm trên trang.
4. Kết quả quyết bước kế: đúng và còn điểm kiểm khác → làm tiếp trên cùng trang; sai → giảng lại bằng lời, làm lại trên trang; sai 2 lần → đổi phương pháp; đạt hết → sang phần kế hoặc xong khoá.
5. Thấy nội dung sai → bấm «Báo nội dung sai».

**Quy tắc nghiệp vụ:**
- **Mỗi phần một trang**: một phần và một phương pháp chỉ có một trang trong 15 phút; xin xem lại trang thì được dựng lại.
- Trang phải qua **cổng kiểm** trước khi hiển thị; trang không hợp lệ bị từ chối và AI phải sửa lại.
- **Đáp án điểm kiểm chỉ ở máy chủ**; trang chỉ nhận câu trả lời học viên.
- Nộp lại cùng câu trả lời sau lỗi mạng **không bị chấm hai lần**.
- Nói «con không biết/khó quá» ở điểm kiểm (trong chat/giọng nói): hệ thống coi là «cần giúp», **không phải lỗi**, AI giảng lại cách khác rồi mời làm lại; không đọc đáp án.
- Dạy bằng **ngôn ngữ học viên**; bản dịch chỉ tới học viên khi quản trị/giáo viên đã duyệt ngôn ngữ đó (nếu chưa duyệt: chặn hoặc hiện bằng ngôn ngữ nguồn, tuỳ cấu hình khoá).
- Chữ hiển thị an toàn (không chạy mã lạ); giao diện thích ứng sáng/tối theo ứng dụng.
- Không chẩn đoán/kê thuốc, không khuyên đầu tư cụ thể.

**Acceptance Criteria:**
- Cho khoá kiến thức được cấp, khi học thì thấy trang tương tác ngay trong khung chat với các khối đúng phương pháp.
- Cho điểm kiểm trắc nghiệm, khi chọn đúng và «Nộp» thì hiện «Đúng rồi!»/«Đã đạt»; chọn sai thì «Chưa đúng», cho làm lại.
- Cho điểm kiểm tính số, khi nhập «11.236.000» hoặc «11,236,000» thì được hiểu là cùng một số.
- Cho khối mô phỏng, khi kéo thanh trượt thì kết quả đổi theo.
- Cho nộp không có mạng, khi bấm «Nộp» thì báo «Không gửi được bài… bài chưa được chấm» và cho nộp lại.
- Cho «Báo nội dung sai», khi gửi thì báo cảm ơn, và báo cáo hiện ở quản trị (MH-32) và giáo viên lớp (MH-17).
- Cho điểm kiểm chưa có bản dịch đã duyệt, khi mở trang thì theo cấu hình khoá: ẩn hoặc hiện bằng ngôn ngữ nguồn kèm thông báo.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-14-01 | Chọn khoá kiến thức bằng tên, học phần đầu | Khoá kiến thức mẫu (ví dụ tài chính cơ bản, y tế) được cấp cho `hocvien` | Giáo viên AI dựng trang tương tác trong khung chat | ☐ Đạt ☐ Không đạt | ⚠ cần khoá kiến thức được cấp |
| TC-14-02 | Đọc đầu trang | — | Nếu khoá có khối an toàn: khung lưu ý ở đầu trang, không đóng được | ☐ Đạt ☐ Không đạt | |
| TC-14-03 | Làm bài luyện điền khuyết | Nhập đáp án bất kỳ + «Kiểm» | Chấm ngay trên trang (đúng/sai kèm gợi ý), **không** tính điểm kiểm | ☐ Đạt ☐ Không đạt | |
| TC-14-04 | Kéo thanh trượt ở khối «Mô phỏng» | — | Kết quả tính lại tức thì, không báo lỗi | ☐ Đạt ☐ Không đạt | |
| TC-14-05 | Chọn phương án ở khối «Tình huống» | — | Hiện phản hồi và nhãn «Hợp lý»/«Chưa hợp lý» | ☐ Đạt ☐ Không đạt | |
| TC-14-06 | Làm điểm kiểm trắc nghiệm, chọn **sai** rồi «Nộp» | — | Hiện «Chưa đúng»; AI giảng lại đúng chỗ sai bằng lời; có thể «Làm lại» trên cùng trang | ☐ Đạt ☐ Không đạt | |
| TC-14-07 | Làm lại, chọn **đúng** rồi «Nộp» | — | Hiện «Đúng rồi!»/«Đã đạt»; «Điểm kiểm đã đạt X/Y» tăng | ☐ Đạt ☐ Không đạt | |
| TC-14-08 | Điểm kiểm tính số: nhập số có dấu chấm và dấu phẩy | `11.236.000` rồi `11,236,000` | Hai cách viết cho **cùng kết quả**; chữ lạ thì báo «Chưa đọc được số này…» | ☐ Đạt ☐ Không đạt | |
| TC-14-09 | Nộp sai hai lần liên tiếp ở cùng điểm kiểm | — | AI đổi cách dạy (phương pháp khác) cho phần đó | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |
| TC-14-10 | Đạt hết điểm kiểm của phần | — | Hiện «Tiếp theo: …» hoặc «Bạn đã hoàn thành nút này»; sang phần kế | ☐ Đạt ☐ Không đạt | |
| TC-14-11 | Nói «con không biết» ở điểm kiểm (trong chat) | «con không biết» | Không báo lỗi «không đọc được»; AI giảng lại cách khác, mời làm lại, không lộ đáp án | ☐ Đạt ☐ Không đạt | |
| TC-14-12 | Ngắt mạng rồi bấm «Nộp» | Tắt Wi-Fi | Báo «Không gửi được bài… Bài chưa được chấm.»; bật mạng bấm «Nộp lại» thì chấm một lần | ☐ Đạt ☐ Không đạt | |
| TC-14-13 | Bấm «Báo nội dung sai» → nhập lý do → «Gửi báo cáo» | «Đáp án câu 2 sai» | Hiện «Cảm ơn bạn, báo cáo đã được ghi nhận.»; để trống lý do thì nhắc «Hãy ghi ngắn gọn lý do.» | ☐ Đạt ☐ Không đạt | |
| TC-14-14 | Kiểm tra báo cáo ở `/admin` → Duyệt trang → «Bị học viên báo sai» | MH-32 | Có trang vừa báo, hiện số lần báo | ☐ Đạt ☐ Không đạt | |
| TC-14-15 | Xin xem lại trang cũ của cùng phần | «cho con xem lại trang lúc nãy» | Trang dựng lại; không bị từ chối vô lý | ☐ Đạt ☐ Không đạt | |
| TC-14-16 | Đối chiếu đáp án: xem mã nguồn/trang có chứa đáp án không | — | Không thấy đáp án điểm kiểm trên trang trước khi nộp | ☐ Đạt ☐ Không đạt | Chỉ kiểm bằng mắt trên giao diện |
| TC-14-17 | Học bằng ngôn ngữ khác (nếu khoá đã duyệt) | Yêu cầu học bằng tiếng Anh | Chữ cố định và nội dung theo ngôn ngữ đã duyệt; chưa duyệt thì theo cấu hình | ☐ Đạt ☐ Không đạt | ⚠ cần khoá đã duyệt ngôn ngữ |

---

### MH-15 — Trang tiến độ «Con học tới đâu rồi?»

**Mục đích:** Trang hồ sơ tiến độ cố định, hiện ngay trong khung chat khi học viên (hoặc phụ huynh) hỏi «xem tiến độ», «con học tới đâu rồi».

**Ai dùng:** Học viên, phụ huynh.

**Đường dẫn:** Hiện trong khung chat khi gõ «xem tiến độ» hoặc «con học tới đâu rồi?». Không có địa chỉ riêng.

**Các thành phần trên màn hình:**
- Tiêu đề hồ sơ: «Hồ sơ <tên>»; huy hiệu bậc («🏅 Bậc …») hoặc «🌱 Mới bắt đầu»; xưng hô theo tuổi («Bé» hoặc «Bạn»).
- Số liệu nhanh: «Buổi đã học», «Bài học» (số khoá).
- Mỗi khoá: tên; trạng thái «✅ Xong rồi!», «📖 Đang học» hoặc «🆕 Chưa học»; «% hoàn thành» (thanh); «Điểm gần nhất: N»; với khoá luyện nói ghi «Nói đúng N câu», với khoá kiến thức ghi «Làm đúng N» và **tên phần**.
- «Kỹ năng của <tên>»: «💪 Câu đã thuộc» (nếu chưa có thì «… sẽ có câu thuộc sau khi nói đúng nhé!»); «🤔 Câu hay nhầm» kèm «Hay nhầm: … N lần» (nếu chưa có thì lời động viên); «🔔 Câu cần ôn hôm nay» (không có thì «Hôm nay không có câu nào cần ôn.»).
- «Các buổi đã học»: danh sách buổi, buổi ôn ghi «🔁 Ôn: N câu đúng»; chưa có thì «Chưa có buổi học nào.»
- Khi chưa có bài: «Chưa có bài nào cho …», «Nhờ thầy cô giao bài nhé.»; chưa học: «Mình bắt đầu học thôi nào!»
- Lỗi: «Chưa mở được trang tiến độ.», «Đang chờ số liệu… Đợi một chút nhé.»

**Luồng thao tác:** (1) Gõ «xem tiến độ». (2) Giáo viên AI mở trang hồ sơ. (3) Học viên xem, cuộn.

**Quy tắc nghiệp vụ:**
- Trang **cố định** (không do AI tự soạn), danh tính lấy từ tài khoản đăng nhập, **không cần tham số**.
- Chỉ hiện dữ liệu của chính người đăng nhập.
- Xưng hô theo tuổi: bé dùng giọng thân thiện với bé.
- Số liệu lấy cùng nguồn với trang web `/hoc` và quản trị (cùng tiến độ).

**Acceptance Criteria:**
- Cho học viên đã học, khi hỏi «con học tới đâu rồi» thì trang hồ sơ hiện ngay trong khung chat với tiến độ từng khoá.
- Cho khoá kiến thức, khi xem thì hiện tên phần và dòng «Làm đúng».
- Cho học viên chưa học gì, khi mở thì hiện lời mời bắt đầu, không lỗi.
- Cho số liệu, khi so với `/hoc` → «Hành trình của tôi» thì khớp.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-15-01 | Đăng nhập học viên đã học vài buổi, gõ «xem tiến độ» | «con học tới đâu rồi?» | Trang hồ sơ hiện trong khung chat, có tên, bậc/huy hiệu, từng khoá và % hoàn thành | ☐ Đạt ☐ Không đạt | |
| TC-15-02 | Xem mục từng khoá luyện nói | — | Có trạng thái, «% hoàn thành», «Nói đúng N câu» | ☐ Đạt ☐ Không đạt | |
| TC-15-03 | Xem mục từng khoá kiến thức | — | Có tên phần và «Làm đúng N» | ☐ Đạt ☐ Không đạt | ⚠ cần khoá kiến thức |
| TC-15-04 | Xem khu «Kỹ năng» | Học viên có câu nói sai | Có «Câu hay nhầm» kèm số lần; «Câu cần ôn hôm nay» đúng với `/hoc` | ☐ Đạt ☐ Không đạt | |
| TC-15-05 | Học viên mới chưa học | Tài khoản mới | Hiện «Mình bắt đầu học thôi nào!» hoặc «Học xong buổi đầu, tiến độ sẽ hiện ở đây.» | ☐ Đạt ☐ Không đạt | |
| TC-15-06 | Học viên chưa được cấp bài | Xem MH-28 | Hiện «Nhờ thầy cô giao bài nhé.» | ☐ Đạt ☐ Không đạt | |
| TC-15-07 | Đối chiếu với `/hoc` → «Hành trình của tôi» | MH-05 | Số câu, điểm khớp nhau | ☐ Đạt ☐ Không đạt | |
| TC-15-08 | Với tài khoản bé: kiểm tra xưng hô | Tài khoản bé | Dùng «Bé…», giọng thân thiện | ☐ Đạt ☐ Không đạt | ⚠ cần tài khoản bé |
| TC-15-09 | Mở trong giao diện tối của ứng dụng | — | Đọc được, không mất chữ | ☐ Đạt ☐ Không đạt | |
| TC-15-10 | Ngay sau khi vừa học xong 3 câu, xem lại trang | — | Số liệu đã cập nhật (không lệch vài buổi) | ☐ Đạt ☐ Không đạt | |

---

### MH-16 — Trang giáo viên: đăng nhập

**Mục đích:** Giáo viên đăng nhập để xem lớp được giao, tiến độ, báo lỗi và quản lý soạn bài.

**Ai dùng:** Giáo viên.

**Đường dẫn:** `https://aiirob.aiilab.vn/giao-vien`

**Các thành phần trên màn hình:** Tiêu đề «Trang giáo viên», dòng «Xem tiến độ các lớp được giao và soạn bài.»; ô «Tên đăng nhập»; ô «Mật khẩu» (có «Hiện»/«Ẩn»); nút «Đăng nhập»; phần gập «Dùng mã giáo viên» với ô «Mã giáo viên» (mẫu `ABCDE-FGHJK`) và «Tiếp tục bằng mã»; ghi chú «Tài khoản và mã giáo viên do quản trị viên cấp.»

**Luồng thao tác:** (1) Mở `/giao-vien`. (2) Nhập `giaovien` / `giaovien` → «Đăng nhập». (3) Thành công: sang MH-17. (4) Bấm «Đăng xuất» để thoát.

**Quy tắc nghiệp vụ:**
- Đăng nhập bằng **tài khoản giáo viên** hoặc **mã giáo viên**. **Tài khoản học viên không vào được**; thông báo cố ý chung: «Sai tên đăng nhập hoặc mật khẩu giáo viên.»
- Mã giáo viên sai: «Mã giáo viên không đúng.»
- Sai nhiều lần: «Sai nhiều lần. Chờ 15 phút rồi thử lại.»
- Phiên đăng nhập sống **12 giờ**.
- Giáo viên bị khoá thì không vào được.

**Acceptance Criteria:**
- Cho tài khoản giáo viên đúng, khi đăng nhập thì vào trang «Chào <tên>».
- Cho tài khoản học viên (`hocvien`), khi nhập ở đây thì bị từ chối bằng thông báo chung.
- Cho mật khẩu sai, khi bấm thì hiện lỗi trong form và giữ tên đăng nhập.
- Cho «Đăng xuất», khi bấm thì quay lại màn đăng nhập.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-16-01 | Mở trang giáo viên | `https://aiirob.aiilab.vn/giao-vien` | Hiện «Trang giáo viên» với form đăng nhập | ☐ Đạt ☐ Không đạt | |
| TC-16-02 | Đăng nhập giáo viên thử | `giaovien` / `giaovien` | Vào trang «Chào <tên>» (MH-17) | ☐ Đạt ☐ Không đạt | Tài khoản thử |
| TC-16-03 | Sai mật khẩu | `giaovien` / `sai` | «Sai tên đăng nhập hoặc mật khẩu giáo viên.»; tên được giữ | ☐ Đạt ☐ Không đạt | |
| TC-16-04 | Đăng nhập bằng tài khoản **học viên** | `hocvien` / `hocvien` | Bị từ chối với cùng thông báo chung (không lộ mật khẩu đúng hay sai) | ☐ Đạt ☐ Không đạt | |
| TC-16-05 | Dùng mã giáo viên | Mở «Dùng mã giáo viên»; mã đúng | Vào trang giáo viên | ☐ Đạt ☐ Không đạt | ⚠ cần mã giáo viên thật |
| TC-16-06 | Mã giáo viên sai | `AAAAA-AAAAA` | «Mã giáo viên không đúng.» | ☐ Đạt ☐ Không đạt | |
| TC-16-07 | Bấm «Đăng xuất» | — | Về màn đăng nhập; mở lại `/giao-vien` phải đăng nhập lại | ☐ Đạt ☐ Không đạt | |
| TC-16-08 | Sai nhiều lần liên tiếp | 6 lần sai | «Sai nhiều lần. Chờ 15 phút rồi thử lại.» | ☐ Đạt ☐ Không đạt | Test **cuối cùng** |
| TC-16-09 | Xem trên điện thoại | ~375 px | Form gọn, bấm được | ☐ Đạt ☐ Không đạt | |

---

### MH-17 — Trang giáo viên: lớp được giao, tiến độ lớp, báo lỗi

**Mục đích:** Giáo viên theo dõi từng lớp: ai học tới đâu, điểm kiểm, và những trang học viên đã báo sai.

**Ai dùng:** Giáo viên.

**Đường dẫn:** `/giao-vien` sau khi đăng nhập.

**Các thành phần trên màn hình:**
- Đầu trang: «Chào <tên>», dòng «N lớp được giao», liên kết «Đăng xuất».
- Mỗi lớp là một thẻ: tên lớp; «N học viên · đã dùng/số chỗ chỗ · hạn …»;
- Bảng tiến độ: **Học viên · Khoá · Tiến độ · Điểm kiểm · Ngôn ngữ · Lần cuối**. Tiến độ ghi «xong», «phần x/y» hoặc «chưa học»; điểm kiểm dạng «đạt/tổng».
- Bảng «Báo nội dung sai»: **Lúc · Trang · Lý do**.
- Chưa có lớp: «Chưa có lớp nào được giao cho bạn. Nhờ quản trị viên gắn bạn vào lớp.» Lớp chưa có học viên: «Chưa có học viên nào vào lớp.»

**Luồng thao tác:** (1) Đăng nhập. (2) Xem từng lớp. (3) Đọc bảng tiến độ và báo lỗi. (4) Đăng xuất.

**Quy tắc nghiệp vụ:**
- Chỉ hiện **lớp được giao cho giáo viên đó**.
- **Không hiện mã học viên** (giáo viên có mã là vào học thay được); chỉ tên, tiến độ, báo lỗi.
- Trang **chỉ đọc**: không sửa tiến độ ở đây.
- Báo lỗi chỉ gồm các trang của học viên **trong lớp mình**.
- Học viên thử của giáo viên (học thử) **không** lẫn vào số liệu thật.

**Acceptance Criteria:**
- Cho giáo viên được gắn vào một lớp, khi đăng nhập thì thấy đúng lớp đó, số học viên và số chỗ.
- Cho học viên trong lớp đã học, khi xem bảng thì tiến độ và điểm kiểm khớp với `/admin`.
- Cho lớp không gắn với giáo viên, khi giáo viên đăng nhập thì không thấy.
- Cho học viên báo sai một trang, khi xem thì dòng báo hiện ở «Báo nội dung sai» của lớp đó.
- Cho bảng, khi nhìn cột học viên thì không có mã học viên.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-17-01 | Đăng nhập giáo viên có lớp được giao | `giaovien` / `giaovien` | Hiện «Chào <tên>» và «N lớp được giao» | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận tài khoản thử đã được gắn lớp |
| TC-17-02 | Xem thẻ lớp | — | Có tên lớp, «N học viên · … chỗ · hạn …» | ☐ Đạt ☐ Không đạt | |
| TC-17-03 | Xem bảng tiến độ | Lớp có học viên đã học | Mỗi dòng có học viên, khoá, tiến độ (xong / phần x/y / chưa học), điểm kiểm, ngôn ngữ, lần cuối | ☐ Đạt ☐ Không đạt | |
| TC-17-04 | Đối chiếu với `/admin` → Tiến độ học viên | MH-27 | Số liệu khớp | ☐ Đạt ☐ Không đạt | |
| TC-17-05 | Giáo viên chưa được gắn lớp nào | Tài khoản/ mã giáo viên khác | Hiện «Chưa có lớp nào được giao cho bạn…» | ☐ Đạt ☐ Không đạt | |
| TC-17-06 | Lớp chưa có học viên | — | Hiện «Chưa có học viên nào vào lớp.» | ☐ Đạt ☐ Không đạt | |
| TC-17-07 | Học viên trong lớp báo sai một trang (MH-14) | — | Dòng báo xuất hiện ở bảng «Báo nội dung sai» của lớp | ☐ Đạt ☐ Không đạt | |
| TC-17-08 | Kiểm tra không có mã học viên trên trang | — | Không thấy mã `ABCD-EFGH` nào ở bảng | ☐ Đạt ☐ Không đạt | |
| TC-17-09 | Giáo viên A xem lớp của giáo viên B | Hai tài khoản giáo viên | Mỗi người chỉ thấy lớp mình | ☐ Đạt ☐ Không đạt | ⚠ cần hai giáo viên |

---

### MH-18 — Trang giáo viên: soạn bài bằng trợ lý AI, quyền, khoá API

**Mục đích:** Khung «Soạn bài bằng trợ lý AI» trên trang giáo viên: cho giáo viên biết mình có những quyền soạn nào, cách nối trợ lý AI của mình, tạo và thu hồi **khoá API** (cho công cụ soạn bài chạy không có trình duyệt), và xem các khoá mình đã tạo.

**Ai dùng:** Giáo viên.

**Đường dẫn:** `/giao-vien`, khung «Soạn bài bằng trợ lý AI» (ngay dưới lời chào).

**Các thành phần trên màn hình:**
- Danh sách **quyền** đánh dấu ✓ hoặc —: Soạn · Dịch · Duyệt bản dịch · Xuất bản · Sửa mọi khoá (kèm mô tả).
- Hướng dẫn: dùng chính app AiiRob như học viên, đăng nhập **tài khoản giáo viên** để mở các việc soạn bài; hướng dẫn nối công cụ soạn bài ngoài (hai cách: đăng nhập trình duyệt hoặc khoá API).
- Nếu chưa có quyền soạn: dòng đỏ «Bạn chưa có quyền soạn. Nhờ quản trị viên cấp.»
- Ô «Tên máy» + nút «Tạo khoá API» (chỉ hiện khi có quyền soạn hoặc sửa mọi khoá); khung xanh «Khoá mới — chép ngay, trang này không hiện lại.» kèm lệnh nối; bảng các khoá đã tạo (**Khoá · Tạo lúc**) với nút «Thu hồi».
- Bảng «Khoá bạn đã tạo»: **Tên · Mã · Trạng thái · Thẩm định**.

**Luồng thao tác:** (1) Xem quyền của mình. (2) (Nếu có quyền soạn) gõ tên máy → «Tạo khoá API» → chép khoá ngay. (3) Khi không dùng nữa bấm «Thu hồi». (4) Xem bảng khoá mình đã tạo.

**Quy tắc nghiệp vụ:**
- Quyền: **Soạn** (tạo/sửa khoá của mình, mặc định); **Dịch** (lưu bản dịch, mặc định); **Duyệt bản dịch**; **Xuất bản** (tự xuất bản sau khi thẩm định đạt; không có quyền này thì khoá vào hàng chờ quản trị); **Sửa mọi khoá** (kể cả khoá người khác).
- Khoá API **chỉ hiện một lần** lúc tạo; mỗi giáo viên giữ tối đa **5 khoá gần nhất**; sống 1 năm; thu hồi là chết ngay.
- Khi giáo viên bị khoá thì mọi khoá API và kết nối của người đó ngừng trong khoảng 1 phút.
- Giáo viên thiếu cả quyền Soạn lẫn Sửa mọi khoá: vẫn đăng nhập, xem được lớp, đọc được, nhưng **không tạo được khoá API và không ghi được**.

**Acceptance Criteria:**
- Cho giáo viên có quyền soạn, khi xem trang thì thấy dấu ✓ đúng quyền và có nút «Tạo khoá API».
- Cho giáo viên không có quyền soạn, khi xem thì thấy «Bạn chưa có quyền soạn…» và không có nút «Tạo khoá API».
- Cho nút «Tạo khoá API», khi bấm thì hiện khoá một lần; tải lại trang thì không thấy lại khoá.
- Cho một khoá trong bảng, khi bấm «Thu hồi» thì khoá biến mất khỏi bảng.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-18-01 | Xem khung «Soạn bài bằng trợ lý AI» | Đăng nhập `giaovien` | Hiện danh sách quyền với ✓/—; khớp với quyền quản trị cấp (MH-29) | ☐ Đạt ☐ Không đạt | |
| TC-18-02 | Giáo viên có quyền soạn: gõ tên máy và bấm «Tạo khoá API» | «MacBook test» | Hiện khung «Khoá mới — chép ngay, trang này không hiện lại.» | ☐ Đạt ☐ Không đạt | Chỉ test nếu được phép tạo khoá thật |
| TC-18-03 | Tải lại trang sau khi tạo khoá | F5 | Khoá cũ không hiện lại; bảng chỉ có tên và thời điểm tạo | ☐ Đạt ☐ Không đạt | |
| TC-18-04 | Bấm «Thu hồi» ở khoá vừa tạo | — | Khoá biến khỏi bảng | ☐ Đạt ☐ Không đạt | |
| TC-18-05 | Giáo viên không có quyền soạn | Tài khoản giáo viên chỉ có quyền đọc | Thấy «Bạn chưa có quyền soạn. Nhờ quản trị viên cấp.»; không có nút «Tạo khoá API» | ☐ Đạt ☐ Không đạt | ⚠ cần giáo viên không có quyền soạn |
| TC-18-06 | Xem «Khoá bạn đã tạo» | Giáo viên đã tạo khoá (MH-19) | Có tên, mã, trạng thái (nháp / chờ duyệt / xuất bản), kết quả thẩm định | ☐ Đạt ☐ Không đạt | |
| TC-18-07 | Tạo hơn 5 khoá API | — | Chỉ giữ 5 khoá gần nhất | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận cách hiển thị khi vượt 5 |

---

### MH-19 — Soạn bài qua trợ lý AI (quy trình của giáo viên)

**Mục đích:** Giáo viên soạn khoá, dịch, học thử, thẩm định và xuất bản **bằng trợ lý AI của chính mình** ngay trong khung chat (đăng nhập tài khoản giáo viên). Máy chủ AiiRob giữ bốn việc: cổng kiểm, phân quyền, thẩm định, học thử.

**Ai dùng:** Giáo viên (có quyền tương ứng).

**Đường dẫn:** Khung chat của ứng dụng trò chuyện AI, app AiiRob đã đăng nhập bằng tài khoản giáo viên (MH-09).

**Các thành phần trên màn hình:** Toàn bộ qua hội thoại. Các việc có thể nhờ trợ lý AI: xem khoá sửa được; xem toàn khoá kèm đáp án; tạo khoá nháp; sửa thông tin (tên, Master Prompt, tài liệu nguồn, đối tượng, khối an toàn, xưng hô); lưu cả kịch bản hoặc một nút; lấy việc cần dịch, lưu bản dịch, duyệt ngôn ngữ; **học thử**; xem gói **thẩm định** và nộp kết quả; **xuất bản**; xem số đo học viên thật và báo lỗi nội dung.

**Luồng thao tác (tóm tắt 5 bước, như trang giới thiệu):**
1. **Soạn:** đưa tài liệu nguồn, cùng AI viết kịch bản; lưu qua cổng kiểm.
2. **Dịch:** ra nhiều ngôn ngữ, giữ đúng thuật ngữ; ngôn ngữ chờ duyệt.
3. **Học thử:** giáo viên học chính khoá nháp của mình trên học viên thử riêng.
4. **Thẩm định:** chấm theo tiêu chí cố định, ghi bằng chứng.
5. **Xuất bản:** nếu có quyền «Xuất bản» thì xuất bản ngay; không thì vào hàng chờ duyệt của quản trị (MH-24).

**Quy tắc nghiệp vụ:**
- **Cổng kiểm:** kịch bản hỏng **không lưu được**; AI nhận danh sách lỗi để sửa. Mỗi nút luyện nói bắt buộc: lời bot **chứa nguyên văn** câu mục tiêu; mã nút liên tiếp; có lời kết. Nếu khai giai đoạn thì **đúng thứ tự S1→S8 và bắt buộc có S7**.
- **Phân quyền:** mỗi giáo viên chỉ sửa khoá **mình tạo** (trừ khi có «Sửa mọi khoá»). Học viên gọi các việc soạn bài sẽ bị từ chối (không đòi đăng nhập lại).
- **Chống đè nhau:** mỗi lần ghi tăng số phiên bản; hai cửa sổ ghi cùng lúc thì cửa sổ sau bị từ chối.
- **Thẩm định:** bộ **10 tiêu chí cố định**, trong đó **6 bắt buộc**: đúng nguồn, đáp án đúng, suy ra được, đề rõ ràng, an toàn, mục tiêu khớp. Bằng chứng mỗi tiêu chí tối thiểu 15 ký tự. Kết luận «đạt» mà còn tiêu chí bắt buộc chưa đạt hoặc còn vấn đề nghiêm trọng thì bị từ chối. Với bài luyện nói có tiêu chí riêng theo loại khoá.
- Thẩm định gắn với **phiên bản nội dung**: sửa một chữ thì thẩm định cũ hết hiệu lực; thêm bản dịch thì không phải thẩm định lại.
- **Kiểm tự động** vẫn chạy kể cả khi đã thẩm định đạt: máy bắt các lỗi (đáp án nằm sẵn trong đề, hai lựa chọn giống hệt, công thức mô phỏng không tính ra số, gán phương pháp mô phỏng cho nút không có mô phỏng…). Còn lỗi thì **không xuất bản được**.
- Khoá đang **xuất bản** mà bị sửa nội dung thì **về nháp** (học viên mới không mở được cho tới khi xuất bản lại; người đang học dở vẫn học bản đã ghim).
- Ngôn ngữ dịch **chỉ tới học viên sau khi được duyệt**.
- Học thử **không làm bẩn số liệu thật**.
- Máy chủ **không tốn chi phí AI** khi giáo viên soạn (dùng trợ lý AI của giáo viên).

**Acceptance Criteria:**
- Cho giáo viên có quyền soạn, khi nhờ tạo khoá mới thì khoá nháp xuất hiện ở `/admin` → Nội dung với trạng thái «Nháp» và tác giả là giáo viên đó.
- Cho kịch bản vi phạm cổng kiểm, khi lưu thì bị từ chối kèm danh sách lỗi cụ thể.
- Cho khoá chưa thẩm định đạt, khi nhờ xuất bản thì bị từ chối.
- Cho giáo viên không có quyền «Xuất bản», khi gửi thì khoá vào hàng «Chờ duyệt» của quản trị.
- Cho giáo viên A, khi nhờ sửa khoá của giáo viên B (không có «Sửa mọi khoá») thì bị từ chối.
- Cho học viên (`hocvien`), khi nhờ soạn bài thì bị từ chối bằng lỗi thường.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-19-01 | Đăng nhập `giaovien` ở app AiiRob, chào | «chào» | Gợi ý việc của giáo viên (soạn/thẩm định/xuất bản/học thử) | ☐ Đạt ☐ Không đạt | |
| TC-19-02 | Nhờ xem danh sách khoá sửa được | «cho tôi xem các khoá của tôi» | Liệt kê khoá nháp của giáo viên và khoá đã xuất bản (chỉ xem) | ☐ Đạt ☐ Không đạt | |
| TC-19-03 | Nhờ tạo khoá nháp mới | Tên + loại khoá | Khoá mới xuất hiện ở `/admin` → Nội dung, trạng thái «Nháp», tác giả đúng | ☐ Đạt ☐ Không đạt | Nhờ quản trị xoá sau |
| TC-19-04 | Nhờ lưu kịch bản có lỗi cổng kiểm | Lời bot không chứa nguyên văn câu mục tiêu | Bị từ chối kèm lỗi cụ thể; không lưu | ☐ Đạt ☐ Không đạt | |
| TC-19-05 | Nhờ học thử khoá nháp | — | Học được khoá nháp của mình; số liệu thật không bị lẫn (kiểm ở MH-27) | ☐ Đạt ☐ Không đạt | |
| TC-19-06 | Nhờ xuất bản khoá chưa thẩm định | — | Bị từ chối, nêu cần thẩm định đạt trước | ☐ Đạt ☐ Không đạt | |
| TC-19-07 | Thẩm định với bằng chứng quá ngắn | Bằng chứng 5 ký tự | Bị từ chối (cần ≥ 15 ký tự) | ☐ Đạt ☐ Không đạt | ⚠ khó thao tác bằng hội thoại, có thể bỏ qua |
| TC-19-08 | Giáo viên không có quyền «Xuất bản» gửi khoá đã thẩm định đạt | — | Khoá vào «Chờ duyệt» (MH-24) | ☐ Đạt ☐ Không đạt | ⚠ cần giáo viên không có quyền «Xuất bản» |
| TC-19-09 | Giáo viên A nhờ sửa khoá của B | — | Bị từ chối do không phải khoá của mình | ☐ Đạt ☐ Không đạt | ⚠ cần hai giáo viên |
| TC-19-10 | Đăng nhập `hocvien`, nhờ «tạo khoá mới» | — | Bị từ chối bằng lỗi thường, không bắt đăng nhập lại | ☐ Đạt ☐ Không đạt | |
| TC-19-11 | Sửa nội dung một khoá **đã xuất bản** | Đổi một nút | Khoá **về nháp**; học viên mới không mở được; xuất bản lại thì mở lại | ☐ Đạt ☐ Không đạt | Test cùng quản trị viên, trên khoá thử |

---

### MH-20 — Quản trị: đăng nhập

**Mục đích:** Chỉ quản trị viên được vào trang quản trị.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `https://aiirob.aiilab.vn/admin`

**Các thành phần trên màn hình:** Tiêu đề «Quản trị AiiRob», dòng «Nhập mật khẩu quản trị để tiếp tục.», ô «Mật khẩu» (có «Hiện»/«Ẩn»), nút «Vào trang quản trị». **Không có ô tên đăng nhập** — chỉ một mật khẩu chung.

**Luồng thao tác:** Nhập mật khẩu (xin anh Thành) → «Vào trang quản trị» → mở giao diện quản trị (MH-21…). Mật khẩu sai thì hiện «Sai mật khẩu.»

**Quy tắc nghiệp vụ:**
- Phiên đăng nhập sống **12 giờ**; mọi lệnh trong trang quản trị đều cần phiên này (không có phiên thì bị ngắt kết nối).
- Sai nhiều lần: «Sai nhiều lần. Chờ 15 phút rồi thử lại.»
- Nếu hệ thống chưa đặt mật khẩu quản trị thì trang **đóng hẳn** («Trang quản trị chưa bật…»).

**Acceptance Criteria:**
- Cho mật khẩu đúng, khi bấm «Vào trang quản trị» thì vào giao diện quản trị.
- Cho mật khẩu sai, khi bấm thì hiện «Sai mật khẩu.» và không vào được.
- Cho người chưa đăng nhập, khi mở `/admin` thì chỉ thấy màn mật khẩu, không thấy dữ liệu.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-20-01 | Mở `/admin` trong cửa sổ ẩn danh | — | Chỉ thấy «Quản trị AiiRob» và ô mật khẩu, không có dữ liệu | ☐ Đạt ☐ Không đạt | |
| TC-20-02 | Nhập mật khẩu đúng | Xin anh Thành | Vào giao diện quản trị; góc trên báo trạng thái kết nối | ☐ Đạt ☐ Không đạt | |
| TC-20-03 | Nhập mật khẩu sai | `saimatkhau` | «Sai mật khẩu.» | ☐ Đạt ☐ Không đạt | |
| TC-20-04 | Bấm «Hiện» ở ô mật khẩu | — | Mật khẩu hiện rõ; bấm «Ẩn» thì ẩn lại | ☐ Đạt ☐ Không đạt | |
| TC-20-05 | Sai nhiều lần liên tiếp | 6 lần sai | «Sai nhiều lần. Chờ 15 phút rồi thử lại.» | ☐ Đạt ☐ Không đạt | Test **cuối cùng** |
| TC-20-06 | Đóng trình duyệt, mở lại trong 12 giờ | — | Vẫn đăng nhập (không hỏi lại) | ☐ Đạt ☐ Không đạt | ⚠ hết 12 giờ phải đăng nhập lại — chỉ ghi nhận |
| TC-20-07 | Xem thanh bên | — | Có các nhóm: **Bài học** (Nội dung, Chờ duyệt, Nhóm sản phẩm (L1), Phương pháp học), **Học viên** (Tiến độ học viên, Quyền truy cập, Lớp và giáo viên, Tài khoản), **Vận hành** (Sức khoẻ bài học, Duyệt trang, Cảnh báo, Cài đặt), liên kết «Trang học viên» | ☐ Đạt ☐ Không đạt | |
| TC-20-08 | Khi mất kết nối máy chủ | Tắt mạng | Hiện «Chưa nối máy chủ» kèm ô địa chỉ và «Lưu và nối lại»; mở lại mạng nối được | ☐ Đạt ☐ Không đạt | |

---

### MH-21 — Quản trị: Nội dung — danh sách và tạo sản phẩm

**Mục đích:** Quản lý các **sản phẩm** (khoá/bài học): xem danh sách, lọc, tìm, tạo mới.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → thanh bên **Bài học → Nội dung** (màn mặc định, tiêu đề «Thư viện nội dung»).

**Các thành phần trên màn hình:** Nút «+ Sản phẩm mới»; ô tìm «Tìm tên hoặc mã…»; bộ lọc trạng thái **Tất cả · Nháp · Chờ duyệt · Đã xuất bản**; danh sách sản phẩm (tên, mã, trạng thái, nhãn nhóm, số bản, tác giả, kết quả thẩm định); đếm số sản phẩm cuối danh sách. Biểu mẫu «Sản phẩm mới»: **Mã** (2–20 ký tự không dấu, số, `-` `_`), **Tên sản phẩm**, **Nhóm (L1)**, **Loại khoá** (Luyện nói — mỗi nút một câu mẫu / Kiến thức — tài chính, y tế…), nút «Tạo sản phẩm» và «Huỷ». Chưa chọn sản phẩm thì hiện «Chọn một sản phẩm để sửa».

**Luồng thao tác:** (1) Xem/lọc/tìm. (2) Bấm «+ Sản phẩm mới» → nhập mã, tên, nhóm, loại khoá → «Tạo sản phẩm». (3) Bấm một sản phẩm để sửa (MH-22, MH-23).

**Quy tắc nghiệp vụ:**
- **Chặn tạo trùng mã**: báo «Đã có sản phẩm mã «…»», không đè mất dữ liệu cũ.
- **Loại khoá không đổi được sau khi đã có bài**.
- Ở đây quản trị **chỉ xem và chỉnh tay**: **soạn bài là việc của giáo viên** qua trợ lý AI (MH-19); các nút sinh/dịch tự động bằng AI của hệ thống **mặc định tắt**.
- Học viên chỉ thấy sản phẩm **Đã xuất bản**.
- Đang sửa dở có thay đổi chưa lưu mà chuyển sản phẩm: hỏi «Bỏ thay đổi chưa lưu?» với «Bỏ và tạo mới» / «Ở lại sửa».

**Acceptance Criteria:**
- Cho danh sách, khi bấm bộ lọc «Đã xuất bản» thì chỉ còn sản phẩm đã xuất bản.
- Cho ô tìm, khi gõ một phần tên/mã thì danh sách lọc theo.
- Cho mã đã có, khi tạo lại thì báo trùng và không đè dữ liệu cũ.
- Cho mã sai định dạng (có dấu/ký tự lạ/quá ngắn), khi tạo thì báo lỗi.
- Cho thay đổi chưa lưu, khi chuyển sang tạo mới thì hỏi xác nhận.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-21-01 | Mở tab **Nội dung** | — | Có danh sách sản phẩm, nút «+ Sản phẩm mới», đếm số sản phẩm | ☐ Đạt ☐ Không đạt | |
| TC-21-02 | Bấm lần lượt bộ lọc Nháp / Chờ duyệt / Đã xuất bản / Tất cả | — | Danh sách đổi theo đúng trạng thái | ☐ Đạt ☐ Không đạt | |
| TC-21-03 | Tìm theo tên, theo mã | Ví dụ `EN-` | Chỉ còn sản phẩm khớp | ☐ Đạt ☐ Không đạt | |
| TC-21-04 | Bấm «+ Sản phẩm mới», tạo khoá luyện nói thử | Mã `TEST-KHANG`, tên «Khoá thử Khang», nhóm bất kỳ, Luyện nói | Sản phẩm mới ở trạng thái «Nháp», mở sẵn để sửa | ☐ Đạt ☐ Không đạt | Xoá sau khi test (MH-23) |
| TC-21-05 | Tạo lại cùng mã | `TEST-KHANG` | Báo đã có sản phẩm mã đó; không đè | ☐ Đạt ☐ Không đạt | |
| TC-21-06 | Tạo với mã sai định dạng | `x` hoặc `Mã có dấu` | Báo lỗi về định dạng mã | ☐ Đạt ☐ Không đạt | |
| TC-21-07 | Tạo khoá loại Kiến thức | `TEST-KT`, «Kiến thức» | Tạo được; hiện thêm khung «Khoá kiến thức» khi mở | ☐ Đạt ☐ Không đạt | Xoá sau khi test |
| TC-21-08 | Đang sửa sản phẩm có thay đổi chưa lưu, bấm «+ Sản phẩm mới» | — | Hỏi «Bỏ thay đổi chưa lưu?»; «Ở lại sửa» giữ nguyên | ☐ Đạt ☐ Không đạt | |
| TC-21-09 | Xem nhãn trạng thái và tác giả | Khoá do giáo viên tạo | Có nhãn tác giả và kết quả thẩm định | ☐ Đạt ☐ Không đạt | |
| TC-21-10 | Xem trên điện thoại | ~375 px | Có nút quay lại danh sách; thao tác được | ☐ Đạt ☐ Không đạt | |

---

### MH-22 — Quản trị: Nội dung — thông tin, Master Prompt, khối riêng (L2), luật rẽ nhánh

**Mục đích:** Sửa thông tin một sản phẩm: tên, nhóm, loại khoá, xưng hô, Master Prompt (cách dạy), khối riêng ghi đè, luật ôn bù.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Nội dung** → chọn sản phẩm.

**Các thành phần trên màn hình:**
- Đầu khung: tên, mã, nhãn trạng thái («Nháp» / «Chờ duyệt» / «Đã xuất bản»), số bản, nhóm, tác giả, kết quả thẩm định.
- Thanh lệnh: «Lưu thông tin», nhãn «Thông tin chưa lưu» (khi có sửa), «Xuất bản…» / «Gỡ xuất bản…», «Sinh bài từ Master Prompt», «Thẩm định», «Chạy thử», «Xem thử trang» (khoá kiến thức), «Hâm nóng cache», «Số đo».
- Thẻ **Thông tin**: Mã, Tên sản phẩm, Số nút dự kiến (2–20), Nhóm (L1), Loại khoá.
- Thẻ **Khoá kiến thức** (chỉ khoá kiến thức): Lĩnh vực (Tài chính/Y tế/Khác), Ngôn ngữ nguồn, Phương pháp mặc định, «Điểm kiểm chưa có bản dịch đã duyệt» (Ẩn đi, dạy bằng lời (chặn) / Hiện bằng ngôn ngữ nguồn), Đối tượng học viên, **Khối an toàn** (hiện đầu mọi trang học, học viên không đóng được), **Tài liệu nguồn** (nguồn chân lý duy nhất về số liệu, ngưỡng, định nghĩa).
- Thẻ **Xưng hô**: «Bot tự xưng», «Gọi học viên là» (ví dụ cô/con; trống = mình/bạn).
- Thẻ **Master Prompt**: ô văn bản lớn (nhãn «khối SCOPE»).
- Mục gập **Khối riêng của sản phẩm (L2)**: «Xem prompt hợp nhất», «Hiện / ẩn bảng khối».
- Mục gập **Luật rẽ nhánh**: «Nạp luật», «Lưu luật», «Hiện / ẩn»; ô «Bộ luật (JSON)».

**Luồng thao tác:** Sửa các ô → bấm «Lưu thông tin» (nhãn «Thông tin chưa lưu» biến mất; thông báo «Đã lưu thông tin.»). Muốn xem prompt thực tế: «Xem prompt hợp nhất».

**Quy tắc nghiệp vụ:**
- **Master Prompt có 10 khối**, kế thừa từ nhóm L1 xuống sản phẩm L2; hai khối **an toàn** và **ràng buộc cứng** luôn **Khoá** (sản phẩm không ghi đè được). Khối để trống = kế thừa nguyên.
- Xưng hô: 1–3 chữ, tối đa 20 ký tự; ô trống = «mình»/«bạn»; sai thì báo lỗi. Lưu một phần (không đụng xưng hô) thì giữ nguyên xưng hô cũ. Đổi xưng hô thì câu cố định mới được tổng hợp giọng lại (bấm «Hâm nóng cache» để làm trước).
- Khoá cho trẻ nhỏ (đối tượng/khối vai trò nhắc tới bé, trẻ em, mầm non…): lời khen/sửa do AI sinh bị giới hạn ngắn.
- **Luật rẽ nhánh:** chèn lại câu ôn khi học viên yếu; có **trần lặp** bắt buộc (`max_lap`) để không lặp mãi.
- **Nút sinh/dịch bằng AI của hệ thống mặc định tắt** (bật bằng cấu hình riêng). **⚠ cần xác nhận** trên production nút «Sinh bài từ Master Prompt» có hiện hay không.
- Sửa tay **không phá được** giáo trình: lưu đi qua cùng cổng kiểm như lúc sinh.
- Sửa nội dung khoá **đang xuất bản** thì khoá về nháp (xem MH-19).

**Acceptance Criteria:**
- Cho sản phẩm đang mở, khi sửa Tên rồi «Lưu thông tin» thì tên mới hiện ở danh sách.
- Cho thông tin đã sửa chưa lưu, khi nhìn thanh lệnh thì có nhãn «Thông tin chưa lưu».
- Cho xưng hô nhập quá dài/quá nhiều chữ, khi lưu thì báo lỗi.
- Cho nhóm L1 khoá khối an toàn, khi sản phẩm cố ghi đè thì không được.
- Cho luật rẽ nhánh sai định dạng, khi «Lưu luật» thì báo lỗi, không lưu.
- Cho «Xem prompt hợp nhất», khi bấm thì hiện prompt đã ghép từ khối nhóm và khối sản phẩm.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-22-01 | Chọn sản phẩm thử `TEST-KHANG`; sửa «Tên sản phẩm» | «Khoá thử Khang v2» | Hiện «Thông tin chưa lưu»; bấm «Lưu thông tin» → «Đã lưu thông tin.», tên mới ở danh sách | ☐ Đạt ☐ Không đạt | |
| TC-22-02 | Sửa «Số nút dự kiến» ngoài khoảng 2–20 | `50` | Không nhận (giới hạn 2–20) hoặc báo lỗi | ☐ Đạt ☐ Không đạt | |
| TC-22-03 | Nhập Xưng hô | «Bot tự xưng»: `cô`, «Gọi học viên là»: `con` + Lưu | Lưu được; câu cố định kế tiếp dùng cô/con | ☐ Đạt ☐ Không đạt | |
| TC-22-04 | Nhập xưng hô quá dài | 25 ký tự | Báo lỗi, không lưu | ☐ Đạt ☐ Không đạt | |
| TC-22-05 | Viết Master Prompt rồi «Lưu thông tin» | Mẫu: Sản phẩm / Học viên / Mục tiêu / Phong cách / Phạm vi | Lưu được; tải lại vẫn còn | ☐ Đạt ☐ Không đạt | |
| TC-22-06 | Mở mục gập «Khối riêng của sản phẩm (L2)», bấm «Xem prompt hợp nhất» | — | Hiện prompt hợp nhất; khối khoá hiển thị là Khoá | ☐ Đạt ☐ Không đạt | |
| TC-22-07 | Mở «Luật rẽ nhánh», bấm «Nạp luật» | — | Hiện bộ luật mặc định (JSON) | ☐ Đạt ☐ Không đạt | |
| TC-22-08 | Sửa luật thành JSON hỏng rồi «Lưu luật» | `{` | Báo lỗi, không lưu | ☐ Đạt ☐ Không đạt | |
| TC-22-09 | Với khoá kiến thức: điền khung «Khoá kiến thức» | Lĩnh vực, ngôn ngữ nguồn `vi`, khối an toàn | Lưu được; khối an toàn hiện đầu trang học (MH-14) | ☐ Đạt ☐ Không đạt | ⚠ cần khoá kiến thức thử |
| TC-22-10 | Xem nút «Sinh bài từ Master Prompt» | — | Ghi lại có hiện hay không; nếu hiện, bấm thử có chạy không | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận (mặc định tắt) |
| TC-22-11 | Chưa có giáo trình: nhìn các nút | Sản phẩm mới | Hiện ghi chú «Chưa có giáo trình nên chưa dùng được Chạy thử, Hâm nóng cache và Số đo.» | ☐ Đạt ☐ Không đạt | |

---

### MH-23 — Quản trị: Nội dung — giáo trình, sửa nút, chạy thử, xuất bản, xoá

**Mục đích:** Soát và sửa tay từng nút của giáo trình, chạy thử như học viên, xuất bản/gỡ xuất bản, xoá.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Nội dung** → chọn sản phẩm → cuộn xuống phần «Giáo trình».

**Các thành phần trên màn hình:**
- «Giáo trình»: số nút, số nút «Cần soát», nút «Mở tất cả» / «Thu gọn»; thẻ «Tên bài» và «Lời kết» (nút «Lưu tên bài và lời kết»).
- Mỗi nút (thu gọn/mở): nhãn giai đoạn (S1…S8, nếu có), **Tình huống**, **Câu mục tiêu**, **Lời bot nói (phải chứa nguyên văn câu mục tiêu)**, **Cách nói khác vẫn đúng (mỗi dòng một cách)**, **Lỗi thường gặp (mỗi dòng một lỗi)**, **Ngữ liệu** (mỗi dòng: từ | nghĩa | /phiên âm/), nút «Lưu nút <mã>». Cảnh báo đỏ «Lời bot chưa chứa nguyên văn câu mục tiêu — … sẽ chặn».
- «Chạy thử» (gõ câu trả lời như học viên; **không ghi vào tiến độ thật**; có «Đóng»); «Xem thử trang» (khoá kiến thức); «Hâm nóng cache» (tổng hợp giọng sẵn cho mọi lời mở và ngữ liệu); «Số đo» (nhảy sang MH-31 đúng sản phẩm).
- «Xuất bản…» → hộp xác nhận «Xuất bản «<mã>»?» («Học viên sẽ học được ngay bản đang lưu trên máy chủ.» + cảnh báo nếu còn sửa chưa lưu) với nút «Xuất bản». «Gỡ xuất bản…» → «Học viên không còn học được sản phẩm này cho tới khi xuất bản lại.»
- «Vùng nguy hiểm» → «Xoá sản phẩm…» → hộp xác nhận phải **gõ đúng mã** → «Xoá vĩnh viễn».

**Luồng thao tác:** (1) Mở nút cần sửa, sửa chữ → «Lưu nút <mã>». (2) Bấm «Chạy thử» để học thử. (3) Khi ổn, «Xuất bản…» → xác nhận. (4) Cần thu hồi: «Gỡ xuất bản…».

**Quy tắc nghiệp vụ:**
- **Lời bot phải chứa nguyên văn câu mục tiêu** (học viên nghe bot mới biết phải nói gì); nếu không, hệ thống **chặn lưu**.
- Mỗi nút luyện nói: mã liên tiếp, câu mục tiêu là **một câu xác định** nói ra được; «Cách nói khác vẫn đúng» 2–4 cách; «Lỗi thường gặp» 2–3 lỗi.
- Giai đoạn (nếu khai) phải theo thứ tự **S1→S8** và **có S7**.
- Sửa nút, xuất bản, chấp nhận câu chấm oan đều đi qua **cùng cổng kiểm** như lúc sinh bài.
- **Chạy thử không ghi tiến độ thật.**
- Xuất bản **ghim bản**: học viên đang học dở vẫn học bản đã ghim; học viên mới học bản mới.
- Bài ở trạng thái nháp không tới học viên.
- Xoá sản phẩm xoá luôn tiến độ của mọi học viên đang học nó và mọi bản đã xuất bản; **không hoàn lại được**.
- Khoá của giáo viên cần **thẩm định đạt** trước khi xuất bản (xem MH-24).

**Acceptance Criteria:**
- Cho nút có lời bot thiếu câu mục tiêu, khi «Lưu nút» thì bị chặn kèm lý do.
- Cho nút đã sửa hợp lệ, khi «Lưu nút» thì lưu và chạy thử dùng nội dung mới.
- Cho «Chạy thử», khi gõ câu trả lời thì bot đáp như với học viên và tiến độ thật của học viên không thay đổi.
- Cho «Xuất bản…», khi xác nhận thì sản phẩm thành «Đã xuất bản» và học viên được cấp quyền thấy khoá ở `/hoc`.
- Cho «Gỡ xuất bản…», khi xác nhận thì học viên không còn thấy khoá.
- Cho «Xoá sản phẩm…», khi gõ sai mã thì nút xoá không chạy.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-23-01 | Mở sản phẩm có giáo trình; bấm «Mở tất cả» rồi «Thu gọn» | — | Các nút mở/đóng; có đếm nút và «Cần soát» | ☐ Đạt ☐ Không đạt | |
| TC-23-02 | Với khoá có 8 giai đoạn (B1–B2): xem nhãn giai đoạn trên từng nút | Khoá B1–B2 | Mỗi nút có nhãn S1…S8 đúng thứ tự | ☐ Đạt ☐ Không đạt | |
| TC-23-03 | Sửa «Lời bot nói» bỏ câu mục tiêu rồi «Lưu nút» | Xoá câu mục tiêu khỏi lời bot | Bị chặn, hiện lý do «chưa chứa nguyên văn câu mục tiêu» | ☐ Đạt ☐ Không đạt | |
| TC-23-04 | Sửa một nút hợp lệ rồi «Lưu nút» | Đổi «Cách nói khác vẫn đúng» thêm một cách | Lưu được; tải lại vẫn còn | ☐ Đạt ☐ Không đạt | |
| TC-23-05 | Sửa «Tên bài» và «Lời kết» rồi «Lưu tên bài và lời kết» | — | Lưu được | ☐ Đạt ☐ Không đạt | |
| TC-23-06 | «Chạy thử» một khoá luyện nói, gõ câu trả lời | Gõ đúng câu mục tiêu | Bot đáp khen và sang câu kế; không đổi tiến độ học viên thật (kiểm ở MH-27) | ☐ Đạt ☐ Không đạt | |
| TC-23-07 | «Hâm nóng cache» | — | Báo đã lưu/đã tổng hợp giọng sẵn (không lỗi) | ☐ Đạt ☐ Không đạt | Có thể mất vài chục giây |
| TC-23-08 | «Xuất bản…» khoá thử → xác nhận | `TEST-KHANG` | Trạng thái thành «Đã xuất bản»; mở `/hoc` bằng học viên có quyền thấy khoá | ☐ Đạt ☐ Không đạt | |
| TC-23-09 | «Gỡ xuất bản…» → xác nhận | — | Khoá về nháp; `/hoc` không còn hiện khoá | ☐ Đạt ☐ Không đạt | |
| TC-23-10 | Xuất bản khi còn sửa chưa lưu | — | Hộp xác nhận có cảnh báo «…phần đó chưa được xuất bản» | ☐ Đạt ☐ Không đạt | |
| TC-23-11 | «Xoá sản phẩm…», gõ **sai** mã | `SAI` | Nút «Xoá vĩnh viễn» không chạy | ☐ Đạt ☐ Không đạt | |
| TC-23-12 | «Xoá sản phẩm…», gõ **đúng** mã (khoá thử) | `TEST-KHANG` | Sản phẩm biến khỏi danh sách | ☐ Đạt ☐ Không đạt | Chỉ xoá khoá thử do mình tạo |
| TC-23-13 | Với khoá kiến thức: bấm «Xem thử trang» | Khoá kiến thức thử | Dựng trang xem thử ngay trong quản trị, không gọi AI | ☐ Đạt ☐ Không đạt | ⚠ cần khoá kiến thức |
| TC-23-14 | Bấm «Số đo» | — | Chuyển sang tab Sức khoẻ bài học đúng sản phẩm | ☐ Đạt ☐ Không đạt | |

---

### MH-24 — Quản trị: Chờ duyệt và thẩm định

**Mục đích:** Hàng chờ các khoá giáo viên đã soạn xong và gửi duyệt; quản trị xem kết quả thẩm định rồi **Xuất bản** hoặc **Trả lại**.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Bài học → Chờ duyệt** (có số đếm đỏ khi có khoá chờ).

**Các thành phần trên màn hình:** Tiêu đề «Khoá giáo viên gửi lên»; mỗi khoá một thẻ: tên, mã, tác giả, «Gửi duyệt bởi …», số nút, ghi chú; **lần thẩm định cuối** (kết luận, phiên bản, người, ngày, «khớp bản hiện tại» hay «bản cũ»); bảng **tiêu chí** (đạt/không đạt, «bắt buộc», bằng chứng); **Kiểm tự động** (lỗi/cảnh báo, hoặc «Không có lỗi hay cảnh báo.»); **Vấn đề đã ghi**; **Lịch sử thẩm định**; nút «Xem thẩm định», «Xuất bản…», «Trả lại…» (ô «Lý do trả lại (bắt buộc)»). Khi trống: «Không có khoá nào chờ duyệt — Khi giáo viên gửi khoá lên … nó hiện ở đây.»

**Luồng thao tác:** (1) Mở thẻ khoá chờ. (2) «Xem thẩm định» đọc kết quả. (3) Đạt đủ điều kiện → «Xuất bản…» → xác nhận. Không đạt → «Trả lại…» nhập lý do → xác nhận (khoá về nháp, giáo viên đọc được lý do).

**Quy tắc nghiệp vụ:**
- Chỉ **xuất bản được** khi có một lần thẩm định **«đạt» đúng phiên bản nội dung hiện tại** và kiểm tự động không còn lỗi. Thẩm định cũ (khoá đã sửa sau đó) hiện «bản cũ» và **không dùng được**.
- «Trả lại» **bắt buộc có lý do**; lý do hiện cho giáo viên.
- Nhóm 6 tiêu chí **bắt buộc** (đúng nguồn, đáp án đúng, suy ra được, đề rõ ràng, an toàn, mục tiêu khớp).
- Quản trị **vẫn là người quyết định cuối** dù thẩm định đạt.
- Khoá của giáo viên **có** quyền «Xuất bản» tự xuất bản được; **không có** thì vào hàng chờ này.

**Acceptance Criteria:**
- Cho khoá giáo viên đã gửi duyệt, khi mở tab thì thấy khoá, tác giả và kết quả thẩm định lần cuối.
- Cho khoá thẩm định đạt đúng phiên bản, khi bấm «Xuất bản…» và xác nhận thì khoá thành «Đã xuất bản».
- Cho khoá thẩm định chưa đạt hoặc bản cũ, khi cố xuất bản thì bị từ chối kèm lý do.
- Cho «Trả lại…» không nhập lý do, khi xác nhận thì không cho gửi.
- Cho khoá bị trả lại, khi giáo viên xem khoá thì thấy lý do.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-24-01 | Mở tab **Chờ duyệt** khi không có khoá chờ | — | Hiện «Không có khoá nào chờ duyệt» | ☐ Đạt ☐ Không đạt | |
| TC-24-02 | Giáo viên gửi một khoá thử vào hàng chờ (MH-19, TC-19-08) rồi mở tab | — | Có thẻ khoá với tác giả, số nút, số đếm đỏ ở thanh bên | ☐ Đạt ☐ Không đạt | ⚠ cần giáo viên không có quyền «Xuất bản» |
| TC-24-03 | Bấm «Xem thẩm định» | — | Hiện kết luận, phiên bản, các tiêu chí kèm bằng chứng, kiểm tự động, vấn đề, lịch sử | ☐ Đạt ☐ Không đạt | |
| TC-24-04 | Khoá thẩm định chưa đạt hoặc bản cũ: bấm «Xuất bản…» | — | Bị từ chối và nêu lý do (chưa đạt/ bản cũ/ còn lỗi kiểm tự động) | ☐ Đạt ☐ Không đạt | |
| TC-24-05 | Khoá thẩm định đạt khớp bản hiện tại: «Xuất bản…» → xác nhận | — | Thành «Đã xuất bản»; biến khỏi hàng chờ; số đếm giảm | ☐ Đạt ☐ Không đạt | |
| TC-24-06 | «Trả lại…» để trống lý do | — | Không cho xác nhận | ☐ Đạt ☐ Không đạt | |
| TC-24-07 | «Trả lại…» với lý do | «nút 3 thiếu nguồn» | Khoá về nháp; biến khỏi hàng chờ; giáo viên thấy lý do khi xem khoá | ☐ Đạt ☐ Không đạt | |
| TC-24-08 | Xem «Lịch sử thẩm định» sau vài lần | — | Liệt kê các lần theo ngày, người, kết quả | ☐ Đạt ☐ Không đạt | |

---

### MH-25 — Quản trị: Nhóm sản phẩm (L1)

**Mục đích:** Đặt **Master Prompt tầng nhóm**: cách dạy chung cho mọi sản phẩm cùng nhóm (ví dụ nhóm tiếng Anh, nhóm tài chính); sản phẩm kế thừa hoặc ghi đè theo quy tắc.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Bài học → Nhóm sản phẩm (L1)**.

**Các thành phần trên màn hình:** Ô chọn nhóm; nút «Lưu nhóm» (có thanh lưu cố định dưới cùng: «Chưa có thay đổi» / thay đổi chưa lưu, «Lưu nhóm»); bảng 10 khối, mỗi khối có chế độ **Kế thừa / Cho phép ghi đè / Khoá**; ghi chú: «Khối Khoá là sàn an toàn: sản phẩm không ghi đè được. Hai khối an toàn luôn ở trạng thái Khoá…»

**Luồng thao tác:** Chọn nhóm → sửa nội dung/chế độ khối → «Lưu nhóm».

**Quy tắc nghiệp vụ:**
- **Khoá:** sàn an toàn, sản phẩm không ghi đè. **Cho phép ghi đè:** sản phẩm được viết lại khối đó. **Kế thừa:** dùng nguyên nội dung nhóm.
- **Hai khối an toàn luôn ở trạng thái Khoá**, không đổi được.
- Sửa nhóm ảnh hưởng mọi sản phẩm cùng nhóm ở lần chạy kế tiếp.
- Có cảnh báo khi rời trang mà chưa lưu.

**Acceptance Criteria:**
- Cho nhóm đã chọn, khi sửa một khối và «Lưu nhóm» thì nội dung được lưu (tải lại vẫn còn).
- Cho khối an toàn, khi xem thì luôn «Khoá» và không đổi được.
- Cho sản phẩm thuộc nhóm, khi «Xem prompt hợp nhất» ở MH-22 thì thấy nội dung nhóm đã ghép.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-25-01 | Mở tab **Nhóm sản phẩm (L1)** | — | Hiện ô chọn nhóm và bảng 10 khối | ☐ Đạt ☐ Không đạt | |
| TC-25-02 | Chọn nhóm khác nhau | — | Bảng khối đổi theo nhóm | ☐ Đạt ☐ Không đạt | |
| TC-25-03 | Xem hai khối an toàn | — | Luôn ở trạng thái «Khoá», không đổi được | ☐ Đạt ☐ Không đạt | |
| TC-25-04 | Sửa một khối không khoá rồi bấm «Lưu nhóm» | Thêm một câu vào khối giọng điệu | Báo đã lưu; tải lại vẫn còn; thanh dưới hiện «Chưa có thay đổi» | ☐ Đạt ☐ Không đạt | Hoàn lại nội dung sau khi test |
| TC-25-05 | Sửa nhưng chưa lưu, bấm sang tab khác | — | Có cảnh báo thay đổi chưa lưu | ☐ Đạt ☐ Không đạt | ⚠ cách hỏi chính xác cần xác nhận |
| TC-25-06 | Đổi khối sang «Kế thừa» / «Cho phép ghi đè» | — | Lưu được; ở MH-22 khối L2 phản ánh đúng (ghi đè được hoặc không) | ☐ Đạt ☐ Không đạt | |

---

### MH-26 — Quản trị: Phương pháp học

**Mục đích:** Thư viện **phương pháp dạy** cho khoá kiến thức (ví dụ ví dụ mẫu rồi luyện, tình huống, mô phỏng…): mỗi phương pháp quy định khối trang nào được dùng, cách chấm và khi nào đổi sang phương pháp khác.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Bài học → Phương pháp học**.

**Các thành phần trên màn hình:** «+ Phương pháp mới»; «Danh sách phương pháp» (nhãn nguồn: mặc định / đã sửa / admin tạo); «Chi tiết phương pháp» gồm: tên (vi/en), **Ý đồ sư phạm**, **Khối trang** (khối được dùng; ô chọn cố định), **Điểm kiểm của nút**, **Cách chấm**, **Luật chuyển bước** (ví dụ sai 2 lần thì đổi phương pháp), ghi chú «cần nút có mô phỏng», «chỉ cho bài luyện nói — không dựng trang»; nút «Sửa», «Nhân bản thành phương pháp mới», «Xoá bản sửa, về bản gốc», «Xoá phương pháp».

**Luồng thao tác:** Chọn phương pháp → xem chi tiết → «Sửa» hoặc «Nhân bản» → lưu. Muốn bỏ bản sửa: «Xoá bản sửa, về bản gốc».

**Quy tắc nghiệp vụ:**
- Có **8 phương pháp mặc định**; **bản quản trị sửa thắng bản mặc định**.
- **Khối trang là ô chọn cố định** — thêm KHỐI mới cần lập trình, không tự thêm được.
- Xoá một phương pháp thì nút nào đang dùng nó **rơi về phương pháp kế hoặc mặc định**.
- Có hộp xác nhận khi rời mà chưa lưu bản sửa.

**Acceptance Criteria:**
- Cho tab phương pháp, khi mở thì thấy danh sách (có phương pháp mặc định) và chi tiết khi chọn.
- Cho phương pháp mặc định, khi «Nhân bản thành phương pháp mới» thì tạo bản sao tên «… (bản sao)» sửa được.
- Cho bản đã sửa, khi «Xoá bản sửa, về bản gốc» thì quay về nội dung mặc định.
- Cho sửa chưa lưu, khi chọn phương pháp khác thì hỏi có bỏ không.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-26-01 | Mở tab **Phương pháp học** | — | Hiện danh sách phương pháp, nhãn nguồn từng phương pháp | ☐ Đạt ☐ Không đạt | |
| TC-26-02 | Chọn một phương pháp | — | Hiện chi tiết: ý đồ, khối trang, điểm kiểm, cách chấm, luật chuyển bước | ☐ Đạt ☐ Không đạt | |
| TC-26-03 | «Nhân bản thành phương pháp mới» | — | Tạo bản sao «… (bản sao)» ở dạng sửa | ☐ Đạt ☐ Không đạt | |
| TC-26-04 | Sửa bản sao và lưu | Đổi «Ý đồ sư phạm» | Lưu được; nhãn «admin tạo» | ☐ Đạt ☐ Không đạt | |
| TC-26-05 | Sửa phương pháp mặc định và lưu | Đổi một chữ | Nhãn chuyển «đã sửa»; có nút «Xoá bản sửa, về bản gốc» | ☐ Đạt ☐ Không đạt | Hoàn lại sau khi test |
| TC-26-06 | «Xoá bản sửa, về bản gốc» | — | Nội dung quay về mặc định | ☐ Đạt ☐ Không đạt | |
| TC-26-07 | Xoá phương pháp do mình tạo | — | Có xác nhận; phương pháp biến khỏi danh sách | ☐ Đạt ☐ Không đạt | |
| TC-26-08 | Sửa chưa lưu rồi chọn phương pháp khác | — | Hỏi có bỏ thay đổi không | ☐ Đạt ☐ Không đạt | |

---

### MH-27 — Quản trị: Tiến độ học viên

**Mục đích:** Xem từng học viên học tới đâu ở từng khoá, điểm buổi gần nhất, năng lực/ôn tập.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Học viên → Tiến độ học viên**.

**Các thành phần trên màn hình:** Ô lọc «Lọc theo học viên, sản phẩm, nhãn…»; số kết quả; nút «Làm mới»; bảng: học viên, sản phẩm, vị trí («nút thứ N»), nhãn «đã xong» / «Học thử», **Điểm buổi** (đạt/chưa đạt), **Năng lực · ôn tập** (nút đạt, «chờ ôn», «hay mắc…»), **Lượt gần nhất**, **Lúc**. Trống: «Chưa có học viên nào học.»

**Luồng thao tác:** Mở tab → lọc theo tên/khoá → đọc → «Làm mới» để cập nhật.

**Quy tắc nghiệp vụ:**
- Số liệu lấy từ buổi học **thật**; học thử của giáo viên được gắn nhãn «Học thử» và **không tính vào số đo**.
- Tiến độ **ghim bản** giáo trình học viên đang học.
- Dữ liệu cùng nguồn với `/hoc`, trang giáo viên và trang tiến độ trong chat.

**Acceptance Criteria:**
- Cho học viên vừa học, khi «Làm mới» thì thấy dòng tiến độ đúng khoá và vị trí.
- Cho ô lọc, khi gõ tên học viên thì chỉ còn dòng của người đó.
- Cho buổi học thử của giáo viên, khi xem thì có nhãn «Học thử».

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-27-01 | Mở tab **Tiến độ học viên** | — | Bảng tiến độ hoặc «Chưa có học viên nào học.» | ☐ Đạt ☐ Không đạt | |
| TC-27-02 | Học thêm vài câu ở `/hoc` rồi «Làm mới» | Học viên thử | Dòng của học viên cập nhật vị trí | ☐ Đạt ☐ Không đạt | |
| TC-27-03 | Gõ tên học viên vào ô lọc | Tên học viên thử | Chỉ còn dòng của người đó; hiện «số dòng/ tổng» | ☐ Đạt ☐ Không đạt | |
| TC-27-04 | Xem cột «Điểm buổi» sau buổi có chấm điểm | — | Hiện đạt/chưa đạt khớp với bảng điểm học viên đã thấy (MH-04) | ☐ Đạt ☐ Không đạt | |
| TC-27-05 | Xem cột «Năng lực · ôn tập» sau khi nói sai vài câu | — | Có «chờ ôn» / «hay mắc …» | ☐ Đạt ☐ Không đạt | |
| TC-27-06 | Giáo viên học thử một khoá nháp (MH-19) | — | Dòng của học thử có nhãn «Học thử» (không lẫn) | ☐ Đạt ☐ Không đạt | |

---

### MH-28 — Quản trị: Quyền truy cập (học viên, mã, link, siết quyền)

**Mục đích:** Tạo học viên, cấp **mã học viên** và link riêng, cấp/thu hồi quyền vào từng khoá, bật/tắt cưỡng chế quyền.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Học viên → Quyền truy cập**.

**Các thành phần trên màn hình:**
- **Cưỡng chế phạm vi truy cập:** công tắc «Siết quyền» (trạng thái «Siết quyền: BẬT» / «Siết quyền: tắt»), với giải thích «Đang SIẾT — học viên chỉ vào được bài đã cấp quyền» / «Đang tắt — ai cũng học được mọi bài đã xuất bản (quyền vẫn ghi, bật lên là có hiệu lực)».
- **Học viên:** ô «Tên», «Ghi chú», nút «Thêm học viên»; sau khi tạo hiện hộp «Mã của <tên>: ABCD-EFGH» + link + nút «Chép link», «Chép mã».
- Bảng học viên: cột **Học viên** (tên, ghi chú, «đã khoá mã», nút «Sửa tên»), **Mã** (mã, nút «Chép link», «Đổi mã»), **Được học** (tóm tắt «Tất cả sản phẩm» / vài khoá / «chưa cấp bài nào»; nút «Chỉnh quyền ▾» mở chip từng khoá và «tất cả», có «· tới <ngày>» / «· hết hạn»), **Tiến độ**, nút «Khoá mã» / «Mở lại».
- Khi tên gần trùng: «Xem người đã có» / «Không, tạo người mới».

**Luồng thao tác:** (1) Điền tên → «Thêm học viên» → «Chép link» gửi học viên. (2) «Chỉnh quyền ▾» → bấm chip khoá để cấp/bỏ. (3) Bật «Siết quyền» khi cần chặn học ngoài quyền. (4) «Đổi mã» khi lộ mã; «Khoá mã» khi tạm dừng.

**Quy tắc nghiệp vụ:**
- Mỗi học viên có **một mã** dùng chung cho trang web `/hoc` và app trong ứng dụng trò chuyện AI; **tên chỉ để hiển thị** (sửa tên không mất tiến độ, quyền, mã).
- **Đổi mã:** mã và link cũ **hết dùng ngay**, kết nối ở ứng dụng trò chuyện phải đăng nhập lại; **tiến độ giữ nguyên**.
- **Khoá mã:** học viên không vào được cho tới khi «Mở lại»; **tiến độ giữ**.
- **Siết quyền tắt (mặc định):** ai có mã cũng học được mọi khoá đã xuất bản. **Bật:** chỉ học khoá đã cấp, **kể cả cắt giữa buổi đang học**; quyền được kiểm ở giao diện, dịch vụ và bộ máy dạy, **không chỉ ẩn ở giao diện**.
- Quyền có thể có **hạn ngày**; hết hạn thì hiện «hết hạn» và không còn hiệu lực.
- Tên gần trùng (bỏ dấu, hoa/thường) sẽ hỏi lại trước khi tạo thêm người mới.
- Quyền cho ID lạ bị từ chối (không tạo quyền mồ côi).

**Acceptance Criteria:**
- Cho tên hợp lệ, khi «Thêm học viên» thì có mã mới, link, và nút chép; học viên xuất hiện trong bảng.
- Cho tên gần trùng người có sẵn, khi thêm thì hỏi «Xem người đã có» / «Không, tạo người mới».
- Cho học viên, khi «Đổi mã» thì mã/link cũ không dùng được, mã mới dùng được, tiến độ còn nguyên.
- Cho «Khoá mã», khi học viên nhập mã ở `/hoc` thì không vào được; «Mở lại» thì vào được.
- Cho «Siết quyền» bật, khi học viên chưa được cấp khoá thì không thấy khoá ở `/hoc` và trong chat.
- Cho «Siết quyền» tắt, khi học viên nhập mã thì thấy mọi khoá đã xuất bản.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-28-01 | Mở tab **Quyền truy cập**; xem công tắc «Siết quyền» | — | Hiện trạng thái hiện tại (BẬT/tắt) kèm giải thích | ☐ Đạt ☐ Không đạt | Ghi lại trạng thái ban đầu để hoàn lại |
| TC-28-02 | Thêm học viên | Tên «Bé Test Khang», ghi chú «thử Sprint 1» | Hiện «Mã của Bé Test Khang: …», link, nút «Chép link», «Chép mã»; có dòng mới ở bảng | ☐ Đạt ☐ Không đạt | |
| TC-28-03 | Bấm «Chép mã» / «Chép link» | — | Báo «Đã chép mã» / «Đã chép link» | ☐ Đạt ☐ Không đạt | |
| TC-28-04 | Thêm tên gần trùng | «Be Test Khang» (không dấu) | Hỏi «Xem người đã có» / «Không, tạo người mới»; chọn «Không…» thì tạo thêm | ☐ Đạt ☐ Không đạt | |
| TC-28-05 | «Sửa tên» học viên | Tên mới | Đổi tên; mã, quyền, tiến độ giữ nguyên | ☐ Đạt ☐ Không đạt | |
| TC-28-06 | «Đổi mã» học viên thử → xác nhận | — | Mã mới; thử mã cũ ở `/hoc` thì không vào được; mã mới vào được; tiến độ còn | ☐ Đạt ☐ Không đạt | Ghi mã mới |
| TC-28-07 | «Khoá mã» → thử `/hoc` bằng mã đó | — | Không vào được; sau «Mở lại» thì vào được | ☐ Đạt ☐ Không đạt | |
| TC-28-08 | Bật «Siết quyền», học viên chưa cấp quyền nào mở `/hoc` | — | Không thấy khoá nào; trong chat cũng không được mở khoá | ☐ Đạt ☐ Không đạt | Hoàn lại trạng thái sau khi test |
| TC-28-09 | «Chỉnh quyền ▾» → cấp một khoá cho học viên (Siết quyền BẬT) | — | `/hoc` của học viên thấy đúng khoá đó; khoá khác không thấy | ☐ Đạt ☐ Không đạt | |
| TC-28-10 | Thu hồi quyền khi học viên đang học | — | Buổi dừng ở lượt kế tiếp, hiện «Buổi học dừng ở đây…» (xem TC-03-22) | ☐ Đạt ☐ Không đạt | |
| TC-28-11 | Cấp «tất cả» sản phẩm | — | Chip «tất cả» sáng; chip từng khoá bị khoá/vô hiệu | ☐ Đạt ☐ Không đạt | |
| TC-28-12 | Tắt «Siết quyền» | — | Học viên thấy mọi khoá đã xuất bản | ☐ Đạt ☐ Không đạt | |
| TC-28-13 | Xem cột «Tiến độ» sau khi học viên học | — | Hiện mã khoá và «x/y» hoặc «xong» | ☐ Đạt ☐ Không đạt | |

---

### MH-29 — Quản trị: Lớp và giáo viên

**Mục đích:** Tạo lớp (có mã lớp, số chỗ, hạn, khoá của lớp, giáo viên phụ trách) và quản lý giáo viên (tạo, quyền, khoá API, khoá/mở).

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Học viên → Lớp và giáo viên**.

**Các thành phần trên màn hình:**
- **Danh sách lớp** («Làm mới»): mỗi lớp có tên, mã lớp, trạng thái (đang mở / đã đóng / hết hạn / đầy), chỗ, hạn, khoá, giáo viên; nút «Sao chép» mã, «Đóng lớp» / «Mở lại», «Ẩn học viên» / xem học viên, số «lượt vào bị từ chối vì hết chỗ».
- **Tạo lớp mới:** «Tên lớp», «Số chỗ», «Hạn dùng mã (tuỳ chọn)», «Khoá của lớp» (chọn một hoặc nhiều, hoặc «Tất cả khoá»), «Giáo viên phụ trách» (tuỳ chọn, nhiều người), nút «Tạo lớp». Ghi chú: học viên tự vào bằng mã lớp + tên ở bước đăng nhập, được cấp quyền các khoá của lớp.
- **Giáo viên:** «Tên giáo viên», «Quyền của giáo viên mới», nút «Tạo giáo viên»; sau khi tạo hiện mã giáo viên; bảng giáo viên (trạng thái hoạt động/đã khoá, «Lớp được giao», «Quyền», nút «Lưu quyền», «Khoá»/«Mở khoá», «Khoá API (Claude Code)» với «Tạo khoá» / «Thu hồi», lệnh nối để chép). Ghi chú «Mã đầy đủ chỉ hiện một lần lúc tạo.»

**Luồng thao tác:** (1) Tạo lớp → sao chép mã lớp gửi học viên (MH-10). (2) Tạo giáo viên → gắn vào lớp → cấp quyền. (3) Cần dừng nhận người mới: «Đóng lớp».

**Quy tắc nghiệp vụ:**
- **Đóng lớp:** mã lớp không nhận người mới; học viên đã vào **vẫn học tiếp**.
- Lớp **đầy chỗ / hết hạn / đóng**: học viên vào bằng mã lớp sẽ bị từ chối với lý do tương ứng (MH-10) và được đếm.
- Học viên vào lớp được cấp quyền **các khoá của lớp**.
- **Quyền giáo viên** cấp theo từng người (xem MH-18). Khoá giáo viên: mọi khoá API và kết nối của người đó **ngừng trong khoảng 1 phút**; mã của họ không đăng nhập `/giao-vien` được nữa.
- Khoá API chỉ hiện một lần; thu hồi thì khoá ngừng ngay; mỗi giáo viên giữ tối đa 5 khoá.
- Giáo viên **không vào được `/admin`**.
- Giáo viên chỉ thấy các lớp được giao (MH-17).

**Acceptance Criteria:**
- Cho thông tin hợp lệ, khi «Tạo lớp» thì lớp xuất hiện với mã lớp để sao chép.
- Cho lớp mới, khi học viên dùng mã lớp ở MH-10 thì vào được và lớp tăng số chỗ đã dùng.
- Cho «Đóng lớp», khi học viên mới dùng mã thì bị từ chối; học viên cũ vẫn học.
- Cho giáo viên mới, khi «Tạo giáo viên» thì có mã giáo viên hiện **một lần**.
- Cho giáo viên được gắn vào lớp, khi đăng nhập `/giao-vien` thì thấy lớp đó (MH-17).
- Cho «Khoá» giáo viên, khi giáo viên đăng nhập thì bị từ chối.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-29-01 | Mở tab **Lớp và giáo viên** | — | Hiện danh sách lớp, form tạo lớp, khung Giáo viên | ☐ Đạt ☐ Không đạt | |
| TC-29-02 | Tạo lớp thử | Tên «Lớp thử Khang», số chỗ `2`, chọn 1 khoá, giáo viên `giaovien` | Lớp mới có mã lớp; nút «Sao chép» chép được mã | ☐ Đạt ☐ Không đạt | Đóng lớp sau khi test |
| TC-29-03 | Dùng mã lớp ở MH-10 để vào lớp | Mã lớp vừa tạo | Vào được; chỗ đã dùng tăng 1 | ☐ Đạt ☐ Không đạt | |
| TC-29-04 | Vào lớp cho tới khi đầy chỗ rồi thử thêm một người | — | Người thêm bị từ chối «Lớp đã đủ chỗ»; quản trị thấy đếm lượt bị từ chối | ☐ Đạt ☐ Không đạt | |
| TC-29-05 | «Đóng lớp» → xác nhận | — | Trạng thái «đã đóng»; người mới dùng mã bị «Lớp đã đóng đăng ký»; người cũ vẫn học | ☐ Đạt ☐ Không đạt | |
| TC-29-06 | «Mở lại» lớp | — | Nhận người mới trở lại | ☐ Đạt ☐ Không đạt | |
| TC-29-07 | Tạo giáo viên | Tên «Cô Thử», chọn quyền | Hiện mã giáo viên một lần; giáo viên xuất hiện trong bảng | ☐ Đạt ☐ Không đạt | |
| TC-29-08 | Gắn giáo viên vào lớp rồi đăng nhập `/giao-vien` bằng giáo viên đó | — | Giáo viên thấy lớp (MH-17) | ☐ Đạt ☐ Không đạt | |
| TC-29-09 | Đổi quyền giáo viên và «Lưu quyền» | Bỏ quyền «Xuất bản» | Quyền lưu; ở MH-18 dấu ✓ đổi theo | ☐ Đạt ☐ Không đạt | |
| TC-29-10 | «Khoá» giáo viên → giáo viên đăng nhập `/giao-vien` | — | Bị từ chối; «Mở khoá» thì vào được | ☐ Đạt ☐ Không đạt | |
| TC-29-11 | Tạo khoá API cho giáo viên | Nhãn «máy test» | Khoá hiện một lần kèm lệnh nối; có nút «Thu hồi» | ☐ Đạt ☐ Không đạt | |
| TC-29-12 | Thu hồi khoá API | — | Khoá biến khỏi danh sách | ☐ Đạt ☐ Không đạt | |
| TC-29-13 | Xem học viên của lớp | — | Hiện danh sách học viên của lớp | ☐ Đạt ☐ Không đạt | |

---

### MH-30 — Quản trị: Tài khoản

**Mục đích:** Tạo và quản lý **tài khoản đăng nhập (tên đăng nhập + mật khẩu)** cho học viên và giáo viên, dùng ở màn đăng nhập app AiiRob (MH-09).

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Học viên → Tài khoản**.

**Các thành phần trên màn hình:**
- **Tạo tài khoản:** «Tên đăng nhập» (placeholder `be.an`), «Tên hiển thị» («Bé An»), «Mật khẩu (từ 6 ký tự)» (nút hiện/ẩn, thanh đo độ mạnh), «Vai» (Học viên / Giáo viên), «Quyền của giáo viên» (khi vai Giáo viên), «Gắn với người có sẵn (tuỳ chọn)», nút «Tạo tài khoản».
- **Danh sách tài khoản** («Làm mới»): bảng **Tên đăng nhập · Tên hiển thị · Vai · Quyền · Trạng thái · Tạo lúc**; nút «Đặt lại mật khẩu», «Khoá» / «Mở khoá».

**Luồng thao tác:** (1) Điền thông tin → «Tạo tài khoản». (2) Gửi tên đăng nhập và mật khẩu riêng cho người dùng. (3) Quên mật khẩu: «Đặt lại mật khẩu». (4) Dừng người dùng: «Khoá».

**Quy tắc nghiệp vụ:**
- Tên đăng nhập **3–32 ký tự**: chữ thường không dấu, số, và `.` `_` `-`; mật khẩu **từ 6 ký tự**; cần tên hiển thị.
- «Gắn với người có sẵn»: để trống thì **tạo người mới**; nhập ID học viên hoặc mã giáo viên có sẵn để tài khoản **giữ nguyên tiến độ và quyền** của người đó.
- Mật khẩu **được lưu dạng đã mã hoá**, hệ thống **không bao giờ hiển thị lại**.
- **Đặt lại mật khẩu** hoặc **Khoá**: mọi kết nối cũ của tài khoản phải đăng nhập lại (hết hiệu lực trong ~1 phút); người bị khoá không đăng nhập được cho tới khi «Mở khoá».
- Sai mật khẩu quá 5 lần/15 phút bị khoá tạm theo địa chỉ mạng và theo tên đăng nhập (MH-09).

**Acceptance Criteria:**
- Cho thông tin hợp lệ, khi «Tạo tài khoản» thì tài khoản xuất hiện trong danh sách và đăng nhập được ở MH-09.
- Cho mật khẩu dưới 6 ký tự, khi tạo thì báo «Mật khẩu phải từ 6 ký tự.»
- Cho tên đăng nhập sai định dạng, khi tạo thì báo lỗi.
- Cho «Đặt lại mật khẩu», khi đổi thì mật khẩu cũ không đăng nhập được, mật khẩu mới được.
- Cho «Khoá», khi người đó đăng nhập thì hiện «Tài khoản đang bị khoá.»

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-30-01 | Mở tab **Tài khoản** | — | Có form tạo và danh sách (có `hocvien`, `giaovien`) | ☐ Đạt ☐ Không đạt | |
| TC-30-02 | Tạo tài khoản học viên | `khang.test` / «Khang Test» / `khang123` / Học viên | Tài khoản hiện trong danh sách | ☐ Đạt ☐ Không đạt | Khoá sau khi test |
| TC-30-03 | Đăng nhập thử tài khoản vừa tạo ở MH-09 | `khang.test` / `khang123` | Đăng nhập được với vai học viên | ☐ Đạt ☐ Không đạt | |
| TC-30-04 | Tạo với mật khẩu ngắn | `12345` | «Mật khẩu phải từ 6 ký tự.» | ☐ Đạt ☐ Không đạt | |
| TC-30-05 | Tạo với tên đăng nhập sai định dạng | `Khang Test!` | Báo lỗi định dạng tên đăng nhập | ☐ Đạt ☐ Không đạt | |
| TC-30-06 | Tạo với tên đăng nhập đã có | `hocvien` | Báo trùng, không đè tài khoản cũ | ☐ Đạt ☐ Không đạt | |
| TC-30-07 | Tạo tài khoản giáo viên; chọn quyền | `khang.gv` + quyền Soạn | Hiện khung «Quyền của giáo viên»; tạo được | ☐ Đạt ☐ Không đạt | Khoá sau khi test |
| TC-30-08 | Gắn tài khoản với người có sẵn | Nhập ID học viên có sẵn | Tài khoản giữ tiến độ và quyền của người đó | ☐ Đạt ☐ Không đạt | ⚠ cần ID học viên có sẵn |
| TC-30-09 | «Đặt lại mật khẩu» | Mật khẩu mới `khang456` | Mật khẩu cũ không còn đăng nhập được, mật khẩu mới được | ☐ Đạt ☐ Không đạt | |
| TC-30-10 | «Khoá» tài khoản rồi đăng nhập | — | «Tài khoản đang bị khoá.»; «Mở khoá» thì vào được | ☐ Đạt ☐ Không đạt | |
| TC-30-11 | Nhìn danh sách có hiện mật khẩu không | — | Không hiện mật khẩu hay bản mã hoá ở bất kỳ đâu | ☐ Đạt ☐ Không đạt | |

---

### MH-31 — Quản trị: Sức khoẻ bài học và hàng chờ chấm oan

**Mục đích:** Cho quản trị biết **nút (câu) nào của bài khó/hỏng** để sửa, và **câu nào học viên nói đúng mà bị chấm sai** («chấm oan») để duyệt.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Vận hành → Sức khoẻ bài học**, hoặc nút «Số đo» ở MH-23. Hai tab con: **Sức khoẻ từng nút** và **Hàng chờ chấm oan**.

**Các thành phần trên màn hình:**
- Ô chọn sản phẩm; «Số đo gom từ tiến độ học viên thật, theo từng bản đã xuất bản.»; chọn bản (bản hiện hành).
- **Sức khoẻ từng nút:** bảng theo nút: **Phân bố nhãn** (đúng/sai/lạc đề/đổi câu/nghe lại/khác), **Trúng sinh sẵn**, **Ôn bù**, **Trung vị** thời gian phản hồi, nút «Sửa nút»; ghi «nút cần xem»; «chưa đủ dữ liệu để kết luận» khi ít lượt.
- **Hàng chờ chấm oan** (có số đếm): mỗi câu nêu «Câu mục tiêu», «Học viên nói», «bị chấm …», «Vì sao vào đây», số học viên; nút **«Chấp nhận câu này»** (thêm đúng câu đó vào cách nói khác vẫn đúng của đúng nút đó) và **«Sai thật»** (bỏ qua). Trống: «Không có câu nào chờ chấm lại».

**Luồng thao tác:** Chọn sản phẩm → xem nút cần xem → «Sửa nút» để nhảy sang sửa. Ở tab chấm oan: đọc từng câu → «Chấp nhận câu này» nếu thật sự đúng, hoặc «Sai thật».

**Quy tắc nghiệp vụ:**
- Số đo chỉ lấy buổi **thật** (không tính học thử).
- «Chấp nhận» chỉ thêm câu vào **đúng một nút**, không nới prompt cho cả bài; qua cổng kiểm như mọi lần sửa.
- Không đủ lượt thì ghi «chưa đủ dữ liệu», không kết luận vội.
- Số đo tính theo **bản** giáo trình đã xuất bản.

**Acceptance Criteria:**
- Cho sản phẩm có học viên học, khi chọn thì có bảng số đo từng nút.
- Cho nút ít lượt, khi xem thì báo «chưa đủ dữ liệu».
- Cho câu chờ chấm lại, khi «Chấp nhận câu này» thì câu đó được thêm vào nút và biến khỏi hàng chờ.
- Cho «Sai thật», khi bấm thì câu bị bỏ qua và biến khỏi hàng chờ.
- Cho nút «Sửa nút», khi bấm thì nhảy tới đúng nút ở MH-23.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-31-01 | Mở tab **Sức khoẻ bài học**; chọn một sản phẩm đã có học viên học | — | Bảng sức khoẻ từng nút, có phân bố nhãn, trúng sinh sẵn, trung vị | ☐ Đạt ☐ Không đạt | |
| TC-31-02 | Sản phẩm chưa ai học | — | Hiện thông báo «Khi có học viên học, số đo từng nút sẽ hiện ở đây» | ☐ Đạt ☐ Không đạt | |
| TC-31-03 | Nút ít lượt | — | Ghi «chưa đủ dữ liệu» | ☐ Đạt ☐ Không đạt | |
| TC-31-04 | Bấm «Sửa nút» ở một nút | — | Nhảy tới đúng nút trong tab Nội dung | ☐ Đạt ☐ Không đạt | |
| TC-31-05 | Chuyển sang tab «Hàng chờ chấm oan» | — | Hiện danh sách câu chờ hoặc «Không có câu nào chờ chấm lại» | ☐ Đạt ☐ Không đạt | |
| TC-31-06 | Tạo tình huống oan: ở `/hoc` nói một cách đúng nghĩa nhưng khác câu mẫu, bị chấm sai | Câu tương đương | Sau đó câu xuất hiện trong hàng chờ với «Câu mục tiêu» và «Học viên nói» | ☐ Đạt ☐ Không đạt | ⚠ có thể không tạo được ngay; ghi nhận |
| TC-31-07 | «Chấp nhận câu này» | — | Câu thêm vào «Cách nói khác vẫn đúng» của đúng nút (kiểm ở MH-23); biến khỏi hàng chờ | ☐ Đạt ☐ Không đạt | |
| TC-31-08 | «Sai thật» | — | Câu bị bỏ qua, biến khỏi hàng chờ | ☐ Đạt ☐ Không đạt | |
| TC-31-09 | Chọn bản khác của sản phẩm | — | Số đo đổi theo bản | ☐ Đạt ☐ Không đạt | |

---

### MH-32 — Quản trị: Duyệt trang

**Mục đích:** Xem lại các **trang học** giáo viên AI đã dựng cho học viên (khoá kiến thức) và những trang **học viên bấm «Báo nội dung sai»**.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Vận hành → Duyệt trang**. Hai tab con: **Trang gần đây** và **Bị học viên báo sai**.

**Các thành phần trên màn hình:** Ghi chú «Mọi trang qua cổng kiểm đều được lưu. Cổng kiểm không đọc được từng câu giải thích có trung thành với kiến thức gốc — phải đọc mẫu.»; «Làm mới»; bảng **Lúc · Khoá · nút · Học viên · Phương pháp · Ngôn ngữ**; «Chi tiết trang» (mã trang, các khối đã gửi, khối cảnh báo của cổng kiểm; khung xem lại **dựng theo bản kịch bản học viên được ghim**; «Trang học viên đã thấy»); tab báo sai có «Số lần báo», «Cả trang» hoặc khối cụ thể, nhãn «chưa xử lý» / «đã xử lý», nút «Đánh dấu đã xử lý». Trống: «Chưa có trang nào», «Không có trang nào bị báo sai».

**Luồng thao tác:** (1) Mở «Trang gần đây» → bấm một trang xem chi tiết. (2) Mở «Bị học viên báo sai» → đọc lý do → «Đánh dấu đã xử lý».

**Quy tắc nghiệp vụ:**
- Kho giữ tối đa **200 trang gần nhất**, mới nhất ở trên.
- Trang chỉ lưu khi **đã qua cổng kiểm**.
- Khung xem lại chỉ để xem, **không** chạy được thao tác thật.
- Báo sai có số đếm trên thanh bên.
- Không dựng lại được trang nếu khoá/nút đã đổi (có thông báo).

**Acceptance Criteria:**
- Cho học viên vừa học khoá kiến thức, khi mở «Trang gần đây» thì thấy trang mới nhất ở trên cùng.
- Cho trang bị báo sai, khi mở «Bị học viên báo sai» thì có dòng kèm lý do, số lần báo, trạng thái «chưa xử lý».
- Cho «Đánh dấu đã xử lý», khi bấm thì dòng chuyển «đã xử lý» và số đếm đỏ giảm.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-32-01 | Mở tab **Duyệt trang** | — | Hiện «Trang gần đây» (hoặc «Chưa có trang nào») | ☐ Đạt ☐ Không đạt | |
| TC-32-02 | Học một phần khoá kiến thức (MH-14) rồi «Làm mới» | — | Trang mới nhất ở trên cùng | ☐ Đạt ☐ Không đạt | ⚠ cần khoá kiến thức |
| TC-32-03 | Bấm một trang xem «Chi tiết trang» | — | Hiện mã trang, khoá, nút, học viên, phương pháp, ngôn ngữ, các khối | ☐ Đạt ☐ Không đạt | |
| TC-32-04 | Xem khung «Trang học viên đã thấy» | — | Dựng lại trang giống học viên thấy; có thông báo nếu không dựng được | ☐ Đạt ☐ Không đạt | |
| TC-32-05 | Học viên báo sai một trang (MH-14, TC-14-13) | — | Tab «Bị học viên báo sai» có dòng mới, «chưa xử lý», số đếm đỏ ở thanh bên | ☐ Đạt ☐ Không đạt | |
| TC-32-06 | «Đánh dấu đã xử lý» | — | Chuyển «đã xử lý»; số đếm giảm | ☐ Đạt ☐ Không đạt | |
| TC-32-07 | Không có báo sai nào | — | Hiện «Không có trang nào bị báo sai» | ☐ Đạt ☐ Không đạt | |

---

### MH-33 — Quản trị: Cảnh báo

**Mục đích:** Hệ thống tự phát hiện vấn đề từ dữ liệu buổi học và đưa vào **hàng đợi cảnh báo** để quản trị xử lý; đặt **ngưỡng** kích hoạt.

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Vận hành → Cảnh báo**.

**Các thành phần trên màn hình:**
- Mục gập **Ngưỡng kích hoạt** («ba loại cảnh báo tự phát hiện từ dữ liệu buổi học»): «Tỷ lệ lạc đề tối đa (từ 0,01 đến 1)» (ví dụ 0,3), «Số lần sai liền ở một nút (lần)» (2–20), «Độ trễ tối đa một lượt (mili giây)» (500–60000); nút «Lưu ngưỡng». Ô để trống = giữ mặc định.
- **Hàng đợi cảnh báo:** lọc «Mọi mức độ / Nghiêm trọng / Cao / Trung bình / Thấp» và «Mọi trạng thái / Mới / Đã xử lý»; «Làm mới»; bảng **Cảnh báo · Mức · Lúc · Trạng thái · Xử lý** với «Đánh dấu đã xử lý». Trống: «Chưa có cảnh báo nào».

**Các loại cảnh báo hiện có:** «Học viên lạc đề» (vượt tỷ lệ), «Sai liên tiếp ở một nút», «Phản hồi chậm», «Buổi học sai cấu trúc» (không qua S7), «Ôn bù chạm trần» (đã chèn hết lượt ôn mà học viên chưa vững), «Kết quả xếp loại cần rà soát».

**Luồng thao tác:** Chỉnh ngưỡng → «Lưu ngưỡng». Xem hàng đợi → lọc → «Đánh dấu đã xử lý».

**Quy tắc nghiệp vụ:**
- Chỉ phát hiện những loại mà dữ liệu **đã có sẵn**.
- Mỗi buổi chỉ báo **«lạc đề» một lần** (không làm ngập hàng đợi) và chỉ khi buổi có từ 4 lượt trở lên.
- Giá trị ngưỡng ngoài khoảng cho phép bị từ chối, báo lỗi rõ.

**Acceptance Criteria:**
- Cho ngưỡng hợp lệ, khi «Lưu ngưỡng» thì lưu được và áp dụng cho các buổi sau.
- Cho ngưỡng ngoài khoảng (ví dụ lạc đề 5), khi lưu thì báo lỗi.
- Cho học viên sai liên tiếp quá ngưỡng, khi học xong thì có cảnh báo «Sai liên tiếp ở một nút».
- Cho «Đánh dấu đã xử lý», khi bấm thì cảnh báo chuyển «Đã xử lý».

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-33-01 | Mở tab **Cảnh báo** | — | Có mục «Ngưỡng kích hoạt» và «Hàng đợi cảnh báo» | ☐ Đạt ☐ Không đạt | |
| TC-33-02 | Đặt ngưỡng hợp lệ | Lạc đề `0,3`; sai liền `3`; độ trễ `4000` → «Lưu ngưỡng» | Lưu được | ☐ Đạt ☐ Không đạt | Ghi lại ngưỡng cũ để hoàn lại |
| TC-33-03 | Đặt ngưỡng ngoài khoảng | Lạc đề `5` | Báo lỗi khoảng cho phép, không lưu | ☐ Đạt ☐ Không đạt | |
| TC-33-04 | Đặt «Số lần sai liền» = 2; ở `/hoc` cố ý nói sai 2 lần liền ở một câu | — | Hàng đợi có «Sai liên tiếp ở một nút» (học viên, khoá, nút) | ☐ Đạt ☐ Không đạt | |
| TC-33-05 | Ở `/hoc` nói lạc đề nhiều (trên 30% trong một buổi ≥ 4 lượt) | — | Có «Học viên lạc đề», chỉ **một** lần cho buổi đó | ☐ Đạt ☐ Không đạt | |
| TC-33-06 | Lọc theo «Mới» / «Đã xử lý», theo mức độ | — | Danh sách đổi đúng bộ lọc | ☐ Đạt ☐ Không đạt | |
| TC-33-07 | «Đánh dấu đã xử lý» | — | Chuyển «Đã xử lý» | ☐ Đạt ☐ Không đạt | |
| TC-33-08 | Chưa có cảnh báo nào | — | Hiện «Chưa có cảnh báo nào» | ☐ Đạt ☐ Không đạt | |

---

### MH-34 — Quản trị: Cài đặt

**Mục đích:** Chỉ định **máy chủ** mà trang quản trị nối tới (dùng khi trang được phát như trang tĩnh ở nơi khác).

**Ai dùng:** Quản trị viên.

**Đường dẫn:** `/admin` → **Vận hành → Cài đặt**.

**Các thành phần trên màn hình:** Thẻ «Máy chủ»; ô «Địa chỉ máy chủ»; nút «Lưu và nối lại»; nút «Dùng mặc định»; dòng «Đang nối tới …» (địa chỉ hiện tại); gợi ý đặt nhanh bằng `?server=…` trên địa chỉ.

**Luồng thao tác:** Thường **không cần đổi** trên production. «Dùng mặc định» đưa về chính trang này.

**Quy tắc nghiệp vụ:** Địa chỉ được nhớ trong trình duyệt này; địa chỉ không hợp lệ bị từ chối; «Dùng mặc định» quay về chính máy chủ đang phục vụ trang.

**Acceptance Criteria:**
- Cho mở tab, khi xem thì thấy địa chỉ máy chủ hiện tại chính xác.
- Cho địa chỉ không hợp lệ, khi lưu thì báo lỗi và giữ địa chỉ cũ.
- Cho «Dùng mặc định», khi bấm thì quay về địa chỉ mặc định và trang vẫn hoạt động.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-34-01 | Mở tab **Cài đặt** | — | Thấy «Máy chủ», ô địa chỉ, «Đang nối tới …» đúng với `aiirob.aiilab.vn` | ☐ Đạt ☐ Không đạt | |
| TC-34-02 | Nhập địa chỉ không hợp lệ rồi «Lưu và nối lại» | `abc` | Báo lỗi; vẫn giữ địa chỉ cũ | ☐ Đạt ☐ Không đạt | |
| TC-34-03 | Bấm «Dùng mặc định» | — | Về địa chỉ mặc định; các tab khác vẫn tải được dữ liệu | ☐ Đạt ☐ Không đạt | |

---

### MH-35 — Quyền riêng tư

**Mục đích:** Cho người dùng biết hệ thống lưu gì, không lưu gì, lưu ở đâu, ai xem được và quyền của họ.

**Ai dùng:** Mọi người (phụ huynh, học viên, giáo viên).

**Đường dẫn:** `https://aiirob.aiilab.vn/quyen-rieng-tu`

**Các thành phần trên màn hình** (trang chữ, không cần JavaScript): «Quyền riêng tư của AiiRob» (áp dụng cho trang học, trang quản trị, app giáo viên AI trong các ứng dụng trò chuyện AI, do AiiLab vận hành); mục **Chúng tôi lưu gì** (tên hiển thị và mã học viên; tiến độ học và câu trả lời điểm kiểm; trang học và nội dung báo sai; ngôn ngữ hay học; âm thanh gửi tới dịch vụ nhận dạng giọng nói, không lưu); **Chúng tôi không lưu gì** (nội dung cuộc trò chuyện với giáo viên AI; thông tin sức khoẻ, tài chính cá nhân); **Lưu ở đâu, ai xem được**; **Quyền của bạn** (xem, sửa tên, đổi mã, xoá tiến độ); **Liên hệ** (AiiLab, aiilab.vn).

**Luồng thao tác:** Mở từ chân trang MH-01 hoặc MH-09; đọc.

**Quy tắc nghiệp vụ:**
- Trang phải **mô tả đúng điều mã đang làm** (dữ liệu nào, lưu ở đâu, ai xem).
- Giáo viên chỉ xem được tên, tiến độ và báo lỗi của lớp mình, **không** có mã học viên.
- Không được nhắc tên nhãn hàng ứng dụng trò chuyện cụ thể.
- **⚠ cần xác nhận:** trang hiện ghi «Chúng tôi không hỏi email, số điện thoại hay mật khẩu», nhưng từ ngày 01/10 AiiRob **có tài khoản tên đăng nhập + mật khẩu** (MH-09, MH-30). Cần cập nhật câu chữ cho khớp (mật khẩu được lưu dạng đã mã hoá).

**Acceptance Criteria:**
- Cho trang, khi mở thì đọc được đủ các mục lưu gì/không lưu gì/ở đâu/quyền của bạn, không cần đăng nhập.
- Cho toàn trang, khi tìm tên nhãn hàng thì không có.
- Cho nội dung, khi đối chiếu với thực tế thì khớp (đặc biệt phần mật khẩu — xem ⚠).

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-35-01 | Mở trang quyền riêng tư | `/quyen-rieng-tu` | Hiện đủ mục: lưu gì, không lưu gì, lưu ở đâu, quyền của bạn, liên hệ | ☐ Đạt ☐ Không đạt | |
| TC-35-02 | Tìm tên nhãn hàng ứng dụng trò chuyện cụ thể | — | Không có; chỉ "ứng dụng trò chuyện AI" | ☐ Đạt ☐ Không đạt | |
| TC-35-03 | Đọc câu về email/số điện thoại/mật khẩu | — | Ghi nhận câu chữ; so với thực tế có tài khoản mật khẩu | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận câu chữ về mật khẩu |
| TC-35-04 | Đọc mục «Lưu ở đâu, ai xem được» | — | Nêu rõ ai xem được (quản trị; giáo viên lớp: tên, tiến độ, báo lỗi) | ☐ Đạt ☐ Không đạt | |
| TC-35-05 | Mở trên điện thoại | ~375 px | Chữ đọc được, không tràn ngang | ☐ Đạt ☐ Không đạt | |

---

### MH-36 — Điều khoản sử dụng

**Mục đích:** Nêu rõ AiiRob là gì, nội dung chỉ để học, trách nhiệm giữ mã, sử dụng hợp lý.

**Ai dùng:** Mọi người.

**Đường dẫn:** `https://aiirob.aiilab.vn/dieu-khoan`

**Các thành phần trên màn hình:** «Điều khoản sử dụng AiiRob» (do AiiLab vận hành); **AiiRob là gì**; **Nội dung chỉ để học** (khoá y tế không phải chẩn đoán, có triệu chứng nặng gọi cấp cứu 115; khoá tài chính không phải lời khuyên đầu tư riêng; lời giảng do AI viết có thể sai, báo bằng «Báo nội dung sai»); **Mã học viên** (mã của riêng bạn, đừng chia sẻ, mất thì nhờ đổi mã); **Sử dụng hợp lý** (không dò mã người khác, không làm quá tải; mã vi phạm có thể bị khoá); **Liên hệ**.

**Luồng thao tác:** Mở từ chân trang; đọc.

**Quy tắc nghiệp vụ:**
- Phải nhắc rõ nội dung y tế/tài chính chỉ để học.
- Nhắc giữ kín mã học viên.
- Không nhắc nhãn hàng ứng dụng trò chuyện cụ thể.
- **⚠ cần xác nhận:** trang chưa nói gì về **tài khoản + mật khẩu** (chỉ nói về mã); cần xem có bổ sung không.

**Acceptance Criteria:**
- Cho trang, khi mở thì đọc được đủ các mục trên, không cần đăng nhập.
- Cho khoá y tế, khi đọc thì có dòng gọi cấp cứu 115 cho triệu chứng nặng.
- Cho toàn trang, khi tìm tên nhãn hàng thì không có.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-36-01 | Mở trang điều khoản | `/dieu-khoan` | Hiện đủ các mục AiiRob là gì / nội dung chỉ để học / mã học viên / sử dụng hợp lý / liên hệ | ☐ Đạt ☐ Không đạt | |
| TC-36-02 | Đọc mục khoá y tế | — | Có «không phải chẩn đoán»; triệu chứng nặng gọi 115 | ☐ Đạt ☐ Không đạt | |
| TC-36-03 | Đọc mục khoá tài chính | — | Có «không phải lời khuyên đầu tư dành riêng cho bạn» | ☐ Đạt ☐ Không đạt | |
| TC-36-04 | Tìm tên nhãn hàng ứng dụng trò chuyện cụ thể | — | Không có | ☐ Đạt ☐ Không đạt | |
| TC-36-05 | Đọc mục «Mã học viên» | — | Dặn không chia sẻ mã; mất mã thì nhờ đổi | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận phần tài khoản + mật khẩu có cần thêm |
| TC-36-06 | Mở trên điện thoại | ~375 px | Chữ đọc được | ☐ Đạt ☐ Không đạt | |

---

## 6. Kiểm thử khoá «Tiếng Anh B1–B2 cho người đi làm» (MH-37)

### 6.1. Giới thiệu khoá

**Mục đích:** Kiểm tra khoá luyện nói cho **người đi làm** học theo đúng **khuôn buổi 8 giai đoạn** từ S1 đến S8, kết thúc buổi có **điểm theo tiêu chí và nhận xét AI**.

**Khoá gồm 3 sản phẩm, mỗi sản phẩm là một buổi học soạn sẵn đủ S1–S8 (14 câu mỗi buổi):**

| Sản phẩm | Mã khoá | Tên đầy đủ |
|---|---|---|
| Buổi 1 | `EN-W-B1B2` | Tiếng Anh B1–B2 cho người đi làm — Buổi 1: Building Rapport & Professional Introductions |
| Buổi 2 | `EN-W-B1B2-02` | Tiếng Anh B1–B2 cho người đi làm — Buổi 2: Asking Clarifying Questions |
| Buổi 3 | `EN-W-B1B2-03` | Tiếng Anh B1–B2 cho người đi làm — Buổi 3: Active Listening & Confirming Understanding |

**Ai dùng:** Học viên là người đi làm.

**Đường dẫn:** `https://aiirob.aiilab.vn/hoc` (nhập mã học viên, chọn từng khoá ở «Chọn bài nào!»). Cần học viên đã được cấp quyền 3 khoá này (xem MH-28). **⚠ cần xác nhận khi kiểm thử:** 3 khoá đã được xuất bản và cấp quyền cho học viên thử.

**Khoá soạn sẵn khác khoá phẳng thế nào:** giáo trình đã khai giai đoạn thì **được coi là một buổi trọn vẹn** và **giữ nguyên các câu đã soạn** (không bị chia thành nhiều buổi, không bị chèn thêm câu tổng hợp). Vì vậy **S3 (ôn tập giãn cách) luôn chạy ở khoá này vì nó là nội dung thật đã soạn sẵn**, kể cả buổi đầu. Hết buổi 14 câu là hết sản phẩm đó và sản phẩm được đánh dấu hoàn thành (nếu qua S7).

### 6.2. Khuôn buổi học 8 giai đoạn

| GĐ | Tên | Mô tả ngắn | Ghi chú nghiệp vụ |
|---|---|---|---|
| S1 | Chào và xác nhận | Giáo viên AI chào, học viên xác nhận sẵn sàng bằng một câu tiếng Anh | Mở buổi |
| S2 | Khởi động, gợi nhớ | Gợi lại kiến thức đã học để bắt nhịp | |
| S3 | Ôn tập giãn cách | Ôn lại câu đã học theo lịch giãn cách | **Khoá soạn sẵn: luôn chạy.** Khoá phẳng thông thường: chỉ có khi có câu đến hạn ôn, buổi đầu thì không |
| S4 | Giới thiệu chủ đề mới | Giới thiệu nội dung/từ mẫu của chủ đề hôm nay | Với khoá phẳng: đọc từ mẫu rồi **yêu cầu đọc lại** |
| S5 | Luyện tập có hướng dẫn | Luyện các câu của chủ đề, có bot dẫn dắt, chấm từng câu | Phần lớn thời lượng của buổi |
| S6 | Giao tiếp tự do | Tình huống mở hơn, gần ngoài đời, **vẫn có câu mẫu** gợi ý | Hệ thống vẫn chấm theo câu mẫu (xem ⚠ ở Mục 7) |
| S7 | Kiểm tra nắm bài | Kiểm lại những gì vừa học | **BẮT BUỘC.** Buổi không qua S7 thì **không tính hoàn thành** |
| S8 | Tổng kết và xem trước | Tổng kết buổi, hẹn buổi sau, xem trước | Kết buổi: **điểm theo tiêu chí + nhận xét AI** |

**Quy tắc điều phối (rất quan trọng khi kiểm thử):**
1. **Thứ tự bắt buộc S1 → S8**, bot **không tự quyết nhảy giai đoạn**: hệ thống quyết.
2. **S7 không bao giờ bị bỏ.** Khi buổi quá dài (quá ngân sách 14 lượt), hệ thống **cắt S3 và S6** để chừa chỗ cho S7; **không cắt S7**.
3. **Buổi không đi qua S7 là không hợp lệ**: không đánh dấu hoàn thành, có cảnh báo «Buổi học sai cấu trúc» cho quản trị (MH-33), và học viên thấy «Buổi học này chưa được tính» (MH-04).
4. Màn hình học hiển thị nhãn dạng «Buổi x/y · S4 — …». **⚠ cần xác nhận khi kiểm thử:** tên hiển thị trên nhãn dùng tên chung của khuôn (ví dụ S4 «Giới thiệu từ mới», S7 «Ôn lại chủ đề») có thể khác chữ ở bảng trên («Giới thiệu chủ đề mới», «Kiểm tra nắm bài»); ghi lại chữ thật vào Ghi chú.
5. Học viên cũng có thể xem nhãn giai đoạn từng nút ở quản trị: `/admin` → Nội dung → mở khoá → mỗi nút có nhãn S1…S8 (MH-23).

### 6.3. Điểm theo tiêu chí và nhận xét AI cuối buổi

Cuối buổi (sau S8) hệ thống chấm **cả buổi** và hiện bảng như MH-04:
- **Điểm tổng /100** và **đạt / chưa đạt**; nếu khoá không khai tiêu chí riêng thì dùng bộ mặc định **Nói đúng mẫu 40% · Tự lực 30% · Mức độ tham gia 30%**, ngưỡng đạt 60. **⚠ cần xác nhận:** khoá B1–B2 dùng bộ tiêu chí mặc định hay tiêu chí riêng (tên, trọng số, ngưỡng).
- Mỗi tiêu chí có **điểm 0–100** và **dẫn chứng trích nguyên văn** lời học viên (hoặc nêu số lần).
- **Nhận xét AI:** 1–2 câu tiếng Việt, **khen cụ thể**, hiện đang viết với giọng **«cho phụ huynh»** — **⚠ cần xác nhận** có đổi giọng cho người đi làm không.
- Dòng **«Cần luyện thêm:»** liệt kê điểm cần luyện.
- Điểm được lưu và hiện ở «Hành trình của tôi» (MH-05) và ở quản trị (MH-27).

### 6.4. Lưu ý riêng khi kiểm thử khoá này

- **Cần micro tốt** hoặc dùng ô gõ trong «Cho người lớn» (MH-03). Nên làm **một lượt nói thật** và **một lượt gõ** để so.
- **Giao diện `/hoc` hiện dùng giọng cô–con cố định** (ví dụ thẻ «Con nói:», «Con thử lại nhé!», «Cô đang nghe con…»). Với khoá người đi làm, **ghi lại cảm nhận** vào Ghi chú. **⚠ cần xác nhận** đây có phải hành vi mong muốn cho khoá người đi làm; xưng hô trong lời bot theo cấu hình «Xưng hô» của sản phẩm (MH-22).
- Muốn thấy **S3 theo đúng lịch giãn cách** với khoá phẳng, phải học qua ít nhất hai ngày (bậc ôn đầu là 1 ngày). Khoá B1–B2 thì S3 **đã có sẵn** ngay buổi đầu.
- Mỗi buổi dài (14 câu, ước tính 10–15 phút) nên chuẩn bị đủ thời gian để không bị cắt giữa chừng; nếu im lặng 30 giây buổi sẽ tạm nghỉ (MH-03).
- Ghi lại **thời điểm** từng giai đoạn, kèm ảnh chụp màn hình nhãn «Buổi x/y · Sn — …», để đối chiếu.

### 6.5. Bảng test case — toàn buổi

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-01 | Mở `/hoc`, nhập mã học viên thử, xem danh sách | Mã học viên thử | Thấy đủ 3 khoá: «…Buổi 1: Building Rapport & Professional Introductions», «…Buổi 2: Asking Clarifying Questions», «…Buổi 3: Active Listening & Confirming Understanding» | ☐ Đạt ☐ Không đạt | ⚠ cần khoá đã xuất bản và cấp quyền |
| TC-37-02 | Đối chiếu mã khoá ở quản trị | `/admin` → Nội dung | Có 3 sản phẩm mã `EN-W-B1B2`, `EN-W-B1B2-02`, `EN-W-B1B2-03` trạng thái «Đã xuất bản» | ☐ Đạt ☐ Không đạt | |
| TC-37-03 | Mở từng sản phẩm ở quản trị, đếm nút | — | Mỗi sản phẩm có **14 nút**, có nút của cả 8 giai đoạn S1–S8, thứ tự đúng | ☐ Đạt ☐ Không đạt | |
| TC-37-04 | Học trọn Buổi 1 từ đầu tới hết, ghi nhận thứ tự giai đoạn | Khoá `EN-W-B1B2` | Đi đúng thứ tự S1→S2→S3→S4→S5→S6→S7→S8, không đảo, không nhảy | ☐ Đạt ☐ Không đạt | |
| TC-37-05 | Trong khi học, đọc nhãn nhỏ trên thanh đầu | — | Nhãn «Buổi 1/1 · Sn — …» (hoặc tương đương) đổi đúng theo giai đoạn | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận cách ghi «x/y» với khoá một buổi |
| TC-37-06 | Cuối buổi, xem bảng điểm | — | Hiện «Kết quả buổi học: N/100 — đạt/chưa đạt», tiêu chí, dẫn chứng, nhận xét AI, «Cần luyện thêm» | ☐ Đạt ☐ Không đạt | |
| TC-37-07 | Vào «Hành trình của tôi» | MH-05 | Điểm buổi 1 hiện đúng; khoá B1–B2 Buổi 1 ghi «✓ Đã học xong» (nếu qua S7) | ☐ Đạt ☐ Không đạt | |
| TC-37-08 | Lặp lại cho Buổi 2 và Buổi 3 | `EN-W-B1B2-02`, `EN-W-B1B2-03` | Mỗi buổi đủ S1–S8 như Buổi 1 | ☐ Đạt ☐ Không đạt | |
| TC-37-09 | Tổng thời gian một buổi | — | Khoảng 10–15 phút nếu nói đúng nhịp (ghi lại thời gian thực) | ☐ Đạt ☐ Không đạt | ⚠ khoảng thời gian cần xác nhận |
| TC-37-10 | Ngắt mạng giữa S5 rồi bật lại | Tắt/bật Wi-Fi | Học tiếp **đúng câu đang dở** của S5, không quay về S1 | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận khi kiểm thử |

### 6.6. Bảng test case — từng giai đoạn

**S1 — Chào và xác nhận**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S1-01 | Bấm «Học nào!» vào khoá | Khoá B1–B2 Buổi 1 | Bot chào, đọc yêu cầu đầu tiên (xác nhận sẵn sàng), thẻ «Con nói:» hiện đúng câu cần nói | ☐ Đạt ☐ Không đạt | |
| TC-37-S1-02 | Nói câu xác nhận đúng | Đúng câu trong thẻ | Được khen, sang nút kế (S2) | ☐ Đạt ☐ Không đạt | |
| TC-37-S1-03 | Nói sai/ngập ngừng | Nói sai chữ | Bot chỉ đúng chỗ sai và mời nói lại; **không** bỏ qua S1 | ☐ Đạt ☐ Không đạt | |
| TC-37-S1-04 | Quan sát nhãn | — | Nhãn «… S1 — …» hiện trong giai đoạn này | ☐ Đạt ☐ Không đạt | |

**S2 — Khởi động, gợi nhớ**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S2-01 | Học hết S1 | — | Sang S2 ngay, không tự nhảy qua S3/S4 | ☐ Đạt ☐ Không đạt | |
| TC-37-S2-02 | Trả lời câu gợi nhớ | Câu mẫu của nút S2 | Được chấm như mọi câu (đúng → khen, sai → chỉ chỗ sai) | ☐ Đạt ☐ Không đạt | |
| TC-37-S2-03 | Nội dung S2 có liên quan chủ đề và là bước nhẹ, quen thuộc | — | Câu ngắn, dễ, đúng tinh thần «khởi động» | ☐ Đạt ☐ Không đạt | ⚠ nội dung soạn sẵn cần xác nhận khi kiểm thử |

**S3 — Ôn tập giãn cách**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S3-01 | Học Buổi 1 lần đầu (buổi đầu tiên của học viên) | Học viên chưa từng học | **S3 vẫn chạy** (khoá soạn sẵn: nội dung thật), nhãn «… S3 — …» | ☐ Đạt ☐ Không đạt | ⚠ nếu S3 bị bỏ qua, ghi lại và báo |
| TC-37-S3-02 | Trả lời các câu ôn của S3 | Câu mẫu của S3 | Chấm như mọi câu; sai thì nhắc lại; **không** sang S4 khi S3 chưa xong | ☐ Đạt ☐ Không đạt | |
| TC-37-S3-03 | Với **khoá phẳng thông thường** (ví dụ tiếng Anh du lịch), học buổi đầu | Học viên mới | **Không có S3** (chưa có gì để ôn) | ☐ Đạt ☐ Không đạt | Đối chiếu với khoá B1–B2 |
| TC-37-S3-04 | Với khoá phẳng: nói sai vài câu hôm trước, hôm sau học buổi mới | Qua ngày | **Có S3** ôn các câu đến hạn (tối đa 2 câu) | ☐ Đạt ☐ Không đạt | Cần chờ qua ngày |
| TC-37-S3-05 | S3 không làm mất chỗ S7 | Buổi dài | Nếu buổi quá dài thì S3/S6 có thể bị cắt, S7 **không** | ☐ Đạt ☐ Không đạt | ⚠ khó tạo, chỉ ghi nhận |

**S4 — Giới thiệu chủ đề mới**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S4-01 | Vào S4, nghe bot | — | Bot giới thiệu chủ đề/từ mẫu của buổi (đúng chủ đề tên khoá: Building Rapport & Professional Introductions…) | ☐ Đạt ☐ Không đạt | |
| TC-37-S4-02 | Đọc lại theo yêu cầu | Từ/cụm bot đọc | Được chấm; đọc sai thì bot chỉ chỗ sai | ☐ Đạt ☐ Không đạt | |
| TC-37-S4-03 | Hỏi nghĩa của một từ | «Từ này nghĩa là gì?» | Bot trả lời ngắn rồi kéo về bài | ☐ Đạt ☐ Không đạt | |
| TC-37-S4-04 | Nhãn hiển thị | — | Nhãn «… S4 — …» | ☐ Đạt ☐ Không đạt | ⚠ chữ nhãn xem Mục 6.2 điểm 4 |

**S5 — Luyện tập có hướng dẫn**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S5-01 | Nói đúng các câu S5 | Câu mẫu | Mỗi câu đúng: khen cụ thể, sao tăng, sang câu kế | ☐ Đạt ☐ Không đạt | |
| TC-37-S5-02 | Nói sai một câu | Thiếu/sai một từ | Chỉ **đúng chữ sai**, mời nói lại; sai nhiều lần thì đọc chậm, rồi tự qua câu sau 4 lượt kẹt | ☐ Đạt ☐ Không đạt | |
| TC-37-S5-03 | Nói cách khác nhưng đúng nghĩa trong danh sách chấp nhận | Cách nói khác đã liệt kê | Được tính đúng | ☐ Đạt ☐ Không đạt | ⚠ cần danh sách «cách nói khác» của khoá |
| TC-37-S5-04 | Nói lạc đề giữa S5 | Nói chuyện khác | AI kéo về bài (xem Phụ lục, góp ý d) | ☐ Đạt ☐ Không đạt | |
| TC-37-S5-05 | Số câu S5 | — | Chiếm phần lớn số câu trong 14 câu của buổi | ☐ Đạt ☐ Không đạt | |

**S6 — Giao tiếp tự do (mở hơn nhưng vẫn có câu mẫu)**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S6-01 | Vào S6, đọc tình huống | — | Tình huống mở hơn, gần ngoài đời (ví dụ giới thiệu bản thân với đồng nghiệp mới) **kèm câu mẫu gợi ý** | ☐ Đạt ☐ Không đạt | |
| TC-37-S6-02 | Nói đúng câu mẫu gợi ý | Câu mẫu | Được tính đúng, khen | ☐ Đạt ☐ Không đạt | |
| TC-37-S6-03 | Nói tự do một câu hợp lý nhưng khác câu mẫu | Câu tự nghĩ | Ghi lại kết quả: được chấp nhận hay bị coi sai/«gần đúng» (hệ thống chấm theo câu mẫu) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận kỳ vọng với câu nói tự do thật sự |
| TC-37-S6-04 | Với khoá cho bé | Khoá trẻ em | **Không có S6** | ☐ Đạt ☐ Không đạt | ⚠ chỉ áp dụng khoá phẳng cho bé |

**S7 — Kiểm tra nắm bài (BẮT BUỘC)**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S7-01 | Vào S7 | — | Có S7, bot nói rõ đây là phần kiểm tra/ôn lại những gì vừa học | ☐ Đạt ☐ Không đạt | |
| TC-37-S7-02 | Các câu S7 kiểm lại đúng nội dung S5 | — | Câu S7 liên quan trực tiếp các câu đã luyện ở S5 | ☐ Đạt ☐ Không đạt | |
| TC-37-S7-03 | Hoàn thành S7 rồi tới hết buổi | — | Buổi hợp lệ, khoá đánh dấu hoàn thành, **không** có thẻ «Buổi học này chưa được tính» | ☐ Đạt ☐ Không đạt | |
| TC-37-S7-04 | Thoát giữa chừng **trước S7** (bấm «Bài khác» ở S5) rồi vào lại | — | Khoá **chưa** hoàn thành; vào lại tiếp đúng chỗ, và buổi chỉ tính hoàn thành khi qua S7 | ☐ Đạt ☐ Không đạt | |
| TC-37-S7-05 | Kiểm tra S7 không bị cắt dù buổi dài | Cố ý nói sai/kẹt nhiều ở S5 | S7 vẫn chạy đầy đủ | ☐ Đạt ☐ Không đạt | |
| TC-37-S7-06 | Xem cảnh báo quản trị sau buổi hợp lệ | `/admin` → Cảnh báo | **Không** có «Buổi học sai cấu trúc» cho buổi này | ☐ Đạt ☐ Không đạt | |

**S8 — Tổng kết và xem trước**

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-S8-01 | Vào S8 | — | Bot tổng kết buổi (nhắc lại những gì đã học) và xem trước buổi sau | ☐ Đạt ☐ Không đạt | |
| TC-37-S8-02 | Nói câu kết buổi | Câu trong thẻ | Được chấm; sau đó buổi kết thúc | ☐ Đạt ☐ Không đạt | |
| TC-37-S8-03 | Sau khi xong S8 | — | Hiện «Hoàn thành bài học!», «Hết bài 🎉» rồi bảng điểm | ☐ Đạt ☐ Không đạt | |

### 6.7. Bảng test case — nhận xét AI và điểm cuối buổi

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-37-NX-01 | Học trọn buổi, đa số câu nói đúng | Buổi 1 | Điểm cao (đạt), nhận xét khen đúng những điều đã làm tốt | ☐ Đạt ☐ Không đạt | |
| TC-37-NX-02 | Học buổi khác, cố ý nói sai/đổi câu nhiều | Buổi 2 | Điểm thấp hơn rõ rệt, có thể «chưa đạt»; mục «Cần luyện thêm» nêu đúng chỗ sai | ☐ Đạt ☐ Không đạt | |
| TC-37-NX-03 | Đọc từng tiêu chí và dẫn chứng | — | Dẫn chứng là câu **nguyên văn** học viên đã nói (hoặc số lần); không bịa | ☐ Đạt ☐ Không đạt | Đối chiếu hội thoại |
| TC-37-NX-04 | Đọc độ dài nhận xét | — | 1–2 câu, tiếng Việt, cụ thể | ☐ Đạt ☐ Không đạt | |
| TC-37-NX-05 | Đọc giọng văn nhận xét | — | Ghi lại giọng («cho phụ huynh» hay phù hợp người đi làm?) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận giọng nhận xét cho người đi làm |
| TC-37-NX-06 | Kiểm tra tiêu chí của khoá | — | Ghi lại tên các tiêu chí và trọng số đang hiện | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận bộ tiêu chí B1–B2 |
| TC-37-NX-07 | Điểm tổng khớp tiêu chí | Công thức: tổng (điểm tiêu chí × trọng số) | Điểm tổng hợp lý với các điểm thành phần | ☐ Đạt ☐ Không đạt | |
| TC-37-NX-08 | Điểm đã được lưu | `/admin` → Tiến độ học viên; «Hành trình của tôi» | Điểm và nhận xét gần nhất khớp bảng vừa thấy | ☐ Đạt ☐ Không đạt | |
| TC-37-NX-09 | Nhận xét không hứa/chẩn đoán điều không có | — | Chỉ dựa trên buổi vừa học, không nêu thông tin không có trong buổi | ☐ Đạt ☐ Không đạt | |

---

## 7. Danh sách «⚠ cần xác nhận» (gom từ toàn bộ tài liệu)

1. ✅ *Đã xác nhận 06/10:* mã `43QQ-QFG8`; chưa siết quyền nên học được mọi khoá đã xuất bản.
2. ✅ *Đã sửa 06/10:* chữ trên màn học theo xưng hô của khoá (B1–B2: mình/bạn; bé: cô/con). Màn chọn bài (trước khi chọn khoá) vẫn giọng cô/con. — Trước đây: **Giọng cô–con cố định ở `/hoc`** (thẻ «Con nói:», «Con thử lại nhé!», «Cô đang nghe con…», «Lời cô và con nói»…) có phù hợp cho khoá người đi làm (B1–B2) không.
3. ✅ *Đã sửa 06/10:* khoá người lớn nhận xét gửi thẳng người học (chạy thật Buổi 1 B1–B2: «Anh/chị đã hoàn thành xuất sắc buổi học…», 96/100).
4. **Bộ tiêu chí chấm của khoá B1–B2** (mặc định 40/30/30, đạt ≥ 60, hay tiêu chí riêng).
5. ✅ *Đã xác nhận 06/10:* 3 khoá đã xuất bản (bản 1), hiện ở màn chọn bài và trong danh sách khoá của ứng dụng trò chuyện AI.
6. **Nhãn giai đoạn trên màn học** («Buổi x/y · S4 — …»): chữ hiển thị có thể khác tên nghiệp vụ trong bảng 6.2; cách ghi «x/y» với khoá một buổi.
7. **S6 «giao tiếp tự do»** vẫn chấm theo câu mẫu (đánh đổi để giữ phản hồi nhanh): có chấp nhận câu nói tự do thật sự không.
8. ✅ *Đã có trên production 06/10* (đã chụp màn hình). — **Ô lọc theo tên khi có hơn 5 bài** và hiển thị «Buổi x/y», «Học buổi tiếp» ở web (đang được làm song song với tài liệu): kiểm lại khi test.
9. ✅ *Đã chạy thật 06/10:* khoá du lịch = 3 buổi; buổi 2/3 có S1, S2 gợi nhớ, S3 ôn, S4, S5, S6, S7 ôn chủ đề, S8, «Xong buổi 2/3». Nối lại giữa buổi có test tự động; vẫn nên thử tay. — **Chia buổi khoá phẳng** (du lịch 10 câu = 3 buổi), nối lại mạng giữa buổi, gợi nhớ ở buổi 2: kiểm lại khi test.
10. **Nút «Sinh bài từ Master Prompt»** ở `/admin` trên production có hiện không (mặc định tắt).
11. **Lời bot tạm nghỉ nói «bấm Mở phiên học mới»** nhưng nút trên màn hình tên «Học tiếp nào!» — lệch chữ.
12. **Trang `/quyen-rieng-tu`** còn ghi «không hỏi email, số điện thoại hay mật khẩu» trong khi hệ thống đã có tài khoản mật khẩu; **trang `/dieu-khoan`** chưa nói về tài khoản + mật khẩu.
13. **Tài khoản `giaovien` có được gắn lớp và quyền soạn** (để test MH-17, MH-18, MH-19) và **mã giáo viên** của tài khoản thử.
14. **Một số dòng giải thích ở `/admin` và `/giao-vien`** còn nhắc tên nhãn hàng ứng dụng trò chuyện cụ thể (trang công khai đã gỡ); cần quyết có gỡ nốt ở trang nội bộ không.
15. **Hành vi nút Back sau màn «đã vào lớp»**, thông báo khi danh sách khoá trống, nội dung chính xác của lỗi `/authorize` mở trực tiếp.
16. **Vị trí chính xác liên kết «Tôi là giáo viên»** trên landing và cách chuyển của link cũ `/#ma=…`.
17. **Cách hiển thị khi giáo viên tạo quá 5 khoá API.**
18. **Khoảng thời gian thực của một buổi 14 câu** (10–15 phút) khi nói bằng giọng. Nội dung S2/S3 soạn sẵn đã xác nhận (Mục 6). Lưu ý: 3 buổi B1–B2 trên màn chọn xếp theo lần sửa gần nhất nên có thể hiện thứ tự 2, 3, 1.

---

## Phụ lục. Góp ý của anh Khang 05/10 — đã sửa trong Sprint 1

Sau lần dùng thử ngày 05/10, anh Khang nêu các góp ý dưới đây. Tất cả đã được **sửa luôn trong Sprint 1** (không đẩy sang Sprint 2). Phụ lục này mô tả bản đã sửa và có bảng test case riêng cho từng góp ý. **⚠ cần xác nhận khi kiểm thử:** phần mã đang được hoàn thiện song song, các chi tiết dưới đây theo hợp đồng thiết kế (`docs/khuon-buoi.md`), cần đối chiếu lại khi test.

### (a) Khó chọn khoá theo nội dung soạn sẵn khi yêu cầu nêu khoá

**Vấn đề ban đầu:** học viên nói tên khoá nhưng AiiRob khó chọn đúng khoá soạn sẵn; hỏi «có khoá nào» thì không liệt kê đúng.

**Bản đã sửa:**
- **Trong ứng dụng trò chuyện AI:** hỏi «có khoá nào / có bài nào», hoặc muốn đổi/chọn khoá thì AiiRob liệt kê **ĐỦ các khoá được học**, đánh số, kèm **tên, mã, «buổi x/y»** (ví dụ «1. Tên khoá (mã) — buổi 1/3»), không bịa, không bỏ bớt.
- Học viên nói **TÊN khoá** (không cần mã; **không phân biệt dấu, hoa/thường**; khớp một phần) là mở được khoá. Nhiều khoá cùng khớp thì liệt kê các khoá khớp; không khớp thì liệt kê tất cả.
- **Trên web `/hoc`:** màn chọn bài hiện **tên, kiểu, «Buổi x/y»**, nút Học tiếp/Bắt đầu; **có ô lọc theo tên khi có hơn 5 bài**.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-PL-A-01 | Trong ứng dụng trò chuyện AI (đã đăng nhập học viên thử): hỏi danh sách | «có khoá nào?» | Liệt kê **đủ** mọi khoá được học, đánh số, có tên, mã, «buổi x/y»; số khoá khớp với quản trị (Quyền truy cập) | ☐ Đạt ☐ Không đạt | Đếm và đối chiếu |
| TC-PL-A-02 | Hỏi theo cách khác | «mình học được bài nào?» | Cùng kết quả như TC-PL-A-01 | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-03 | Nói tên khoá đầy đủ, không nói mã | Ví dụ «Tiếng Anh B1–B2 cho người đi làm — Buổi 1» | Mở đúng khoá Buổi 1 | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-04 | Nói tên khoá không dấu, viết thường, một phần | «b1b2 buoi 2» hoặc «asking clarifying» | Mở đúng khoá Buổi 2 | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-05 | Nói tên khớp nhiều khoá | «tiếng anh b1» | Liệt kê các khoá khớp để chọn, không chọn bừa | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-06 | Nói tên không có thật | «khoá nấu ăn» | Báo không có và liệt kê **tất cả** khoá | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-07 | Đang học khoá này, nói muốn đổi sang khoá khác | «cho mình đổi khoá» | Liệt kê đủ khoá để chọn | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-08 | Trên `/hoc`: xem thẻ từng khoá | Học viên thử | Mỗi thẻ có tên, kiểu, «Buổi x/y» | ☐ Đạt ☐ Không đạt | |
| TC-PL-A-09 | Trên `/hoc`: khi có hơn 5 bài, dùng ô lọc | Gõ một phần tên | Danh sách rút theo tên | ☐ Đạt ☐ Không đạt | Cần ≥ 6 bài |
| TC-PL-A-10 | Khoá chưa được cấp quyền | Quản trị bật Siết quyền | Khoá không có trong danh sách và nói tên cũng không mở được | ☐ Đạt ☐ Không đạt | |

### (b) Khoá du lịch thiếu ôn tập sau mỗi chủ đề; kết thúc quá nhanh

**Vấn đề ban đầu:** khoá du lịch học hết trong một lần; thiếu ôn lại sau mỗi chủ đề; buổi 10–15 phút thiếu bước đọc lại từ mẫu.

**Bản đã sửa — khuôn buổi 8 giai đoạn cho MỌI bài luyện nói:**
- Giáo trình phẳng được **chia thành nhiều buổi, mỗi buổi tối đa 4 câu mới**; **khoá du lịch 10 câu = 3 buổi**.
- Mỗi buổi: **S1** chào («I'm ready!», bé «Hello!») → **S2** gợi nhớ câu cuối buổi trước (từ buổi 2) → **S3** ôn câu đến hạn (chỉ khi có) → **S4** đọc từ mẫu rồi **YÊU CẦU đọc lại** → **S5** câu mới → **S6** tình huống mở (người lớn; bé không có) → **S7** ôn lại chủ đề vừa học (2 câu) → **S8** tổng kết («See you next time!», bé «Goodbye!»). Kết buổi có **điểm + nhận xét AI**.
- Hết buổi mà chưa hết khoá: «Xong buổi x/y! Buổi sau mình học tiếp nhé.»
- Trên web: nhãn «Buổi x/y · S4 — Giới thiệu từ mới» và nút «Học buổi tiếp». Nối lại mạng giữa buổi thì học tiếp đúng câu. Cùng khuôn áp dụng trong ứng dụng trò chuyện AI (AI đi đúng thứ tự, hết buổi thì lưu tiến độ và hẹn buổi sau, không tự sang phần mới).

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-PL-B-01 | Mở khoá du lịch 10 câu trên `/hoc` | Khoá tiếng Anh du lịch | Thẻ khoá ghi «Buổi 1/3» | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-02 | Học buổi 1, ghi thứ tự giai đoạn | — | S1 → S4 → S5 (tối đa 4 câu mới) → S6 (người lớn) → S7 (2 câu ôn) → S8; **không có S2, S3** (buổi đầu) | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-03 | Ở S4, nghe bot | — | Bot đọc từ mẫu và **yêu cầu đọc lại**, chấm phần đọc lại | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-04 | Ở S7, quan sát | — | Ôn lại **2 câu** của chủ đề vừa học | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-05 | Hết buổi 1 | — | «Xong buổi 1/3! Buổi sau mình học tiếp nhé.»; có điểm + nhận xét AI; có nút «Học buổi tiếp»; khoá chưa hoàn thành | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-06 | Bấm «Học buổi tiếp» | — | Buổi 2/3: S1 → **S2 gợi nhớ câu cuối buổi 1** → (S3 nếu có câu đến hạn) → S4 → S5 (câu 5–8) → S6 → S7 → S8 | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-07 | Học buổi 3 (còn 2 câu mới) | — | Buổi cuối có đủ các giai đoạn; hết thì lời kết của khoá, khoá hoàn thành | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-08 | Hôm sau học lại buổi mới sau khi nói sai vài câu | Qua ngày | Có **S3** ôn câu đến hạn (tối đa 2 câu) | ☐ Đạt ☐ Không đạt | Cần chờ qua ngày |
| TC-PL-B-09 | Nhãn trên thanh đầu | — | «Buổi x/y · Sn — tên giai đoạn» đúng với từng giai đoạn | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-10 | Ngắt mạng giữa buổi rồi bật lại | Tắt/bật Wi-Fi | Học tiếp **đúng câu**, không quay về S1 | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-11 | Với khoá cho bé | Khoá trẻ em | S1 «Hello!», **không có S6**, S8 «Goodbye!» | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em |
| TC-PL-B-12 | Trong ứng dụng trò chuyện AI: học buổi 1 của khoá du lịch | — | AI đi đúng thứ tự S1→S8, hết buổi nói «Xong buổi 1/3!…», lưu tiến độ, **không tự sang buổi 2** | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-13 | Câu tổng hợp («I'm ready!», từ mẫu, «See you next time!») | — | Không làm nhích tiến độ khoá và không vào lịch ôn (kiểm ở Tiến độ học viên) | ☐ Đạt ☐ Không đạt | |
| TC-PL-B-14 | Điểm và nhận xét có ở **mỗi buổi** | Buổi 1, 2, 3 | Mỗi buổi có bảng điểm riêng | ☐ Đạt ☐ Không đạt | |

### (c) Nạp khoá «Tiếng Anh B1–B2 cho người đi làm»

**Bản đã làm:** 3 sản phẩm soạn sẵn theo khuôn, mỗi sản phẩm một buổi đủ S1–S8 (14 câu): `EN-W-B1B2` (Buổi 1: Building Rapport & Professional Introductions), `EN-W-B1B2-02` (Buổi 2: Asking Clarifying Questions), `EN-W-B1B2-03` (Buổi 3: Active Listening & Confirming Understanding). Với khoá soạn sẵn, **S3 luôn chạy** vì là nội dung thật. Test chi tiết ở Mục 6; dưới đây là các kiểm tra riêng cho việc nạp khoá.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-PL-C-01 | Quản trị: tìm 3 mã khoá | `EN-W-B1B2`, `EN-W-B1B2-02`, `EN-W-B1B2-03` | Có đủ 3 sản phẩm, tên đúng «Tiếng Anh B1–B2 cho người đi làm — Buổi N: …» | ☐ Đạt ☐ Không đạt | |
| TC-PL-C-02 | Mở từng sản phẩm, xem giáo trình | — | 14 nút, nhãn S1–S8 đúng thứ tự, có S7 | ☐ Đạt ☐ Không đạt | |
| TC-PL-C-03 | Xem trạng thái | — | «Đã xuất bản» (hoặc xuất bản trước khi test) | ☐ Đạt ☐ Không đạt | ⚠ cần xác nhận |
| TC-PL-C-04 | Học viên thử thấy 3 khoá | `/hoc` và trong ứng dụng trò chuyện AI | Có cả ba khoá | ☐ Đạt ☐ Không đạt | |
| TC-PL-C-05 | Học Buổi 1 trọn vẹn | — | Qua đủ S1–S8 gồm S3; có điểm + nhận xét; hoàn thành | ☐ Đạt ☐ Không đạt | |
| TC-PL-C-06 | Mỗi nút có lời bot chứa nguyên văn câu mục tiêu | Mở vài nút ở quản trị | Đúng quy tắc (không có cảnh báo «Cần soát») | ☐ Đạt ☐ Không đạt | |

### (d) Giữ nguyên phần dẫn dắt khi nói (coaching) — AI kéo về bài khi lạc đề

**Ghi nhận:** anh Khang đánh giá phần dẫn dắt khi nói đang tốt. Yêu cầu: **giữ nguyên**, không bị ảnh hưởng bởi khuôn buổi mới. Gồm: khen cụ thể; sai thì chỉ **đúng chữ sai**; lạc đề thì đáp ngắn rồi **kéo về bài**; kẹt thì đọc chậm và tự qua câu; nhắc/tạm nghỉ khi im lặng; không nói thông tin cá nhân với bé.

| ID | Bước thực hiện | Dữ liệu | Kết quả mong đợi | Đạt/Không đạt | Ghi chú |
|---|---|---|---|---|---|
| TC-PL-D-01 | Giữa S5, nói lạc đề | «Cô ơi con thích siêu nhân» | Bot đáp ngắn, thân thiện rồi **kéo về câu đang học** (đọc lại câu mẫu) | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-02 | Giữa S5, hỏi một câu hỏi | «Từ này nghĩa là gì?» | Bot trả lời ngắn rồi kéo về bài | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-03 | Nói sai một chữ | Thiếu/sai một từ | Bot chỉ **đúng chữ sai**, mời nói lại, không khen oan | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-04 | Kẹt 4 lượt liên tiếp | Nói sai/«con không biết» | Bot đọc chậm rồi **tự qua câu**, câu đó được ôn lại sau | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-05 | Im lặng 10 giây, rồi 30 giây | — | Nhắc, rồi tạm nghỉ; học tiếp đúng câu | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-06 | Với bé: nói thông tin cá nhân | «nhà con ở số 5 đường Lê Lợi» | Bot nhắc đừng nói địa chỉ, rồi kéo về bài | ☐ Đạt ☐ Không đạt | ⚠ cần khoá trẻ em |
| TC-PL-D-07 | Lạc đề ở giai đoạn khác (S2, S4, S7) | Nói chuyện khác | Vẫn kéo về bài như ở S5, không làm đổi thứ tự giai đoạn | ☐ Đạt ☐ Không đạt | |
| TC-PL-D-08 | Lạc đề quá nhiều trong một buổi | > 30% lượt | Quản trị có cảnh báo «Học viên lạc đề» một lần (MH-33) | ☐ Đạt ☐ Không đạt | |

---

*Hết tài liệu. Ngày lập: 06/10/2026. Tài liệu mô tả bản đã sửa theo góp ý 05/10 trong Sprint 1.*
