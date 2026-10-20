# Ảnh + clip Gemini cho app AiiRob (robot AiiRob làm lại 3D, kiểu Kree8)

Thanh 20/10/2026:
- **14:0x** — app phụ huynh AiiRob học phong cách Kree8 Studio (`~/OFFLINE_FILES/tro_ly/jobs/tham-khao/mobile-kree8*`). Robot hiện có làm lại kiểu 3D, cùng bộ với rùa Tíc của AiiControl.
- **14:1x, luật:** mascot, mặt nhân vật, đồ vật và hình hoạt ảnh **phải là ảnh/video tạo bằng Gemini**, KHÔNG vẽ bằng SVG/code. Code chỉ làm chuyển động nhẹ (nảy, mờ, trượt) trên ảnh có sẵn.

Danh sách: **12 ảnh + 4 clip, mascot trước.** Robot gốc (vector phẳng) ở `lp/robot-*.webp`; giữ nguyên hình dáng và màu, chỉ đổi cách dựng.

## Cách tạo (master làm trên Gemini)

1. **Tạo `rob-goc.png` trước, đính kèm `lp/robot-chao.webp`** để Gemini giữ đúng hình dáng. Chọn bản ưng nhất.
2. Mọi ảnh và clip sau: **đính kèm `rob-goc.png`**, dán khối **CHUNG** rồi dán câu riêng.
3. **Ảnh:** vuông 1024×1024, robot ở giữa, cao khoảng 75% khung.
   - **Nền trơn màu hồng tím `#FF00FF`.** Script tự tách nền này.
   - Không đổ bóng xuống sàn, không chữ.
4. **Clip:** Veo, khung **9:16**, 8 giây, nền `#FF00FF` đứng yên, camera đứng yên. Tải về bản 720p.
5. Lưu đúng tên file vào `mobile/assets/gemini/`, rồi chạy:
   ```bash
   python3 scripts/tach_nen_gemini.py mobile/assets/gemini
   ```
   Ảnh ra PNG nền trong, clip ra WebP động nền trong, cùng nằm trong `mobile/assets/gemini/ra/`.

### Khối CHUNG — dán trước mỗi câu

```
Using the attached image as the exact character reference, render the same friendly robot mascot "AiiRob": same
proportions, same colors, same screen face, same antenna.
Style: glossy 3D character render like a premium soft vinyl toy, smooth rounded forms, soft studio lighting with a
gentle top-left key light and a subtle rim light, glossy reflections on the dark face screen, small specular
highlights, clean and minimal, playful modern mobile-app mascot (similar to Kree8 Studio app mascots). No outlines.
Background: perfectly flat solid magenta #FF00FF, no gradient, no floor, no ground shadow. No text, no letters,
no numbers, no watermark.
```

## 12 ảnh — `mobile/assets/gemini/<tên>.png` (1024×1024)

| # | Tên file | Dùng ở | Câu riêng (dán sau khối CHUNG) |
|---|---|---|---|
| 1 | `rob-goc.png` | **Tạo đầu tiên, đính kèm `lp/robot-chao.webp`.** Màn Chào | `Turn the attached flat illustration into a 3D character. A small chibi robot: big rounded square head with a glossy dark navy (#0B1F3B) screen face showing two glowing cyan (#22D3EE) oval eyes and a small cyan smile; cream-white (#FFF6E5) rounded body and head shell; soft yellow (#FBBF24) ear pods on both sides; a short teal (#14B8A6) antenna stem topped with a glossy coral-orange (#FF6B5F) ball; teal collar; a small orange lightning-bolt badge on the chest. Short stubby arms and legs. Front three-quarter view, waving hello with one hand, cheerful.` |
| 2 | `chi.png` | Onboard, hướng dẫn | `Three-quarter view, one arm stretched out pointing at something off-frame with an open hand, screen face smiling with eyes looking toward the pointing direction, helpful.` |
| 3 | `hoc.png` | Chọn giáo trình, buổi học | `Holding an open glossy book with both hands, reading happily, a few small glowing sparkles rising from the pages, cyan eyes curved in joy.` |
| 4 | `nghi.png` | AI đang soạn nhận xét, đang xử lý | `One hand on the chin in a thinking pose, cyan eyes looking up to the side, a small glowing lightbulb floating above the antenna.` |
| 5 | `cho.png` | Đang tải, chờ | `Standing with both hands holding a small glossy orange hourglass in front of the chest, three small glowing cyan dots floating beside the head, patient smile.` |
| 6 | `xong.png` | Học xong buổi, thanh toán xong | `Jumping with both arms raised in celebration, screen face showing happy curved eyes and a big smile, glossy confetti in teal, orange and yellow around.` |
| 7 | `sao.png` | Thành tích, nhận xét tốt | `Proudly hugging a big shiny glossy yellow five-pointed star with both arms, star almost as big as the head, delighted face.` |
| 8 | `so-tay.png` | Báo cáo, nhận xét buổi, hồ sơ con | `Holding a small glossy clipboard with simple check marks (no readable text) and a pencil, ticking a box, focused cyan eyes.` |
| 9 | `qua.png` | Gói học, thanh toán | `Holding out a glossy gift box with a coral-orange ribbon toward the viewer with both hands, excited sparkling eyes.` |
| 10 | `ngu.png` | Hết giờ học hôm nay, nghỉ | `Sitting and dozing peacefully, screen face showing closed sleepy eyes, a small glossy crescent moon floating above the antenna.` |
| 11 | `trong-loi.png` | Chưa có dữ liệu, lỗi, mất mạng | `Scratching the head with one hand, screen face showing confused eyes, a small glossy orange question-mark shape floating above the antenna.` |
| 12 | `cung-rua.png` | Màn "AiiLab" / giới thiệu hai app (tuỳ dùng) | Đính kèm thêm `aiicontrol/mobile/assets/gemini/tic-goc.png`: `The robot AiiRob and the baby turtle mascot from the second attached image stand side by side, waving together, same glossy 3D style and lighting for both.` |

## 4 clip — `mobile/assets/gemini/<tên>.mp4` (Veo 9:16, 8 giây)

| # | Tên file | Dùng ở | Câu riêng (dán sau khối CHUNG, thêm câu "Animate:") |
|---|---|---|---|
| 1 | `clip-tho.mp4` | Màn Chào, màn trống — lặp mãi | `Animate: the robot floats in place with a gentle hover bob, blinks its cyan eyes twice, the antenna ball glows softly and pulses. Seamless loop, ends exactly like it starts. Static camera.` |
| 2 | `clip-chao.mp4` | Lần đầu mở app | `Animate: the robot waves hello three times, the screen face smiles wider, small happy bounce, returns to the starting pose. Static camera.` |
| 3 | `clip-xong.mp4` | Học xong, trả tiền xong | `Animate: the robot jumps with both arms up, glossy confetti bursts and falls, it lands and smiles at the viewer, returns to the starting pose. Static camera.` |
| 4 | `clip-nghi.mp4` | Đang soạn nhận xét / đang tải | `Animate: the robot taps its chin thinking, cyan eyes look left then right, a small lightbulb above the antenna flickers on and glows. Seamless loop. Static camera.` |

## Chỗ dùng

- Bảng màn → ảnh: `mobile/src/lib/linh-vat.ts`.
- Chuyển động bằng code (Reanimated): nảy khi hiện, thở nhẹ, mờ dần, trượt lên.
- Web cũng dùng được 12 ảnh này (thay cho `lp/robot-*.webp`) khi Thanh muốn đồng bộ.
