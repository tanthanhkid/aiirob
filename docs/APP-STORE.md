# Hồ sơ nộp App Store / TestFlight — AiiRob

App phụ huynh `mobile/` · bundle `vn.aiilab.aiirob` · version 1.0.0 (build 3, `mobile/app.json`) · iPhone (supportsTablet: false).
IAP: `docs/IAP-APPLE.md`. Hồ sơ nộp kho ChatGPT là việc khác (vault `AiiLab/AiiRob - hồ sơ nộp kho ChatGPT.md`).

## Thông tin trang App Store

| Mục | Nội dung |
|---|---|
| Tên (≤ 30) | **AiiRob: Gia sư AI cho con** |
| Phụ đề (≤ 30) | Học đúng giáo trình mỗi ngày |
| Danh mục | Chính: **Giáo dục** · Phụ: Gia đình (Lifestyle nếu không có) |
| Độ tuổi | Khai bảng câu hỏi tuổi của Apple theo thực tế (xem mục «Độ tuổi» bên dưới); đề xuất **13+**. KHÔNG đăng ký Kids Category (app dành cho phụ huynh, có đăng nhập, có mua hàng). |
| Từ khoá (≤ 100 ký tự, phẩy không cách) | `gia sư,học tiếng anh,học online,phụ huynh,giáo trình,bài tập,luyện nói,trẻ em,ai,học sinh` |
| URL hỗ trợ | https://aiirob.aiilab.vn/huong-dan (có hỏi-đáp + hotline 0707 678 469) — `curl` 200 (20/10) |
| URL quyền riêng tư | https://aiirob.aiilab.vn/quyen-rieng-tu — `curl` 200 (20/10) |
| URL tiếp thị (tuỳ chọn) | https://aiirob.aiilab.vn/ — 200 |
| Bản quyền | © 2026 AiiLab |

### Mô tả (nói với phụ huynh)

> AiiRob giúp bố mẹ cho con học đúng giáo trình mỗi ngày, ngay trên điện thoại hoặc máy tính bảng của gia đình.
>
> • Một tài khoản cho cả nhà: thêm tên các con, mỗi con một hồ sơ, khoá học và tiến độ riêng. Con không cần tài khoản.
> • Học ngay trong app: con làm bài nói, bài kiến thức, được chấm ngay từng câu và nhận điểm thưởng khi làm đúng.
> • Gia sư Rob: chưa hiểu bài thì con bấm «Hỏi Rob» — Rob giải thích đúng bài đang học, không nói hộ đáp án, không hỏi thông tin cá nhân.
> • Bố mẹ yên tâm: xem con học tới ngày mấy, lần học gần nhất, điểm thưởng; nhận xét tuần do AI tóm tắt (gói Premium).
> • Mã lớp của thầy cô: nhập cho từng con để vào lớp, giáo viên lớp thấy tiến độ.
> • Nhà đã dùng ChatGPT hoặc Claude? Con học tiếp trong đó cũng được, chung tiến độ với app (tuỳ chọn).
>
> AiiRob dành cho học sinh từ 13 tuổi, do phụ huynh quản lý tài khoản. Premium gia đình: một gói cho cả nhà (1–5 con giá chung; từ con thứ 6
> có bậc gói riêng), gia hạn tự động hằng tháng hoặc hằng năm qua Apple, huỷ bất cứ lúc nào trong Cài đặt → Apple ID → Đăng ký.
>
> Hỗ trợ: hotline 0707 678 469 · aiirob.aiilab.vn/huong-dan

(Không dùng chữ «trainer». Đổi giá/bậc thì sửa đoạn Premium cho khớp `docs/IAP-APPLE.md`.)

### Văn bản quảng bá (≤ 170, sửa được không cần duyệt lại)

> Con học đúng giáo trình mỗi ngày với gia sư Rob — chấm từng câu, điểm thưởng, bố mẹ xem tiến độ từng con.

## Độ tuổi — trả lời bảng câu hỏi theo đúng app

- Không bạo lực, không nội dung người lớn, không cờ bạc, không thuốc/rượu, không nội dung y tế/kinh dị.
- **Nội dung do AI tạo**: có — gia sư Rob (máy chủ gọi LLM: Gemini/OpenAI/Anthropic tuỳ cấu hình). Có luật an toàn trong prompt
  (`gia_su.LUAT`: chỉ dạy bài đang học, không nội dung xấu, không hỏi tên/địa chỉ/trường/số điện thoại, buồn/bị bắt nạt → nói với bố mẹ),
  giới hạn 500 ký tự/câu, giới hạn lượt/tháng; chưa có API kiểm duyệt riêng — khai đúng như vậy.
