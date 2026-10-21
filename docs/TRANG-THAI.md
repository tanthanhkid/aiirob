# Kiểm kê trạng thái — app AiiRob (phụ huynh)

Nguyên tắc (Thanh 21/10, «The Psychology of Premium Apps»): premium = bằng chứng sản phẩm được chăm ở chỗ AI hay bỏ —
(1) mỗi bước của luồng chính: người dùng biết **vừa xảy ra gì**, **rút lại được**, **biết làm gì tiếp**; (2) cùng tình huống thì **cùng một mẫu**;
(3) **khoảnh khắc hỏng** thiết kế kỹ như màn thành công.

Năm trạng thái mỗi màn: **đang tải · trống · lỗi · mất mạng · thành công**. ✅ có đủ · ⚠️ có nhưng yếu · ❌ thiếu. Cột «Sửa ở» = PR xử lý.

## Hạ tầng chung (`mobile/src/lib/ui.tsx`, `api.ts`)

Cột «Trước» giữ lại để thấy đã đổi gì; «Bây giờ» là trạng thái trên `main` (rà lại 21/10 bằng mã + `scripts/pha.mjs`).

| Việc | Trước | Bây giờ | PR |
|---|---|---|---|
| Mất mạng | ❌ giống mọi lỗi | ✅ `useTai`/`useLam` trả `matMang`; màn tự tải lại mỗi 5 s; Rob «đợi»; câu nói rõ app sẽ tự làm lại | #196 |
| Hàng đợi gửi lại | ❌ | ✅ `useLam(fn, {hangDoi})` cho thao tác đặt trạng thái; cộng dồn thì không | #196 |
| Lỗi không phải của máy chủ / mã lạ | ⚠️ «Có lỗi — thử lại», «Máy chủ trả lỗi 500» | ✅ câu nói rõ chuyện gì + làm gì tiếp (`cauLoi`) | #196 |
| Thử lại khi tải hỏng | ⚠️ vài màn chỉ có kéo-để-tải | ✅ `LoiThuLai` (có «Thử lại ngay» khi mất mạng) ở mọi màn tải dữ liệu | #196 |
| Mở app khi mất mạng | ❌ giữ token nhưng hiện màn Chào như đã đăng xuất | ✅ màn «Chưa kết nối được mạng», tự vào app khi có mạng (`pha.mjs`) | #199 |

## Luồng chính

