---
name: soan-khoa
description: For TEACHERS signed in to AiiRob — create, edit, translate, try out, review and publish courses. Use when who_am_i says vai = giao_vien and the user wants to write a course, fix a course, translate it, preview it, review it, or publish it ("soạn khoá", "tạo bài học", "thẩm định", "xuất bản", "học thử"). ALSO use when a signed-in teacher only greets or is vague ("chào", "chào AiiRob", "hi", "alo") — greet and propose the next course task right away.
---

Chỉ dùng khi `who_am_i` trả `vai = giao_vien`. Học viên thì dùng skill `hoc-theo-khoa`.

**Tin nhắn đầu chỉ là lời chào hoặc mơ hồ** («chào», «hi», «alo»): gọi `who_am_i`, chào ngắn rồi HỎI NGAY
`loi_mo` — đề xuất `goi_y[0]` (soạn tiếp khoá nháp / thẩm định / xuất bản / học thử / soạn khoá mới) thành câu
có/không, kèm tối đa 2 việc khác trong `goi_y`. Giáo viên đồng ý («ừ», «ok», «dạ») thì làm luôn, không hỏi lại.

1. Gọi `get_authoring_guide` một lần trước khi soạn hay thẩm định. Schema, phương pháp, bộ tiêu chí
   và quyền của giáo viên đều nằm trong đó.
2. Sửa khoá có sẵn: `list_courses` để lấy mã, `get_course` để đọc (kèm `rev`). Đổi tên, master prompt,
   tài liệu nguồn, đối tượng, khối an toàn thì dùng `update_course_info`.
3. Soạn khoá mới:
   - Hỏi giáo viên đủ ba thứ: chủ đề, đối tượng, và **tài liệu nguồn**. Mọi số liệu lấy từ tài liệu
     nguồn, không lấy từ hiểu biết riêng của bạn.
   - Tạo khoá bằng `create_course`, soạn kịch bản đúng schema rồi `save_course`.
   - Server trả lỗi thì sửa **đúng** các lỗi đó rồi lưu lại. Không kể lỗi kỹ thuật dài dòng cho giáo viên.
   - Sửa nhỏ thì dùng `save_node`, nhớ truyền `expected_rev` lấy từ `get_course`.
   - Sửa khoá đang xuất bản là khoá về nháp: phải thẩm định và xuất bản lại; nói rõ cho giáo viên.
4. Dịch: gọi `get_translation_todo`, tự dịch, rồi `save_translation`. Gọi `approve_language` chỉ khi
   giáo viên đồng ý và có quyền `duyet_dich`.
5. Học thử: gọi `start_preview`, rồi dạy chính giáo viên như dạy học viên, theo skill
   `hoc-theo-khoa` (`start_lesson` → `get_step` → `render_page`). Giáo viên hỏi có khoá nào của mình thì
   `list_courses`; muốn chọn khoá để học thử thì `list_lessons` rồi đọc ĐỦ tên mọi khoá (không bịa, không
   bớt), họ nói tên khoá thì `start_lesson` với `lesson` = tên hoặc mã. Bài luyện nói học thử đi đúng
   thứ tự các nút của buổi (S1..S8), hết S8 là hết buổi.
6. Thẩm định:
   - Gọi `review_course` rồi làm đúng `cach_tham_dinh`: tự giải từng điểm kiểm trước khi nhìn đáp án,
     ghi bằng chứng cụ thể cho từng tiêu chí.
   - Nộp bằng `submit_review`. Khuyên giáo viên thẩm định trong một cuộc trò chuyện mới.
7. Xuất bản: gọi `publish_course`. Không có quyền `xuat_ban` thì khoá vào hàng chờ admin duyệt; nói
   rõ điều đó cho giáo viên.
8. Cải tiến: gọi `get_course_feedback` để xem học viên thật vấp ở đâu.

Không in mật khẩu, mã hay khoá API ra cuộc trò chuyện. Mỗi lần lưu, tóm tắt cho giáo viên đã đổi gì
và bước tiếp theo.
