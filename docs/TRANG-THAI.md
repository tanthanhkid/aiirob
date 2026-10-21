# Kiểm kê trạng thái — app AiiRob (phụ huynh)

Nguyên tắc (Thanh 21/10, «The Psychology of Premium Apps»): premium = bằng chứng sản phẩm được chăm ở chỗ AI hay bỏ —
(1) mỗi bước của luồng chính: người dùng biết **vừa xảy ra gì**, **rút lại được**, **biết làm gì tiếp**; (2) cùng tình huống thì **cùng một mẫu**;
(3) **khoảnh khắc hỏng** thiết kế kỹ như màn thành công.

Năm trạng thái mỗi màn: **đang tải · trống · lỗi · mất mạng · thành công**. ✅ có đủ · ⚠️ có nhưng yếu · ❌ thiếu. Cột «Sửa ở» = PR xử lý.

## Hạ tầng chung (`mobile/src/lib/ui.tsx`, `api.ts`)

| Việc | Trước | Sau | Sửa ở |
|---|---|---|---|
| Mất mạng | ❌ giống mọi lỗi (chữ đỏ, mã `mat_mang` không màn nào đọc) | `useTai`/`useLam` trả `matMang`; màn tự tải lại mỗi 5 s; Rob «đợi»; câu nói rõ app sẽ tự làm lại | Premium 1 |
| Hàng đợi gửi lại | ❌ | `useLam(fn, {hangDoi})` cho thao tác đặt trạng thái (gửi lại vẫn một kết quả); cộng dồn thì không | Premium 1 |
| Lỗi không phải của máy chủ | ⚠️ «Có lỗi — thử lại» | «App gặp lỗi lạ khi làm việc này — thử lại; nếu vẫn vậy, nhắn AiiLab ở mục Hỗ trợ.» | Premium 1 |
| Máy chủ trả mã lạ | ⚠️ «Máy chủ trả lỗi 500» | «Máy chủ AiiRob đang trục trặc (mã N) — thử lại sau ít phút; nếu lặp lại, nhắn AiiLab…» | Premium 1 |
| Thử lại khi tải hỏng | ⚠️ vài màn chỉ có kéo-để-tải | `LoiThuLai` (có «Thử lại ngay» khi mất mạng) ở mọi màn tải dữ liệu | Premium 1 |
| Mở app khi mất mạng | ❌ giữ token nhưng hiện màn Chào như đã đăng xuất (`lib/phien.tsx`) | — | Premium 4 |

## Luồng chính