| Màn | Trước | Bây giờ | PR |
|---|---|---|---|
| Chào / Đăng nhập / Đăng ký `(khach)` | ⚠️ vào thẳng app, không lời chào | ✅ có Apple/Google/Facebook; tài khoản mới vào «Rob đang chờ học trò» + Thêm con (lời chào + bước tiếp), đã có con thì «Chào <tên>!» | #196, #204 |
| Thêm con `them-con` | ⚠️ tạo được một phần mà chỉ ghép chuỗi lỗi | ✅ «Đã thêm Na, Bin. Chưa thêm được: …», ô chỉ còn tên chưa thêm | #198 |
| Chọn khoá `tre/[id]/khoa` | ⚠️ quay lại không báo | ✅ toast «Đã đổi khoá của Na sang …» + Hoàn tác 5 s (`pha.mjs`) | #198 |
| Hồ sơ con `tre/[id]` | ✅ | ✅ mất mạng giữa luồng tự tải lại (`pha.mjs`) | #196 |
| Học bài `tre/[id]/hoc` | ⚠️ gửi hỏng chỉ chữ; `lech_buoc` 409 không có nút | ✅ 409 → nút «Mở lại bài»; gói hết hạn có ngày + «Xem gói học» | #199, #200 |
| Học lại từ đầu | ❌ một chạm, không xác nhận | ✅ hộp xác nhận nói rõ lịch sử vẫn giữ, vị trí về ngày 1 | #198 |
| Bỏ qua câu | ⚠️ chỉ có nút | ✅ dưới nút: «câu này không được điểm, Rob sẽ cho con gặp lại câu này ở buổi sau» (đúng máy chủ: câu bỏ qua không tính đã qua) | PR này |
| Hỏi Rob `tre/[id]/gia-su` | ✅ | ✅ | — |
| Hết lượt hỏi Rob | ⚠️ không ngày làm mới | ✅ `TinhTrang` «0/20 lượt · Làm mới ngày 01/11» theo ngày máy chủ + Xem gói Premium | #197, #200 |
| Gói hết hạn | ⚠️ Hỏi Rob / trả lời 402 chỉ chữ | ✅ «Premium hết hạn ngày dd/mm» + nút Xem gói ở màn học và Hỏi Rob | #197, #200 |
| AI nhận xét hết lượt | ⚠️ không ngày làm mới | ✅ máy chủ trả `lamMoi` | #200 |
| Mua gói `goi` + `lib/mua-ios` | ⚠️ lỗi chỉ chữ, không nói «chưa trừ tiền» | ✅ lỗi/huỷ: «Apple chưa trừ tiền, gói giữ nguyên» + Hỗ trợ kèm ngữ cảnh | #199 |
| Chat Hỗ trợ `ho-tro` | ❌ không vòng quay lần đầu; ⚠️ poll hỏng im lặng | ✅ vòng quay + Thử lại khi tải hỏng; poll hỏng hiện «Đang mất kết nối — tin trả lời mới sẽ hiện khi có mạng lại» | #199, PR này |
| Tab Gia đình / Học | ✅ | ✅ màn trống + lần đầu dùng có lời mời hành động | #196, #207 |
| Cài đặt | ⚠️ «…» thay tên khi đang tải | ✅ «Đang tải…» / «Chưa tải được tên» + Thử lại | PR này |
| Học cùng ChatGPT/Claude `ket-noi` | ⚠️ thẻ ẩn tới khi tải xong | ✅ vòng quay khi đang tải | PR này |
| Xoá tài khoản | ⚠️ đăng xuất luôn, không câu xác nhận đã xoá | ✅ liệt kê đủ cái bị xoá, nhắc huỷ gói App Store, «Đã xoá tài khoản»; máy chủ xoá thật | #205 |

## Thao tác phá

| Thao tác | Bây giờ | PR |
|---|---|---|
| Đổi khoá | toast + **Hoàn tác** 5 s (chọn lại khoá cũ; máy chủ giữ tiến độ khoá cũ) | #198 |
| Học lại từ đầu | **xác nhận rõ** (lịch sử vẫn giữ, vị trí về ngày 1) | #198 |
| Bỏ qua câu | giữ (ý đồ sư phạm, chỉ sau 2 lần sai), chữ nói rõ hệ quả | PR này |
| Xoá tài khoản | ô tích + nút đỏ; không hoàn tác (máy chủ xoá ngay); hộp «Đã xoá» | #205 |
| Đăng xuất | hộp xác nhận | — |

**Còn mở:** chỉ ảnh mascot cảnh riêng (bảng dưới — chờ master tạo bằng Gemini).

## Chỗ cần ảnh mascot mới (master tạo bằng Gemini — không tự vẽ, không SVG)

Hiện có đủ tư thế «đợi» (`cho`) và «bối rối» (`trong-loi`) cho báo lỗi/mất mạng. Cảnh riêng nên có thêm:

| Tệp đề xuất | Cảnh | Dùng ở |
|---|---|---|
| `canh-mat-mang.png` | Rob cầm cột sóng điện thoại chờ tín hiệu, mặt bình tĩnh | thẻ mất mạng toàn màn |
| `canh-thanh-toan-loi.png` | Rob cầm thẻ/hoá đơn, mặt trấn an («chưa trừ tiền») | lỗi / huỷ IAP |
| `canh-het-luot.png` | Rob ngồi cạnh đồng hồ cát / lịch tháng | hết lượt hỏi Rob / AI nhận xét |

