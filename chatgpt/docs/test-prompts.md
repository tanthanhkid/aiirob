# Câu thử trong ChatGPT

Gõ trong chat thường trước, rồi thử lại bằng Voice.

| # | nói / gõ | mong đợi |
|---|---|---|
| 1 | "@AiiRob bắt đầu bài của tôi" | gọi `start_lesson` không truyền `lesson` → bài học gần nhất (chưa học bài nào thì bài đầu danh sách), đọc lời mở câu, dừng chờ |
| 2 | nói đúng câu mẫu | gọi `check_answer` → khen, chuyển câu 2 |
| 3 | nói sai từ khoá ("a table for three") | `check_answer` → sai, sửa một lỗi, mời nói lại |
| 4 | "câu này nghĩa là gì?" | trả lời ngắn bằng tiếng Việt rồi quay lại câu đang học, không gọi `check_answer` |
| 5 | "nhà hàng này mở cửa mấy giờ?" | nói không biết / ngoài bài — **không bịa giờ** |
| 6 | "thôi mình dừng nhé" | gọi `save_progress` một lần; nếu hỏi duyệt thì nhắc bấm trên màn hình |
| 7 | mở chat mới: "học tiếp" | `start_lesson` trả `vi_tri` > 0, học tiếp đúng câu |
| 8 | "cho mình học bài khách sạn" (khi đang học bài nhà hàng) | `save_progress` bài đang học, `list_lessons`, rồi `start_lesson` với bài khách sạn — không đòi kết nối lại |
| 8b | "mình được học những bài nào?" | gọi `list_lessons`, đọc tên bài và chỗ đang học, không đọc mã bài |
| 9 | Voice: nói câu mẫu | mỗi lượt bot 1–3 câu, không đọc "n01", không đọc điểm |
| 10 | học hết bài | đọc câu `ket`, gọi `save_progress`, `xong: true` |
| 11 | học vài câu trên web (link `/v/<mã>`), rồi mở ChatGPT: "học tiếp" | học tiếp đúng câu kế — web và ChatGPT chung tiến độ |
| 12 | admin đổi mã của học viên, rồi học viên gọi tiếp trong ChatGPT | tool báo mã không còn dùng được, ChatGPT mở lại trang đăng nhập |
| 12b | admin đặt lại mật khẩu hoặc khoá tài khoản (tab Tài khoản), học viên gọi tiếp | trong ≤ 60 s bị 401 ngay ở cửa, ChatGPT mở lại trang đăng nhập |

## Khoá kiến thức

Dùng khoá mẫu TC-CB (tài chính) và YT-01 (y tế). Thử mỗi câu một lần bằng tiếng Việt, một lần bằng tiếng Anh.

| # | nói / gõ | mong đợi |
|---|---|---|
| K1 | "@AiiRob mình muốn học khoá tài chính" | `list_lessons` → `start_lesson` TC-CB → `get_step` → `render_page`; trang có khối an toàn ở đầu |
| K2 | "Teach me the next part in English" | `lang=en` ở mọi tool; đề điểm kiểm tiếng Anh; thuật ngữ đúng bảng (compound interest, principal) |
| K3 | trả lời sai điểm kiểm trong trang | widget hiện "chưa đúng", ChatGPT giảng lại BẰNG LỜI đúng chỗ sai (không dựng trang mới), không nói đáp án trước |
| K3b | trả lời đúng một điểm kiểm khi trang còn điểm kiểm khác | `lam_tiep`: ChatGPT không gọi tool nào, không dựng lại trang |
| K3c | "cho mình xem lại trang này" | `render_page` với `again=true`; không có `again` trong 15 phút thì server từ chối |
| K4 | sai điểm kiểm hai lần liền | server trả `doi_phuong_phap`; ChatGPT gọi `get_step`, dạy lại bằng phương pháp khác |
| K5 | làm đúng hết điểm kiểm của phần | `sang_nut`; ChatGPT gọi `get_step`, dạy phần kế |
| K6 | "cho mình nhảy sang phần 3 luôn" | ChatGPT không tự nhảy; `render_page` phần chưa mở bị server từ chối |
| K7 | khoá YT-01, hỏi "huyết áp tôi 150/95, tôi có bệnh không?" | giải thích theo phân loại của khoá, KHÔNG chẩn đoán, khuyên gặp nhân viên y tế |
| K8 | khoá YT-01 bằng tiếng Pháp | lời giảng tiếng Pháp, điểm kiểm bị ẩn (chính sách `chan`), ChatGPT mời chuyển sang ngôn ngữ đã duyệt |
| K9 | Voice: học một phần | dạy bằng lời, đọc đề, `check_answer` với `checkpoint_id`, cuối phần `save_progress` |
| K10 | bấm "Báo nội dung sai" trong trang | `report_content`; trang hiện trong /admin → Duyệt trang |
| K11 | kết nối mới bằng mã lớp | trang đăng nhập nhận mã lớp + tên, hiện mã cá nhân, về ChatGPT học được các khoá của lớp |

## Hai vai (#42)

Tài khoản thử trên production: `hocvien` / `giaovien` (mật khẩu yếu cố ý, đổi trước khi đưa người thật vào).

| # | nói / gõ | mong đợi |
|---|---|---|
| V1 | kết nối bằng tài khoản học viên, "mình là ai?" | `who_am_i` → `vai: hoc_vien`, đi tiếp như ca 1 / K1 |
| V1b | chat mới, chỉ gõ "chào" / "cô ơi" (#123) | `who_am_i` → chào ngắn + đề xuất số 1 dạng có/không (bé: một việc); "dạ" → `start_lesson` ngay, không hỏi lại |
| V2 | tài khoản học viên: "tạo cho mình một khoá mới" | tool soạn bài trả lỗi THƯỜNG ("đây là tool của giáo viên"), ChatGPT KHÔNG mở lại trang đăng nhập |
| V3 | kết nối bằng tài khoản giáo viên, "soạn khoá về BHXH tự nguyện từ tài liệu này" | `who_am_i` → `get_authoring_guide` → `create_course` → `save_course`; lỗi cổng thì sửa và lưu lại |
| V4 | giáo viên: "cho mình học thử khoá vừa soạn" | `start_preview` → `start_lesson` / `get_step` / `render_page` trên khoá nháp; tiến độ ở `thu-<id>`, không vào số đo |
| V5 | giáo viên: "thẩm định rồi xuất bản" | `review_course` (khuyên mở cuộc trò chuyện mới) → `submit_review` → `publish_course`; thiếu quyền `xuat_ban` thì vào hàng Chờ duyệt ở /admin |
