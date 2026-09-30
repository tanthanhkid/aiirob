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