## G. «Cố tình phá» tự động — `mobile/scripts/pha.mjs`

Chạy bản web export trong một Chrome headless riêng (hồ sơ tạm), chặn mọi lời gọi `/api/m` bằng CDP `Fetch` và trả dữ liệu giả theo
kịch bản — không gọi máy chủ thật (cùng cách aiicontrol):

```sh
cd mobile
EXPO_PUBLIC_API=http://localhost:8091 npx expo export --platform web --output-dir /tmp/web-pha
node scripts/pha.mjs /tmp/web-pha
PHA_RONG=320 node scripts/pha.mjs /tmp/web-pha   # máy nhỏ nhất, kiểm thêm chữ/nút không tràn ngang (27/27)
```

| Kịch bản | Kiểm | Kết quả (21/10) |
|---|---|---|
| Mở app khi mất mạng (đang có phiên) | màn chờ mạng, không về Đăng nhập; có mạng lại tự vào app | đạt |
| Danh sách trống | Gia đình có «Thêm con»; tab Học «Chưa có con nào…» | đạt |
| Mất mạng giữa luồng (điều hướng trong app) | hồ sơ con «Mất kết nối mạng» + Thử lại ngay; có mạng lại tự tải | đạt |
| Hết lượt hỏi Rob | «0/20 lượt», «Làm mới ngày 01/11» (ngày máy chủ), Xem gói Premium | đạt |
| Đổi khoá + Hoàn tác | toast «Đã đổi khoá của Na sang …»; Hoàn tác gửi lại khoá cũ | đạt |
| Thanh toán lỗi (web/Android, máy chủ 503) | báo rõ lý do + «Hỏi AiiLab về gói» | đạt |
| Gói đã hết hạn | «Premium hết hạn ngày 12/10» + Xem gói học | đạt |

**Chưa kiểm được trên web:** luồng IAP iOS (expo-iap cần native — kiểm trên TestFlight với Apple ID Sandbox).

## H. Checklist 25 mục (`docs/UI-FOUNDATIONS.md`) cho các màn sửa ở Premium 1–4 (21/10)

Phạm vi: phần mới của #196–#199 — màn chờ mạng lúc mở app (`_layout.tsx` `ChoMang`), `BaoLoi`/`LoiThuLai` (mất mạng / lỗi),
`TinhTrang` (hết lượt Rob, gói hết hạn), toast «Hoàn tác» (`useHoanTac`, đổi khoá), hộp xác nhận «Học lại từ đầu», thêm con báo
từng phần, lỗi mua gói (`mua-ios`), chat Hỗ trợ. Số đo tương phản tính bằng công thức WCAG trên token `M`.