- **Không** duyệt web tự do (không WebView); link ngoài chỉ mở trình duyệt hệ thống (đăng nhập Google/Facebook, trang chính sách, Zalo hỗ trợ).
- **Không** chat giữa người dùng với nhau (chat Hỗ trợ là với nhân viên AiiLab).
- Có mua trong ứng dụng (subscription).

## App Privacy (nhãn quyền riêng tư)

**Theo dõi (Tracking): KHÔNG.** Không SDK quảng cáo/analytics/crash nào trong `mobile/package.json`, không IDFA, không ATT.

| Loại dữ liệu Apple | Thu? | Mục đích | Liên kết danh tính |
|---|---|---|---|
| Liên hệ — Tên | Có (tên phụ huynh; tên gọi các con do phụ huynh nhập) | Chức năng app | Có |
| Liên hệ — Email | Có (đăng nhập / Google / Facebook) | Chức năng app | Có |
| Liên hệ — Số điện thoại | Có nếu đăng ký bằng SĐT | Chức năng app | Có |
| Định danh — User ID | Có (ID tài khoản, mã liên kết Apple/Google/Facebook) | Chức năng app | Có |
| Nội dung người dùng — Khác | Có: câu trả lời bài tập, tối đa 60 tin hỏi gia sư Rob mỗi khoá, tin nhắn chat Hỗ trợ | Chức năng app | Có |
| Mua hàng — Lịch sử mua | Có (giao dịch App Store: mã giao dịch, hạn gói; chuyển khoản web SePay) | Chức năng app | Có |
| Dữ liệu sử dụng — Tương tác sản phẩm | Có (tiến độ học, ngày học, điểm thưởng) | Chức năng app; cá nhân hoá (gợi ý bài, nhận xét tuần) | Có |
| Vị trí, danh bạ, ảnh, sức khoẻ, tài chính cá nhân, lịch sử duyệt web, chẩn đoán | **Không** | — | — |

Ghi chú khai: câu hỏi gửi nhà cung cấp AI không kèm tên thật của con (`gia_su._an_ten`); dữ liệu lưu ở Vercel + Upstash (Singapore); xoá tài
khoản trong app (Cài đặt → Xoá tài khoản → `POST /api/m/xoa-tai-khoan`) xoá hồ sơ con, tiến độ, điểm, lịch sử hỏi Rob, gói App Store.
Nguồn: trang `/quyen-rieng-tu` (`trang_phu.QUYEN_RIENG_TU`).

## Ghi chú cho người duyệt Apple (App Review Information)

- **Tài khoản demo** (tạo trên PROD bằng luồng đăng ký thường của app, 20/10/2026):
  - Đăng nhập: `demo.apple@aiilab.vn`
  - Mật khẩu: [ở file ngoài git — `D:\CaNhan\bi-mat\app-review-demo.txt` trên PC; master dán vào ô Password của App Store Connect]
  - Có sẵn 2 con: **Minh** (khoá «Tiếng Nhật sơ cấp — Mẫu câu với thể Te», JA-TE-01) và **Lan** (khoá «German A1–C1», DE-350).
- **Ghi chú (dán vào Notes):**

> AiiRob is a learning app for families. The parent signs in (demo account above already has two children, Minh and Lan, each with a
> course selected). Tap the «Học» tab → tap a child's name to start the lesson; answers are graded instantly. «Hỏi Rob» opens the AI tutor
> (server-side LLM, lesson-scoped, with safety rules; limited questions per month). Premium is an auto-renewable family subscription bought
> with In-App Purchase on the «Gói» screen (Settings/Plans); «Khôi phục giao dịch» restores purchases. Account deletion: Cài đặt → Xoá tài
> khoản. Contact: +84 707 678 469.

- Nếu bản nộp chưa bật IAP (`IAP_IOS` tắt) thì màn Gói hiện «Sắp có»/«Đang miễn phí» — không có nút mua, không link trả tiền ngoài app.

## TestFlight — «What to Test»

> Bản thử AiiRob cho phụ huynh. Nhờ thử:
> 1. Đăng ký bằng email/SĐT (hoặc Apple/Google/Facebook), thêm 1–2 con, chọn khoá cho từng con.
> 2. Tab Học → chạm tên con → làm vài câu; xem chấm điểm, điểm thưởng, thanh tiến độ.
> 3. Bấm «Hỏi Rob» hỏi một câu về bài đang học; xem số lượt còn lại.
> 4. Hồ sơ con: xem ngày đang học, đổi khoá, nhập mã lớp (nếu có).
> 5. Màn Gói: xem bảng giá; nếu IAP đã bật thì mua bằng Apple ID Sandbox, rồi thử «Khôi phục giao dịch».
> 6. Nút Hỗ trợ (Cài đặt): gửi một tin; Cài đặt → Xoá tài khoản (dùng tài khoản thử).
> Báo lỗi: chụp màn hình + gửi trong Hỗ trợ hoặc Zalo 0707 678 469.

