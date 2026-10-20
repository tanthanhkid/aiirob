# Phong cách mascot hoà quyện — AiiRob

Master chốt 20/10/2026 sau 3 màn mẫu. Màn mới phải theo file này; tự review bằng cách đặt ảnh chụp màn mới cạnh
màn Gia đình/Các con và sửa tới khi đều nhau. Đi kèm checklist 25 mục ở `docs/UI-FOUNDATIONS.md`.

## Nguyên tắc
1. **Mỗi màn chính là một CẢNH**: robot Rob đang làm đúng việc của màn (canh-cac-con (Các con), canh-hoc (học bài), canh-tien-do (tiến độ con), canh-diem (xong khoá/điểm), canh-trong (trống)).
   Ảnh cảnh là ảnh Gemini (`mobile/assets/gemini/canh-*.png`, brief ở `docs/ANH-GEMINI-CANH.md`). Không vẽ nhân vật bằng SVG/code.
2. **UI mọc ra từ mascot**: thông điệp chính của màn nằm trong bong bóng thoại có đuôi chỉ về mascot (component `Canh`).
   Bong bóng là tiêu đề của màn, nên thanh điều hướng của màn đẩy vào để `title: ""` (chỉ còn nút quay lại).
3. **Mascot to và tràn**: rộng ~46–50% bề ngang, thân tràn qua mép dưới panel cảnh (`bottom: -36`, khoảng cách dưới 28 nên chỉ chồng mép thẻ
   kế tiếp ~8px, `zIndex`) — không được che chữ/nút của thẻ kế, kiểu heysatya a1. Panel nền `M.chinhSoft`, bo 24, chữ chừa 48% bên phải cho mascot.
4. **Biểu cảm theo trạng thái** (ảnh tư thế cùng nhân vật): thành công → vui/nhảy; chờ duyệt → đợi; từ chối/lỗi → bối rối;
   trống dữ liệu → ngủ/ngồi chờ + nút mời hành động; khoảnh khắc lớn (ghép xong, đổi điểm) → clip ngắn.
5. **Màn trống/lỗi** dùng `Canh giua` (qua `TrongRong`): cảnh lớn ở giữa màn, bong bóng ngay dưới, nút hành động ngay dưới nữa —
   không để khoảng trắng lớn. Khi màn trống thì bỏ cảnh ở đầu màn (không hai mascot một màn).
6. **Đúng một nút nổi**: nút góc phải dưới là mặt mascot (`MatLinhVat`) + dấu chat, mở chat hỗ trợ. Không có mascot nổi nào khác.
7. **Không mascot sticker nhỏ** trong thẻ/hàng (64px…): chỗ đó dùng icon trong vòng tròn nền nhạt, hoặc đưa thông điệp vào `Canh`.
   Ngoại lệ: avatar mascot cạnh tin nhắn trong chat (34–44px) và mặt mascot ở dòng "Cần giúp?" mở chat.
8. Chuyển động chỉ là spring nhẹ (trượt lên 16px), tắt khi bật Reduce Motion.

## Ảnh cảnh Gemini
- Nền magenta, chạy `scripts/tach_nen_gemini.py` → `mobile/assets/gemini/ra/` + sinh `mobile/src/lib/anh-gemini.ts`.
- Script tự **xoá dấu sao Gemini ✦** ở góc phải dưới (phủ magenta vùng 10%×12%, chỉ khi vùng đó gần như trống) trước khi tách nền.
- Ảnh ra bị cắt sát cụm nhân vật nên **gần vuông**: `Canh` dùng khung `aspectRatio: 1`, `contentFit: contain`.
- Kiểm cạnh: ghép lên nền tối, không được còn viền hồng.
- Không chữ "trainer" ở bất cứ chỗ nào người dùng thấy — chỉ "phụ huynh"/"bố mẹ".