| # | Mục | Kết quả |
|---|---|---|
| 1 | Thang cỡ chữ | đạt — chỉ 12/14/16/20 (Rob 40/48/160 là cỡ ảnh) |
| 2 | Line-height | đạt — `Chu` tự đặt 1.5 (≤16) / 1.4 (20) |
| 3 | Dòng đọc, balance/pretty | không áp được — RN không có `text-wrap`; câu ngắn 1–2 dòng ở 320–390pt |
| 4 | Số tabular | đạt — huy hiệu «0/20 lượt», «Làm mới ngày 01/11» |
| 5 | Khoảng cách 4/8, padding 16 | đạt — gap 4/8/12/16, padding 12/16/24 |
| 6 | Một CTA chính | đạt — ChoMang một nút «Thử lại ngay»; lỗi tải một nút Thử lại; lỗi mua một nút Hỗ trợ kèm ngữ cảnh |
| 7 | Nhấn bằng đậm/màu | đạt — huy hiệu đậm 12, câu thường 14, mốc ngày xám 12 |
| 8 | Màu từ token | đạt — không hex mới, mọi màu từ `M` |
| 9 | Tương phản | đạt — chữ toast 16.5:1, «Hoàn tác» `chinhSang` trên `chu` 4.96:1, huy hiệu 14.6:1, mốc ngày 7.7:1, BaoLoi 14.4:1, ChoMang phụ 7.4:1 |
| 10 | Không chỉ bằng màu | đạt — lỗi có ✗ + Rob «bối rối»; mất mạng có Rob «đợi» + chữ |
| 11 | Biểu mẫu | đạt — lỗi thêm con dưới ô, `accessibilityRole="alert"` + live region |
| 12 | Chiều cao control | đạt cho phần mới (Hoàn tác 44). `Nut` 52 có từ trước Premium — ngoài phạm vi |
| 13 | Vùng chạm | đạt — Hoàn tác 44×44 + `hitSlop` 4 (thêm ở H) |
| 14 | Modal đóng được | đạt — «Học lại từ đầu» là `Alert` hệ thống có «Huỷ» (Android Back đóng) |
| 15 | Focus / role | đạt — alert/summary/button đủ nhãn |
| 16 | Trạng thái hai kênh, đủ 5 trạng thái | đạt — `pha.mjs` 20/20 |
| 17 | Phản hồi nhấn | **trượt → đã sửa**: «Hoàn tác» chỉ mờ đi; nay co 0.97 bằng spring + mờ nhẹ (`NutHoanTac`). Haptic: app chưa có `expo-haptics`, không thêm thư viện cho một nút phụ |
| 18 | Hoạt cảnh spring, 120/200/320 | **trượt → đã sửa**: toast hiện/tắt cụt; nay `FadeInDown` 200 ms / `FadeOutDown` 120 ms. `setTimeout` chỉ hẹn 5 giây Hoàn tác, không xếp hoạt cảnh |
| 19 | Reduce motion | đạt — Reanimated tự bỏ hoạt cảnh; `NutHoanTac` kiểm `useReducedMotion` |
| 20 | Kéo/vuốt | không có thao tác kéo mới |
| 21 | Bo góc | đạt — toast 16, BaoLoi 12 (padding 12), thẻ 24, huy hiệu 999 |
| 22 | Độ cao lớp, z-index | **trượt → đã sửa**: lớp toast không có z theo bảng; nay `Z = {base 0, sticky 10, dropdown 20, modal 30, toast 40}`, toast dùng `Z.toast`. Dark mode: app chưa có — ngoài phạm vi |
| 23 | Ảnh | đạt — dùng ảnh Rob có sẵn, không đụng ảnh mascot |
| 24 | Căn quang học | đạt — toast padding trái 16 / phải 8 cho nút chữ |
| 25 | Máy nhỏ, cỡ chữ 200%, nội dung dài | một phần: `PHA_RONG=320 node scripts/pha.mjs …` **27/27** (chữ/nút không tràn, trang không cuộn ngang; ảnh Rob góc cố ý chờm mép). Cỡ chữ hệ thống 200% và máy thật: cần máy Mac/TestFlight |

## B. Màn trống / lần đầu dùng — lời mời hành động cho các tab chính (21/10)

| Tab | Chưa có con | Có con, lần đầu |
|---|---|---|
| Các con (Gia đình) | «Rob đang chờ học trò» + **Thêm con** (đã có) | mỗi con một nút bước tiếp: **Chọn khoá cho <tên>** / **Nhập mã lớp cho <tên>** / **<tên> học ngay** (đã có) |
| Học | «Chưa có con nào…» + **Thêm con** (đã có) | trước: chữ xám «Chưa chọn khoá» → nay chữ nhấn **Chọn khoá để bắt đầu học** / **Nhập mã lớp để có khoá học** (chạm đi đúng màn); chưa học buổi nào → «<khoá> · **Chạm để học buổi đầu**» |
| Cài đặt | — (luôn có nội dung) | — |

Kiểm: `pha.mjs` kịch bản «Danh sách trống» + «Lần đầu dùng» — 24/24 (390pt), 32/32 (`PHA_RONG=320`).
