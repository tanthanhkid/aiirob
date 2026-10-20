# In-App Purchase Apple (StoreKit 2) — AiiRob

Master 20/10: IAP thật, **không cần khoá API App Store Connect** — máy chủ tự xác minh chữ ký JWS (cùng cách aiicontrol `docs/IAP-APPLE.md`).

## Sản phẩm — một nhóm subscription «AiiRob Premium gia đình», dưới app `vn.aiilab.aiirob`

| Product id | Loại | Số con | Giá | Thời hạn |
|---|---|---|---|---|
| `vn.aiilab.aiirob.thang` | Auto-Renewable Subscription | 1–5 | 59.000đ | 1 tháng |
| `vn.aiilab.aiirob.nam` | Auto-Renewable Subscription | 1–5 | 590.000đ | 1 năm |
| `vn.aiilab.aiirob.thang.c6` … `.c10` | Auto-Renewable Subscription | 6 … 10 | 59.000đ + 25.000đ × (số con − 5) | 1 tháng |
| `vn.aiilab.aiirob.nam.c6` … `.c10` | Auto-Renewable Subscription | 6 … 10 | 590.000đ + 25.000đ × 12 × (số con − 5) | 1 năm |

Bảng sinh từ cấu hình thu tiền (`iap_apple.bang_san_pham()`; giá app `gia_app_thang`/`gia_app_nam`, phụ thu app = `gia_con_them` +
`them_app_phan_tram`%). Đổi giá ở /admin thì phải đổi cả giá trên App Store Connect.

**Vì sao phụ thu con thứ 6+ là các BẬC subscription cùng nhóm** (đơn giản nhất): một lần mua, Apple tự gia hạn và tự xử lý nâng/hạ bậc khi
nhà thêm/bớt con; máy chủ chỉ cần bảng ánh xạ product id → kỳ hạn. Consumable «phụ thu một con một tháng» thì phụ huynh phải mua lại tay
mỗi tháng và máy chủ phải đếm tín dụng từng con. Nhà trên 10 con: app không bán (`sanPham` = null) — liên hệ AiiLab, quản trị gia hạn tay.
App chọn bậc theo số con hiện có (`GET /api/m/goi` → `sanPham: {thang, nam}`).

## Luồng

1. App mua → `purchaseToken` (JWS signedTransaction) → `POST /api/m/goi/iap {signedTransaction}`; «Khôi phục giao dịch» gửi lại từng cái.
2. `apple_jws.xac_minh_jws`: ES256, chuỗi `x5c` nối tới **Apple Root CA G3 ghim cứng** (kiểm vân tay SHA-256 lúc nạp module), không tin gốc
   trong `x5c`, trung gian là CA + OID `1.2.840.113635.100.6.2.1`, lá có OID `1.2.840.113635.100.6.11.1`, chuỗi còn hạn, chữ ký đúng. Không có
   biến môi trường nào đổi gốc; gốc giả chỉ truyền qua tham số `goc` trong test.
3. `iap_apple.nhan_giao_dich`: bundle `vn.aiilab.aiirob`, sản phẩm đúng bảng, Auto-Renewable. `originalTransactionId` gắn MỘT phụ huynh
   (`iap_lien_ket/<id>.json`, SET NX); nhà khác → 409 `iap_da_gan`. Ghi `iap_apple/<chủ>.json` theo transactionId; hạn gói gia đình
   (`thu_tien.trang_thai_gd` / `trang_thai`) = max(gói SePay, gói cũ theo con, **gói App Store**).
4. **Chặn phát lại sau hoàn tiền**: giao dịch đã có `revocationDate` thì không bao giờ nới hạn lại; chưa thu hồi thì hạn chỉ tăng.
5. Notifications V2 → `POST /api/apple/thong-bao {signedPayload}`: xác minh `signedPayload` và `signedTransactionInfo` bên trong, ghi lại theo
   giao dịch (gia hạn/hết hạn/hoàn tiền/thu hồi). Chuỗi chưa gắn phụ huynh → bỏ qua.
6. Xoá tài khoản (`kho.xoa_tk_ph`) xoá gói App Store và gỡ liên kết originalTransactionId ⇒ Apple ID đó dùng lại được cho tài khoản mới.

## Bật

- Env `IAP_IOS=1` (mặc định tắt: `goi/iap` và `/api/apple/thong-bao` trả 503). Chặn học khi hết hạn vẫn theo công tắc thu tiền
  (`thu_tien.dang_thu`).
- App Store Connect → App Information → App Store Server Notifications, Production **và** Sandbox:
  `https://aiirob.aiilab.vn/api/apple/thong-bao`, **Version 2**. Không cần khoá API / shared secret.
- Thư viện mới: `cryptography>=43` (requirements.txt).

## Quyết định: nhận giao dịch Sandbox trên máy chủ thật

Như aiicontrol: người duyệt Apple và TestFlight mua bằng Sandbox trên bản trỏ vào máy chủ thật (có thể bằng tài khoản khác tài khoản demo);
giao dịch sandbox vẫn do Apple ký nên không giả được; gói sandbox tự dừng sau vài lần gia hạn nhanh. `moiTruong` trả về để soi.

## Test

`test_iap_apple.py` với chuỗi chứng chỉ GIẢ `test_fixtures/apple_gia/` (cùng bộ với aiicontrol; khoá riêng là khoá giả chỉ dùng test).
