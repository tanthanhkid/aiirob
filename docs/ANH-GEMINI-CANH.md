# Ảnh CẢNH màn hình cho app AiiRob (robot Rob) — mascot hoà quyện với giao diện

Thanh 20/10 20:5x: mascot không được là icon dán thêm; mỗi màn chính có một CẢNH mascot đang làm đúng việc của màn, UI mọc ra từ mascot (bong bóng thoại, thẻ như mascot đang cầm/chỉ). Phong cách: `docs/MASCOT-STYLE.md`. Ảnh tạo bằng Gemini, KHÔNG SVG.

## Cách tạo (master làm trên Gemini) — khác ảnh tư thế cũ ở KHUNG

1. **Đính kèm `rob-goc.png`** (ảnh gốc nhân vật đã duyệt) để giữ đúng một nhân vật, dán khối **CHUNG** rồi câu riêng.
2. **Khung NGANG 3:2 (1536×1024).** Cụm nhân vật + đạo cụ + một "đảo" nền nhỏ dưới chân nằm ở **NỬA PHẢI**, chạm mép dưới;
   **nửa trái để trống hoàn toàn** (app đặt bong bóng thoại + chữ vào đó). Nền còn lại `#FF00FF` trơn để script tách.
3. Lưu `mobile/assets/gemini/<tên>.png` rồi chạy `python3 scripts/tach_nen_gemini.py mobile/assets/gemini` — ảnh `canh-*` giữ cạnh dài 1024px.

### Khối CHUNG — dán trước mỗi câu

```
Using the attached image as the exact character reference, render the same friendly robot mascot "AiiRob" (same proportions, colors, screen face, antenna).
Style: glossy 3D render like a premium soft vinyl toy, smooth rounded forms, soft studio lighting with a gentle
top-left key light and a subtle rim light, small specular highlights, playful modern mobile-app illustration
(similar to Kree8 Studio / Duolingo / Headspace scenes). No outlines.
Composition: wide 3:2 landscape. The character and its props sit together as ONE compact cluster in the RIGHT HALF of
the frame, resting on a small soft rounded ground island (soft lavender rounded platform) that touches the bottom edge. The LEFT HALF of the
frame is completely empty. Props use only this palette: indigo and lavender (#6C5CE7, #8B7CF6, #EEEAFE), warm cream, accents of coral (#FF6B5F), teal (#14B8A6) and mustard (#FBBF24).
Background: perfectly flat solid magenta #FF00FF everywhere outside the cluster, no gradient, no sky, no horizon, no
cast shadow on the background. No text, no letters, no numbers, no watermark.
```

### Bài học heysatya a1 (Thanh 21:0x) — áp vào cảnh

- **Đạo cụ là vật thể 3D CỠ LỚN, bóng bẩy** (ổ khoá vàng, đồng hồ cát cam, hũ/rương xu vàng, tia sét vàng): to gần bằng nhân vật, hơi nghiêng, có 1–2 vật nhỏ bay lơ lửng quanh cụm (xu, tia sét, ngôi sao) — app sẽ để chúng **tràn qua mép header và chồng lên thẻ** cho cảm giác phá khung.
- Nhân vật nghiêng người/vươn tay về phía nửa trái (phía chữ) như đang đưa vật cho phụ huynh — bong bóng thoại mọc ra từ hướng đó.
- Thêm vào cuối khối CHUNG: `Props are oversized glossy 3D objects (about as big as the character), slightly tilted toward the left, with one or two small matching floating pieces (coins, sparkles, a tiny lightning bolt) around the cluster. The character leans and reaches toward the empty left half as if handing the prop to the viewer.`

## Đợt 1 — mẫu (làm trước, master review)

| # | Tên file | Màn | Câu riêng (dán sau khối CHUNG) |
|---|---|---|---|
| 1 | `canh-cac-con.png` | Trang chủ Các con — mascot đón phụ huynh với giáo trình | `AiiRob stands beside a small stack of glossy colourful books, holding one open book up in one hand and waving with the other, cheerful welcoming face on its screen.` |
| 2 | `canh-tien-do.png` | Hồ sơ con / tiến độ — mascot leo bậc thang | `AiiRob climbs a short staircase of four glossy rounded steps in lavender, teal and mustard, one foot on the third step, one arm raised toward a small shiny star waiting on the top step, determined happy face.` |
| 3 | `canh-trong.png` | Trạng thái trống (chưa có con) — ngồi chờ, mời hành động | `AiiRob sits on the platform next to an empty small desk with a closed book and an empty chair, chin resting on one hand, patient sleepy face on its screen, a tiny glossy plus-sign bubble floating above the empty chair.` |
| 4 | `canh-hoc.png` | Màn Học trong app (bài học của con) — mascot cầm bảng giảng bài | `AiiRob holds a big glossy rounded mini whiteboard tilted toward the left with one hand, pointing at it with the other like a friendly teacher, an oversized glossy pencil leaning beside it, two tiny sparkles floating.` |
| 5 | `canh-diem.png` | Điểm thưởng — mascot ôm hũ xu | `AiiRob hugs a big glossy glass jar overflowing with shiny gold coins, a few coins popping out and floating up toward the left, proud happy face.` |

Trạng thái (vui · đợi · bối rối · ngủ · đang làm) dùng lại ảnh tư thế đã có (`docs/ANH-GEMINI.md`); thiếu ảnh nào sẽ bổ sung sau khi chốt phong cách. Clip khoảnh khắc lớn (tối đa vài clip) làm sau khi chốt.