## Ảnh / video cần (Mac tạo — chụp simulator)

| Tệp | Cảnh | Kích thước |
|---|---|---|
| `store/ios/6.9-1-trang-chu.png` | Tab Gia đình: 2 con, tiến độ | 1320×2868 (iPhone 6.9") |
| `store/ios/6.9-2-hoc.png` | Trang học: câu hỏi + chấm đúng + điểm thưởng | 1320×2868 |
| `store/ios/6.9-3-hoi-rob.png` | Hỏi Rob: 2–3 bong bóng | 1320×2868 |
| `store/ios/6.9-4-ho-so-con.png` | Hồ sơ con: vòng tiến độ ngày, nút Học ngay | 1320×2868 |
| `store/ios/6.9-5-goi.png` | Màn Gói Premium gia đình | 1320×2868 |
| `store/ios/6.5-*.png` | cùng 5 cảnh | 1284×2778 (iPhone 6.5", nếu ASC còn đòi) |

## Việc còn thiếu trước khi nộp

- [x] `mobile/eas.json` (mục «Build bằng EAS» dưới đây); còn thêm `ascAppId` sau khi tạo app trên App Store Connect.
- [ ] Tạo app trên App Store Connect, sản phẩm IAP + bậc giá (`docs/IAP-APPLE.md`), URL Notifications V2.
- [ ] Bật `IAP_IOS=1` + công tắc thu tiền trên PROD khi muốn bán; chưa bật thì app miễn phí.
- [ ] Ảnh chụp màn hình (bảng trên).
- [x] **Guideline 4.8 (Login Services)**: đã có **Sign in with Apple** trong app iOS (nút «Tiếp tục với Apple» đứng đầu,
  `mobile/src/lib/dang-nhap-apple.tsx`). Máy chủ (`dang_nhap_apple.py`, `POST /api/m/oauth/apple`) kiểm identity token bằng khoá công
  khai của Apple (JWKS `https://appleid.apple.com/auth/keys`): chữ ký RS256, `iss`, `aud` = `vn.aiilab.aiirob`, `exp`/`iat`, `nonce`
  (SHA-256 của nonce app sinh, mỗi nonce dùng một lần). Không cần khoá/secret nào. Liên kết qua `kho.dang_nhap_mxh("apple", …)` — cùng
  luật gộp email đã xác minh như Google/Facebook; không chia sẻ email thì tài khoản khoá «ap.<id>». Email ẩn danh
  `@privaterelay.appleid.com`: muốn gửi thư tới đó phải đăng ký tên miền gửi thư ở Sign in with Apple for Email Communication.
- [ ] Bật capability **Sign in with Apple** cho App ID `vn.aiilab.aiirob` trên Apple Developer — Thanh làm (`app.json` đã có `usesAppleSignIn`).
- [ ] Thu hồi token Apple (/auth/revoke) — làm nếu reviewer đòi, cần khoá Sign in with Apple do master tạo. (5.1.1(v): xoá tài khoản đã xoá
  liên kết Apple trong AiiRob; AiiRob không giữ refresh token nào của Apple.)

## Build bằng EAS (`mobile/eas.json`)

Có dự định build qua EAS: app dùng `expo-iap` (native) nên không chạy trong Expo Go, PC không có Xcode, và Android cũng build từ cùng
dự án Expo này. `eas.json` chỉ là cấu hình, không chứa khoá; chạy lệnh cần đăng nhập tài khoản Expo của AiiLab (`npx eas-cli@latest login`),
việc này do Thanh/Mac làm, PC không tự tạo tài khoản hay token.

| Hồ sơ | Dùng cho | Lệnh |
|---|---|---|
| `preview` | bản cài nội bộ: Android ra `.apk`, iOS ad-hoc (cần đăng ký UDID máy thử) | `npx eas-cli@latest build -p android --profile preview` |
| `production` | TestFlight / App Store, Google Play (`.aab`); số build tự tăng trong `app.json` (`appVersionSource: local`) | `npx eas-cli@latest build -p ios --profile production` (Mac có thể thêm `--local`) |
| submit `production` | đẩy bản build lên App Store Connect | `npx eas-cli@latest submit -p ios --profile production` |

`ascAppId` chưa ghi vì app chưa tạo trên App Store Connect — tạo xong thì thêm `"ios": { "ascAppId": "<số app>" }` vào `submit.production`
(không có thì `eas submit` hỏi). `EXPO_PUBLIC_API` mặc định trỏ máy chủ thật (`src/lib/api.ts`), không cần đặt trong `eas.json`.