| Màn | Đang tải | Trống | Lỗi | Mất mạng | Thành công (biết gì đã xảy ra · rút lại · bước tiếp) | Sửa ở |
|---|---|---|---|---|---|---|
| Chào / Đăng nhập / Đăng ký `(khach)` | ✅ vòng quay ở nút | — | ✅ tại form | ⚠️→✅ câu mất mạng rõ | ⚠️ vào thẳng app, không lời chào | Premium 1 |
| Thêm con `them-con` | ✅ | — | ⚠️ tạo được một phần mà vẫn đứng ở màn, chỉ ghép chuỗi lỗi | ⚠️→✅ | ⚠️ quay lại không báo | Premium 3 (báo «Đã thêm Na, Bin» + tên lỗi) |
| Chọn khoá `tre/[id]/khoa` | ✅ vòng quay đúng dòng | ✅ + «Nhập mã lớp» | ✅ Thử lại | ⚠️→✅ | ⚠️ quay lại không báo; đổi khoá rút lại được bằng chọn lại | Premium 3 (toast «Đã đổi sang …» + Hoàn tác) |
| Hồ sơ con `tre/[id]` | ✅ | ✅ | ✅ Thử lại + kéo | ⚠️→✅ | ✅ vào lớp có nhãn | — |
| Học bài `tre/[id]/hoc` | ✅ Rob «đợi» khi gửi | ✅ chưa khoá / hết hạn có nút | ⚠️ gửi hỏng chỉ có chữ; `lech_buoc` 409 không có nút tải lại | ⚠️→✅ | ✅ chấm ngay, +điểm, Câu tiếp | Premium 4 (409 → nút «Mở lại bài») |
| Học lại từ đầu | — | — | — | — | ❌ một chạm, không xác nhận, không hoàn tác | Premium 3 (xác nhận rõ) |
| Hỏi Rob `tre/[id]/gia-su` | ✅ «Rob đang nghĩ…» | ✅ 3 câu gợi ý | ✅ bong bóng «chạm để gửi lại» | ⚠️→✅ | ✅ | — |
| Hết lượt hỏi Rob | — | — | ⚠️ «Còn x/y lượt tháng này», hết thì ô mờ; **không ngày làm mới** | — | — | Premium 2 (mẫu chung: «0/20 lượt · làm mới 01/11») |
| Gói hết hạn | — | — | ⚠️ màn học có cảnh + nút; Hỏi Rob/trả lời 402 chỉ chữ | — | — | Premium 2 (mẫu chung + nút Xem gói) |
| AI nhận xét hết lượt | — | — | ⚠️ «còn N lượt tháng này», không ngày làm mới | — | — | Premium 2 |
| Mua gói `goi` + `lib/mua-ios` | ✅ vòng quay đúng nút | ✅ «Sắp có» / «Chưa cần làm gì» | ⚠️ lỗi mua chỉ chữ; có «Hỏi AiiLab về gói» nhưng không kèm ngữ cảnh; không nói «chưa trừ tiền» | ⚠️→✅ | ✅ «Đã kích hoạt Premium cho cả nhà» + tải lại | Premium 4 (lỗi/huỷ: giữ nguyên, «chưa trừ tiền», Hỗ trợ kèm ngữ cảnh) |
| Chat Hỗ trợ `ho-tro` | ❌ không vòng quay lần đầu | ✅ lời chào | ⚠️ tải hỏng chỉ chữ; poll hỏng im lặng | ⚠️ | ✅ Đang gửi / Đã gửi / Đã xem; gửi hỏng chạm để gửi lại | Premium 4 |
| Tab Gia đình / Học | ✅ | ✅ | ✅ Thử lại + kéo | ⚠️→✅ | — | Premium 1 |
| Cài đặt | ⚠️ «…» thay tên | — | ⚠️→✅ Thử lại | ⚠️→✅ | — | Premium 1 |
| Học cùng ChatGPT/Claude `ket-noi` | ⚠️ thẻ ẩn tới khi tải xong | ✅ | ⚠️→✅ Thử lại | ⚠️→✅ | ✅ «Đã kết nối với …» | Premium 1 |
| Xoá tài khoản | ✅ | — | ✅ | ⚠️→✅ | ⚠️ đăng xuất luôn, không câu xác nhận đã xoá | Premium 3 |

## Thao tác phá

| Thao tác | Trước | Sau | Sửa ở |
|---|---|---|---|
| Đổi khoá | một chạm, không báo | toast «Đã đổi khoá cho Na sang …» + **Hoàn tác** 5 s (chọn lại khoá cũ; máy chủ giữ tiến độ khoá cũ) | Premium 3 |
| Học lại từ đầu | một chạm, máy chủ đặt lại vị trí, không API hoàn tác | **xác nhận rõ** (nói rõ lịch sử vẫn giữ, vị trí về ngày 1) | Premium 3 |
| Bỏ qua câu | sau 2 lần sai, ghi `bo_qua` 0 điểm | giữ (ý đồ sư phạm), chữ nói rõ «câu này 0 điểm, ôn lại sau» | Premium 3 |
| Xoá tài khoản | ô tích + nút đỏ; không hoàn tác (máy chủ xoá ngay) | giữ xác nhận; thêm màn «Đã xoá» trước khi về màn Chào | Premium 3 |
| Đăng xuất | hộp xác nhận | giữ | — |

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
