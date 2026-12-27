# App di động phụ huynh AiiRob (`mobile/`)

Phụ huynh dùng app di động (Expo, React Native) cùng web `/phu-huynh`. **Từ 20/10/2026 con học NGAY TRONG APP** (trang Học +
gia sư Rob, đặc tả `docs/HOC-TRONG-APP.md`); học trong ChatGPT/Claude qua MCP vẫn giữ nhưng là tuỳ chọn phụ ("Học cùng ChatGPT/Claude").
Máy chủ gọi AI ở hai chỗ: gia sư trong app (`gia_su.py`, giả lập khi thiếu khoá) và AI nhận xét tuần (`ai_danh_gia.py`, Premium).

## API (`api_m.py`, đường `/api/m/*`)

Mọi lệnh trả JSON, khoá camelCase, `Cache-Control: no-store`. Lỗi: `{"error": <mã>, "message": <câu tiếng Việt>}` + mã HTTP đúng.
Gắn trong `server.py` cùng nhóm `/phu-huynh` (chỉ chạy khi có `BASE_URL` + `BI_MAT`, như web phụ huynh).

| Nhóm | Đường |
|---|---|
| Không cần đăng nhập | `GET cau-hinh` · `POST dang-nhap {dinhDanh, mk}` · `POST dang-ky/gui-ma {email}` → `POST dang-ky/xac-nhan {email, ma, mk, ten?}` · `POST dang-ky {ten, dinhDanh, mk}` (app bản cũ, chỉ SĐT) · `POST oauth/doi {ma, verifier}` |
| Tài khoản | `GET toi` · `POST dang-xuat` · `POST xoa-tai-khoan {dongY:true}` |
| Gia đình, con | `GET gia-dinh` · `POST con {ten}` · `POST con/:id/khoa {ma, chiThem?}` · `POST con/:id/khoa/ngung {ma}` · `POST con/:id/ho-so {ten?, avatar?}` · `POST con/:id/lop {maLop}` · `GET/POST con/:id/aiigrow {ma}` |
| Gói | `GET goi` · `POST goi/iap` (chưa bật, 503 `chua_bat`) |
| Giọng nói (AIVE, #228) | `POST giong/doc {conId, nguon: rob\|mau\|de, checkpointId?}` → `{url, cache}` (app không gửi câu: máy chủ lấy câu từ bước con đang học, lời Rob đã thay tên thật bằng «con») · `GET|HEAD giong/am/<hmac>.mp3` (không cần token, chỉ bản đã cache, tên = HMAC(BI_MAT) nên không tự tính được từ câu; có `Range`) · `POST giong/nghe?ngonNgu=vi\|en\|ja\|de…` thân = byte ghi âm (`content-type: audio/mp4\|webm\|wav\|mpeg`, ≤ 2 MB) → `{chu}` — xem mục «Giọng nói AIVE» |
| Học trong app | `GET con/:id/hoc` · `POST con/:id/hoc/tra-loi {nodeId, checkpointId?, traLoi \| boQua \| xongNgay \| hocLai}` · `POST con/:id/hoc/hoi {noiDung}` · `GET con/:id/hoc/hoi` — xem `docs/HOC-TRONG-APP.md` |

Hình dạng trả về:
- `cau-hinh` → `{oauth:["google","facebook"], thuTien, web, mcp, aiDanhGia, giaSu:{bat, giaLap}, giongNoi:{bat}}`. `oauth` = nhà nào đã có env (cùng luật `dang_nhap_mxh.bat`).
- `dang-nhap`, `dang-ky`, `oauth/doi` → `{token, moi, ph:{id, ten, tenGoi, tenDangNhap}}` (`moi` = tài khoản vừa tạo).
- `toi` → `{ph, ketNoi:{daKetNoi, client}, soCon}`. `ketNoi` = đã nối trợ lý AI chưa (như màn onboard).
- `gia-dinh` → `{con:[{id, ten, lop:[{ma,ten}], chon, hien, khoa:[KHOA], lanCuoi, cauHoc, goi}]}`;
  KHOA = `{ma, ten, ngay, soNgay, ngayXong, daHoc, xong, lanCuoi, mon:{ma,ten}|null, tuoiTu, tuoiDen, phutBuoi}` (`mon` = nhóm của khoá; ba số tuổi / phút do AiiLab nhập ở `/admin` › Thông tin, chưa nhập = `null`, không suy từ `doi_tuong` — #331; `daHoc` = con đã trả lời ít nhất một câu, trong app hay qua trợ lý AI; `ngayXong` = số buổi đã xong, dùng cho thanh tiến độ — #292); `hien` = KHOA đang chọn hoặc null; `cauHoc` = câu dán vào trợ lý AI
  (null khi chưa chọn khoá); `goi` = `{trangThai, han, den, conNgay, mien}` khi đang thu tiền, không thì null.
- `con` → `{moi:[{id,ten}], loi:[str]}` (nhập «Na, Bin» được; trùng tên/quá 6 hồ sơ nằm ở `loi`). Chỉ 400 khi không thêm được ai.
- `con/:id/khoa` → `{ok, bao, ma, dangHoc:[mã]}`. #275: **thêm** khoá vào danh sách khoá đang học của đúng con đó (đã có thì thôi, không lỗi; không đổi con đang học trong trợ lý). Mặc định cũng đặt làm khoá học gần nhất (app bản cũ dùng đường này để «đổi khoá»); `chiThem: true` = chỉ thêm.
- `con/:id/khoa/ngung {ma}` → `{ok, dangHoc}`. Bỏ khoá khỏi danh sách; **tiến độ giữ nguyên**, thêm lại là học tiếp. Không có trong danh sách = không lỗi.
- **Nhiều khoá (#275):** `gia-dinh` có thêm `dangHoc: [KHOA + {diem, buoi:{so, tong, chuDe, cauMau}|null}]` theo thứ tự thêm (`diem` = điểm thưởng của khoá; tổng và trần lượt hỏi Rob vẫn theo con). #291: `con/:id/hoc` có `diemKhoa` (điểm khoá đang học) cạnh `diemThuong` (tổng), `tra-loi` trả `diemThuong: {cong, tong, khoa}`. `chon` / `hien` = khoá học gần nhất. Mọi đường học `con/:id/hoc*` và `con/:id/buoi-noi*`, cùng `giong/doc`, nhận `?khoa=<mã>` (POST cũng nhận `maKhoa` trong thân — thân `khoa` vẫn là khoá chống gửi lại); không gửi = khoá học gần nhất; khoá chưa thêm = 409 `khoa_chua_them`. Mở `hoc` / gửi `tra-loi` / `noi-chuyen` với `khoa` ⇒ khoá đó thành khoá học gần nhất. Lưu `dang_hoc/<con>.json` {ds, gan}; con chỉ có `khoa_chon` cũ (CHƯA có tệp `dang_hoc`) được đọc như `ds = [khoa_chon]`; tệp có mà đọc lỗi (đã đọc lại 2 lần) ⇒ 503 `kho_loi`, không đoán danh sách và không ghi gì (#289). MCP `select_course` / `start_lesson(lesson)` = thêm + đặt làm gần nhất, không bỏ khoá khác.
- `con/:id/ho-so` → `{ok, con:{id, ten, avatar}}` (#284). Trường vắng = giữ nguyên; `avatar` chỉ nhận 👧 🐱 🐰 ⭐ hoặc "" (chữ cái đầu); trùng tên cùng nhà / tên rỗng / hình lạ → 400 `ho_so_sai`. `gia-dinh` trả `avatar` của từng con.
- #324 trong `tuan`: `dungLanDau` = số câu xong mà không nói lại, không cần gợi ý, không bỏ qua (null khi tuần có tổng kết cũ không ghi từng câu); `cauOn` = tối đa 5 câu
  nên ôn, sai nhiều đứng trước, câu gặp nhiều buổi lấy lần gần nhất; từ một nửa số câu bị vướng ⇒ `tuTin` «Cần luyện thêm»; `phut` có cả buổi luyện từng câu, ước tính từ giờ
  các lượt (nghỉ > 5 phút không cộng, < 30 giây coi như không đo được). Buổi luyện xong mà còn câu bỏ qua cũng là một buổi (`td.luyen_xong`), dù vị trí học chưa sang buổi sau.
- `GET con/:id/bao-cao` (#285, `bao_cao.py`, chỉ đọc, không gọi AI, mọi nhà) → `{tuan:{tu, den, soBuoi, buoi|null, diem, diemTong, soXong, soMuc, phut, buoiThieuPhut, buoiThieuDiem, tuTin|null, dungLanDau|null, cauOn:[{cau, noiLai, ma, id}], onDuoc}, nhanXet:{khoa, buoi, chu, ketLuan|null, diemTot[], canRen[], baMeThu}|null, chon, khoa:[KHOA + {buoiCuaKhoa:[{so, chuDe, trangThai:"xong"|"sap-hoc"|"chua-mo", diem|null}]|null}]}`. Tuần = T2 00:00 → CN 23:59 giờ VN, cộng mọi khoá; tính cả buổi xong bằng «Luyện từng câu mẫu» / ChatGPT (#307, ngày = lượt đúng cuối của buổi) ở mọi loại khoá: bài nói (khuôn 8 giai đoạn soạn sẵn = cả khoá một buổi), khoá kiến thức (mỗi phần xong), gói giáo trình (mỗi ngày đạt); hai loại sau không có câu mẫu nên không vào `soXong/soMuc`. `diem` chỉ gồm điểm các buổi đó. Không đo được thì không đoán: `buoiThieuPhut` / `buoiThieuDiem` = số buổi không có phút / điểm (app hiện «—» khi mọi buổi đều thiếu). `nhanXet` chỉ từ buổi nói chuyện. % đúng = `soXong/soMuc` là kết quả cuối: nói lệch rồi nói lại được vẫn tính là nói được, chỉ hạ `tuTin` và vào `canRen`. `tuTin`: ≥ 85 % và không quá 1/4 số câu phải nói lại / gợi ý → «Rất tự tin»; 60 % trở lên → «Tự tin»; thấp hơn → «Cần luyện thêm».
- `con/:id/lop` → `{ok:true}`. Mã sai 400 `ma_lop_sai`; sai nhiều lần theo IP 429 (cùng bộ đếm với web).
- `con/:id/aiigrow` → `{ma}` (null = chưa liên kết). POST `{ma: "<mã gia đình>.<mã con>"}` lấy ở hồ sơ Con trong app AiiGrow (mục «Liên kết AiiRob»); `ma` rỗng = bỏ liên kết; sai dạng 400 `ma_sai`. Đã liên kết + máy chủ có `AIIROB_WEBHOOK_SECRET` ⇒ mỗi lần con xong buổi / phần / ngày (app hoặc MCP) máy chủ báo AiiGrow (`aiigrow_webhook.py`; env xem README mục «Biến môi trường» — khoá chỉ đặt ở Production; timeout mặc định 2 s, lỗi mạng/5xx thử lại 1 lần rồi chỉ ghi log). maBai chung app + MCP: `<khoá>:buoi-<số buổi>` (bài nói), `<khoá>:<id phần>` (kiến thức), `<khoá>:ngay-<số ngày giáo trình>` (gói) — AiiGrow cộng một lần mỗi maBai.
- `goi` → `{thuTien, giaWeb:{thang,nam}, giaApp:{thang,nam}, gd:{trangThai,han,den,conNgay,mien}|null, phuThu:{tuCon,giaCon,soConThem,tienThang}, goi:[{soThang,soTien,giam}], con:[{id,ten,conHan}]}`.
  Gói Premium là của GIA ĐÌNH (20/10): `gd` = trạng thái gói cả nhà (null khi chưa thu tiền), `conHan` mỗi con = hạn gói gia đình (giữ cho app cũ).
  `thuTien=false` thì `goi` rỗng và `gd` null; `giaWeb`/`giaApp` luôn có. `goi[].soTien` là giá kỳ web CHƯA gồm phụ thu (phụ thu: `phuThu.tienThang` giá app × số tháng).

Mã lỗi hay gặp: 401 `chua_dang_nhap` (hết phiên) · 401 `sai_dang_nhap` · 403 `giao_vien` · 404 `khong_thay` · 429 `qua_nhieu_lan`
· 409 `khoa_chua_them` · 400 `yeu_cau_sai`, `dang_ky_loi`, `can_dong_y`, `ma_lop_sai`, `lop_khong_vao_duoc`, `khong_chon_duoc`, `them_con_loi` · 401 `ma_sai` (oauth/doi).
`401 sai_dang_nhap` chỉ ở `dang-nhap` nên app không coi là hết phiên.

### Phiên

- Token = JWT loại `app` ký bằng `BI_MAT`, sống **180 ngày**, mang `{hv, mm, tk}` như cookie web. Gửi `Authorization: Bearer <token>`.
- Máy chủ **không giữ trạng thái phiên**. Đăng xuất = app xoá token (`POST dang-xuat` chỉ trả `ok`).
- Mỗi lệnh kiểm `oauth.con_hieu_luc`: tài khoản còn hoạt động và dấu `mm` còn khớp. `mm` là dấu băm của **băm mật khẩu**, nên
  **đổi mật khẩu là token cũ tự hết** (401). Khoá tài khoản ở /admin cũng vậy (kết quả nhớ trong RAM tối đa 60 giây).
- Tài khoản giáo viên: 403 `giao_vien` («Tài khoản giáo viên dùng trang web /giao-vien»).
- Khoá đăng nhập sai y như web: theo IP, theo tên đăng nhập, theo IP+tên (429).
- Cách ly gia đình: mọi ID con đi qua `kho.con_cua`. Con nhà khác và ID bịa đều trả cùng một lỗi 404 `khong_thay`.

### Hộp hỏi xác nhận / báo tin (#309, `mobile/src/lib/hoi.ts`)

`Alert.alert` của react-native-web là hàm rỗng: bấm nút trên bản web không có gì xảy ra, không báo lỗi. Mọi hộp hỏi hoặc báo tin đi qua `hoiXacNhan` / `baoTin`
(native vẫn là `Alert.alert`, web là `confirm` / `alert` của trình duyệt). Kiểm: `node --test src/lib/*.test.mjs` trong `mobile/`.

### Đăng ký bằng email + mã 6 số (#293, `dang_ky_email.py`)

1. `POST dang-ky/gui-ma {email}` → `{ok, guiLai: 45, hanPhut: 10}`; thư gửi qua SMTP của SES (env `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`,
   `SMTP_PASS`, `MAIL_FROM`). Lỗi: 400 `email_sai` · 429 `vua_gui` (chưa đủ 45 giây), `qua_nhieu_lan` · 503 `chua_gui_duoc` (thiếu env / SES lỗi).
2. `POST dang-ky/xac-nhan {email, ma, mk, ten?}` → như `dang-nhap`, tài khoản có `email_xac_minh = true`. Lỗi 400: `ma_sai`, `ma_het_han`
   (hết hạn / sai 5 lần / đã dùng — phải xin mã mới), `mk_ngan`. Thiếu `ten` thì lấy phần trước @.

- Mã chỉ lưu HMAC, hạn 10 phút, dùng một lần; gửi lại thì mã cũ hết dùng. Trần xin mã: 5/giờ và 10/ngày mỗi email, 20/giờ mỗi IP.
- **Email đã có tài khoản thì API trả y hệt email mới**; chỉ thư là khác (báo đã có tài khoản, không có mã). Đừng thêm lỗi «đã có tài khoản»
  vào `gui-ma`. Kể cả tài khoản cũ chưa xác minh: không đụng tới, chủ tài khoản đăng nhập như trước.
- **Mọi đường tạo tài khoản email + mật khẩu đều cần mã (#310).** `POST dang-ky` cũ chỉ còn nhận SĐT; email nào cũng nhận 400
  `can_ma_xac_nhan` với cùng một câu, không tra kho. Form ở `/authorize` và `/phu-huynh` đi hai bước (`oauth.dang_ky_web`).

### Đăng nhập Google/Facebook từ app

1. App tạo `verifier` ngẫu nhiên, tính `thach = base64url(sha256(verifier))` (không đệm `=`).
2. App mở trình duyệt hệ thống (`openAuthSessionAsync`) tới `/dang-nhap/<google|facebook>?ve=app&den=<deep link>&thach=<thach>`.
3. Máy chủ chạy luồng OAuth như web. Ở callback `/dang-nhap/<nhà>/ve`, phiên `ve=app` **không đặt cookie**, mà tạo mã một lần
   (ký, sống 2 phút) rồi chuyển về `den?ma=<mã>&moi=0|1`. Lỗi: `den?loi=<câu>`.
4. App gọi `POST oauth/doi {ma, verifier}` lấy token.

An toàn:
- Mã chỉ đổi được **một lần** (đánh dấu qua `luu_tru.dat_neu_chua`, chạy cả Redis lẫn file), kể cả lần đổi sai verifier.
- Thiếu `verifier` thì mã vô dụng: app khác giành scheme `aiirob://` cũng không đổi được. Máy chủ so `sha256(verifier)` với `thach`.
- `den` hợp lệ: bắt đầu `aiirob://` (luôn được) hoặc `exp://` (Expo Go, **chỉ khi `VERCEL_ENV` khác `production`**). Khác → 400. Thiếu/hỏng `thach` → 400.
- Giữ nguyên luật gộp tài khoản (#171): Google/Facebook chỉ gộp vào email đã xác minh; email tự đăng ký chưa xác minh bị cất, tạo tài khoản mới.
- Google/Meta **không cần đăng ký thêm redirect URI**: callback vẫn là `<BASE_URL>/dang-nhap/<nhà>/ve`.

### Xoá tài khoản (Apple 5.1.1(v))

`POST xoa-tai-khoan {"dongY": true}` (`dongY` khác `true` → 400 `can_dong_y`). Hàm `kho.xoa_tk_ph(chu)` xoá:
bản ghi phụ huynh; mọi hồ sơ con cùng tiến độ, con trỏ, khoá chọn, xếp loại, quyền, gói của từng con; bản ghi onboard; trang AI
dựng cho các con; mọi tài khoản đăng nhập trỏ vào phụ huynh (kể cả bản cất `chua-xac-minh.`) và liên kết Google/Facebook.
Con đang trong lớp thì chỉ gỡ khỏi lớp (chỗ ngồi trả lại). Giữ lại: gia đình khác, lớp, giáo viên, sản phẩm, và **đơn thanh toán/giao
dịch SePay** (sổ kế toán; chỉ còn ID mồ côi). Token cũ chết ngay vì không còn tài khoản. Có thể đăng ký lại cùng email, ra tài khoản trống.

### Thử

```bash
.venv/bin/python -m pytest test_api_m.py        # 13 test: phiên, cách ly, OAuth app (PKCE, mã một lần), xoá tài khoản
```

### Giọng nói AIVE (Thanh 15/12/2026, #228) — ngoại lệ thứ ba, chỉ giọng

`giong_noi.py`: đọc to (TTS `T1`, mp3 24 kHz) và nghe bé nói (STT `S1`) qua AIVE `https://aive.s2speech.com/v1` (OpenAI-compatible,
header `User-Agent: node`). LLM `L1` nằm ở `hoi_thoai.py` (ngoại lệ thứ tư, `docs/HOC-TRONG-APP.md`). Chữ STT điền ô trả lời bài luyện nói, chấm vẫn ở `hoc_app` (khớp chuỗi); riêng phần trò chuyện AI thì nghe xong gửi luôn.
- Bật = `GIONG_NOI_BAT=1` **và** `AIVE_API_KEY` (chỉ đặt trên Vercel, không ghi repo). Mặc định TẮT ⇒ 503 `giong_noi_tat`, app ẩn nút.
- Trần: `GIONG_NOI_TOI_DA_CHU` (300 ký tự/câu), `GIONG_NOI_DOC_NGAY` (200 lượt sinh giọng mới/gia đình/ngày), `GIONG_NOI_NGHE_NGAY`
  (400 lượt nghe/gia đình/ngày — nâng từ 100 ngày 18/12 cho đủ buổi nói chuyện 10 phút, #246), trần mỗi IP `GIONG_NOI_DOC_IP_NGAY` (3000) / `GIONG_NOI_NGHE_IP_NGAY` (3000), trần cả hệ thống `GIONG_NOI_DOC_TONG_NGAY` (3000) / `GIONG_NOI_NGHE_TONG_NGAY` (20000); quá ⇒ 429 `het_luot`. Tên thật của con bị thay bằng «con» trong lời Rob ở máy chủ (`giong_noi.an_ten`). AIVE đã trả 200 mà hỏng (không phải mp3, quá lớn) vẫn tính lượt. Lượt giữ trước khi gọi, AIVE hỏng ⇒ trả lại (502 `aive_loi`).
- Cache TTS: `luu_tru.ghi_tam("giong-doc:<HMAC(BI_MAT, T1|câu)>")` base64 mp3, 7 ngày; chỉ chữ của bài nên dung lượng tỉ lệ với giáo trình — đọc lại câu đã có không gọi AIVE, không trừ lượt.
- App: `mobile/src/lib/giong.tsx` (`expo-audio`, thư viện native ⇒ cần bản build mới; quyền micro khai trong `app.json`).
  **Rob tự đọc (#235), cho MỌI gia đình khi giọng bật:** lời mở đầu mỗi chặng, lời khen khi đúng (`nguon: "phan_hoi"`, chữ dựng sẵn), câu mẫu khi sai, và câu Rob trong trò chuyện AI (`nguon: "hoi_thoai"` + `tinId`, cache 6 giờ). Tính vào trần `GIONG_NOI_DOC_*` như bấm tay (câu bài học dùng chung cache nên hầu như không tốn lượt). Nút loa đầu màn tắt/bật, nhớ trên máy. Gợi ý khi sai KHÔNG đọc vì có nhắc lại chữ con gõ.
  Nút loa: lời Rob, câu mẫu, đề bài kiến thức. Nút «Nói»: bài luyện nói, tự dừng sau 15 s; ngôn ngữ theo khoá (#233): máy chủ gửi `buoc.ngonNgu` (`giong_noi.ngon_ngu_cau`: chữ riêng của câu mẫu — kana, hangul, chữ Việt — rồi tên khoá «Tiếng Nhật…», «German…»). S1 chỉ nhận `language` vi/en (ja/de/zh… ⇒ 400) nên mã khác thì bỏ trường `language`, S1 tự nhận — không ép sang en.
- Số đo thật 15/12 (máy Mac, mạng nhà): TTS mp3 một câu ~3,0 s (không stream; lần sau lấy cache), STT câu ~3 s audio 0,6–0,9 s.

## App (`mobile/`, Expo SDK 55, expo-router)

Cùng khung với app AiiControl (`aiicontrol/mobile`): `src/lib/ui.tsx` (bảng màu chàm AiiRob, font Nunito, thẻ bo 20 trượt lên
bằng Reanimated), `api.ts` (Bearer trong SecureStore, khoá `aiirob_token`; web dùng localStorage), `phien.tsx` (đăng nhập, đăng ký,
Google/Facebook qua `/dang-nhap/{nha}?ve=app` + PKCE). Scheme `aiirob`, bundle/package `vn.aiilab.aiirob.ph`.

| Màn | Đường | Gọi API |
|---|---|---|
| Chào, đăng nhập, đăng ký, nhập mã | `(khach)/*` | `dang-nhap`, `dang-ky/gui-ma`, `dang-ky/xac-nhan`, `oauth/doi` |
| Các con (tab) | `/` | `gia-dinh` — thẻ mỗi con: số khoá đang học, lần học cuối, điểm thưởng; tối đa 2 khoá, mỗi khoá một nút «Học tiếp» / «Bắt đầu» / «Ôn lại» (khoá gần nhất đứng đầu, nút tím), nhiều hơn thì «Xem thêm» (#330) |
| Học (tab) | `/hoc` | `gia-dinh` — mỗi con một thẻ «Khoá đang học» + «Học ngay» (khoá học gần nhất) / «Chọn khoá»; chạm tên con → hồ sơ con (#281) |
| Hồ sơ các con | `/ho-so-cac-con` | `gia-dinh` — mở từ Cài đặt: điểm thưởng, khoá, tiến độ từng con, «Thêm con mới» (#283) |
| Trang học | `/tre/:id/hoc` | `con/:id/hoc`, `con/:id/hoc/tra-loi` — bài nói / kiến thức / gói, mascot theo trạng thái, điểm thưởng |
| Hỏi Rob | `/tre/:id/gia-su` | `con/:id/hoc/hoi` (GET lịch sử, POST hỏi) |
| Học cùng ChatGPT/Claude (phụ) | `/ket-noi` | `toi` — mở từ Cài đặt / hồ sơ con; các bước ChatGPT/Claude cùng câu chữ `trang_onboard.CONG_CU` |
| Cài đặt (tab) | `/cai-dat` | `toi` |
| Hồ sơ con | `/tre/:id` | vòng ngày x/y, nút Học ngay, câu học ChatGPT/Claude (gập, tuỳ chọn), đã học, nhập mã lớp → `con/:id/lop` |
| Khóa của con | `/tre/:id/khoa` | `gia-dinh`, `con/:id/khoa`, `con/:id/khoa/ngung` — «Thêm khóa khác» lọc theo môn khi có từ 2 môn (#332) |
| Đã thêm khoá | `/tre/:id/da-them?ma=` | `gia-dinh` — «Học ngay» vào khoá vừa thêm, quay lại là về hồ sơ con (#333) |
| Không tìm thấy trang | đường dẫn lạ (`+not-found.tsx`) | — (#335) |
| Hồ sơ của con (thêm con) | `/them-con` | `con` — app gửi MỘT tên mỗi lần (#282); máy chủ vẫn nhận "Na, Bin" của app cũ |
| Ôn câu nói sai (#329) | `/tre/:id/on-cau?cau=<JSON [{ma,id}]>` | `con/:id/on-cau`, `con/:id/on-cau/tra-loi` |
| Báo cáo học tập | `/tre/:id/bao-cao` | `con/:id/bao-cao` + `gia-dinh`; #328: ô «Đúng lần đầu» + thẻ «Câu con nên ôn» thay thẻ nhận xét của Rob (máy chủ chưa trả `dungLanDau` thì giữ như cũ); cuối màn là «AI nhận xét tuần» (Premium, `con/:id/danh-gia`) chuyển từ hồ sơ con sang |
| Sửa hồ sơ con | `/tre/:id/sua` | `con/:id/ho-so` — hình đại diện + tên hiển thị (#284) |
| Gói | `/goi` | `goi`; chưa thu tiền thì chỉ báo miễn phí. Apple 3.1.1: trong app không link ra web trả tiền |
| Xoá tài khoản | `/xoa-tai-khoan` | `xoa-tai-khoan` |

**Mascot:** chỉ ảnh/clip Gemini (luật Thanh 20/10, `docs/ANH-GEMINI.md`). Tách nền `scripts/tach_nen_gemini.py` → `mobile/assets/gemini/ra/`
và tự sinh `src/lib/anh-gemini.ts`. Chưa có ảnh thì màn đó không hiện mascot (không vẽ thay bằng code).

### Chạy thử app

```bash
# máy chủ local có route /api/m (cần BASE_URL + BI_MAT; BI_MAT local là chuỗi ngẫu nhiên bất kỳ)
BASE_URL=http://127.0.0.1:8877 BI_MAT=$(openssl rand -hex 24) .venv/bin/python server.py 8877
cd mobile && npm install
EXPO_PUBLIC_API=http://127.0.0.1:8877 npx expo start --web --port 8093   # web; /api/m không mở CORS → Chrome --disable-web-security
npx tsc --noEmit && npx eslint src                                        # `npx expo lint` báo nhầm phiên bản ESLint
```
Định danh đăng ký phải là email hoặc số điện thoại Việt Nam. Đã thử 20/10: bản web đi 14 màn (đăng nhập bằng form, chọn khoá → API
ghi `chon`, mã lớp sai báo lỗi, thêm con), không lỗi JS; Expo Go trên iOS Simulator mở màn Chào.


## Chat hỗ trợ trong app (Thanh 20/10 19:1x, tham khảo Reception — tự viết, không SDK chat ngoài)

Màn **Hỗ trợ** kiểu iMessage (`mobile/src/app/(app)/ho-tro.tsx`): bong bóng, mốc giờ, Đã gửi/Đã xem, chạm để gửi lại, mascot Gemini. Máy chủ: `ho_tro.py` lưu `du_lieu/ho_tro/<tài khoản>.json`; API `GET /api/m/ho-tro[?sau=]`, `GET /api/m/ho-tro/chua-doc`, `POST /api/m/ho-tro/gui`; xoá tài khoản xoá luôn hội thoại. Test: `test_ho_tro.py`.

**Kịch bản mở chat đúng lúc** (`mobile/src/lib/ho-tro.ts`, mốc lưu trên máy — SecureStore/localStorage):
| Kịch bản | Khi nào | Giới hạn |
|---|---|---|
| `paywall` | rời màn gói khi đang thu tiền mà chưa có gói, hoặc mua lỗi → nút "Hỏi AiiLab về gói" | 1 lần / 3 ngày |
| `y_kien` | khoảnh khắc vui (thêm con, chọn khoá, vào lớp) đủ 3 lần → "Anh/chị thấy AiiRob dùng ổn không?" 👍/👎. 👍 → cảm ơn + nút đánh giá App Store/Google Play; 👎 → giữ trong chat hỏi khó ở đâu | 60 ngày chưa hỏi, 180 ngày từ lần trả lời |
| `onboarding` | dòng "Cần giúp? Chat với AiiLab" ở màn Học cùng ChatGPT/Claude khi chưa kết nối | — |
| `cai_dat`, `nut_noi` | dòng Hỗ trợ ở Cài đặt, nút nổi mascot ở các tab (chấm đỏ = AiiLab đã trả lời chưa xem, hỏi 30 giây/lần) | — |

Tin chào của kịch bản chỉ hiện trên app; máy chủ ghi nó (vai `tu_dong`) cùng lúc với câu trả lời đầu của phụ huynh — hộp thư không có rác.
Màn chat poll `?sau=<giờ tin cuối>` 5 giây/lần khi đang mở; "Đã xem" = admin mở hội thoại sau tin cuối của phụ huynh.
Ngôn ngữ: tiếng Việt mặc định, máy để ngôn ngữ khác thì tiếng Anh (`Intl…locale`). Đánh giá cửa hàng: không có thư viện StoreReview
nên mở thẳng trang viết đánh giá (`EXPO_PUBLIC_IOS_APP_ID` = mã số app trên App Store, có sau khi tạo app record; chưa có thì mở trang tìm kiếm).

**Hộp thư admin chung**: `https://aiirob.aiilab.vn/admin/ho-tro` (cookie admin AiiRob) — tab AiiRob đọc kho AiiRob, tab AiiControl gọi
`https://aiicontrol.aiilab.vn/api/admin/ho-tro/*` bằng `Authorization: Bearer <ADMIN_MAT_KHAU>`. **Đặt `ADMIN_MAT_KHAU` GIỐNG NHAU trên Vercel hai dự án**
(AiiRob thêm `AIICONTROL_URL` nếu khác `https://aiicontrol.aiilab.vn`); chưa đặt thì tab AiiControl báo "chưa nối", AiiControl trả 404.
Đọc / trả lời / đánh dấu xong (phụ huynh nhắn tiếp thì tự mở lại), lọc Đang mở · Đã xong · Tất cả.

**Không có trả lời bằng AI** (Thanh 20/10: *"ko cần chức năng trả lời AI"*) — chỉ người của AiiLab trả lời trong hộp thư.

## Kế hoạch theo cấu trúc AiiSI (bảng trắng Thanh 20/10 17:2x, sửa theo chốt 17:4x)

Nguồn: vault `AiiLab/AiiSI — cấu trúc AiiRob và AiiControl (bảng trắng 20-10).md`. AiiRob chỉ có **một vai người dùng: phụ huynh**.
**Không dùng chữ/vai "trainer" ở bất kỳ đâu người dùng thấy** (app, web, giá, thông báo) — Thanh 20/10.

**Giá gói Premium gia đình (Thanh chốt 20/10, sửa được ở /admin tab Thu tiền):** web **49.000đ/tháng, 490.000đ/năm**; app
**59.000đ/tháng, 590.000đ/năm**. Một gói cho cả nhà; kỳ 12 tháng lấy giá năm (không giảm %), kỳ 1/3/6 = giá tháng × số tháng × (100 − giảm %).
Khoá cấu hình: `gia_thang`, `gia_nam`, `gia_app_thang`, `gia_app_nam`. Mặc định vẫn TẮT thu (`bat=false`).

**Giá theo số con (Thanh chốt 20/10):** 1–5 con giá bình thường. Từ **con thứ 6** trở đi mỗi con thêm **20.000đ/tháng** (web),
**25.000đ/tháng** trong app (+25%). Đã có trong code: `thu_tien.py` khoá `so_con_thuong` (5), `gia_con_them` (20000),
`them_app_phan_tram` (25), hàm `phu_thu(so_con, nen)`; sửa ở /admin tab Thu tiền, cùng chỗ giá gói; API `GET goi` trả
`phuThu {tuCon, giaCon, soConThem, tienThang}` (giá app). Chưa bật thu tiền thì không thu gì.

| Khối trên bảng | Đang có (20/10) | Còn thiếu → việc |
|---|---|---|
| Nhiều con, mỗi con một lộ trình (Path A/B…) | Nhiều hồ sơ con; mỗi con **một khoá đang học** (`con/:id/khoa`) | **K1 Lộ trình**: mỗi con một chuỗi khoá có thứ tự; xong khoá này tự gợi khoá kế. API `GET/POST con/:id/lo-trinh`, hồ sơ con hiện các chặng |
| Thu theo số con | **K2 ĐÃ LÀM (web + API, 20/10)**: một gói Premium cho cả gia đình, gói ghi theo phụ huynh (`tt_goi/<chủ>`), gói cũ theo con vẫn được tính (hạn = max). Đơn SePay = giá kỳ + phụ thu × số tháng; trang `/thanh-toan` không chọn con, hiện dòng "Từ con thứ 6". `HO_SO_TOI_DA` 6 → 50 | **Còn lại của K2**: đơn IAP trong app (`POST goi/iap` vẫn 503) và màn Gói trong app đọc `gd`/`giaApp`/`phuThu` |
| Bài học có sẵn (nhiều sản phẩm) | Kho khoá + chọn khoá | Giữ; màn chọn khoá nhóm theo sản phẩm (Tài chính, Tiếng Anh, Tiếng Nhật…) |
| **Tạo bài học** — chỉ cần mua gói Premium | Chỉ giáo viên soạn qua `/mcp-soan` | **K3**: phụ huynh có Premium được tạo bài cho con qua AI của mình (cổng `/mcp-soan`, quyền chỉ trên khoá của gia đình, không xuất bản ra kho chung). Không Premium → nút "Tạo bài học" dẫn tới màn Gói |
| AI đánh giá / summary | **Đã làm 20/10 (chờ env `AI_API_KEY`)** | **K4**: tóm tắt tuần cho từng con (Premium, mục dưới). API `GET con/:id/danh-gia`, thẻ "AI nhận xét tuần" ở hồ sơ con |
| Chat support | Cài đặt có link Zalo AiiLab | **K5**: màn "Hỗ trợ" — mở chat Zalo OA AiiLab, kèm mã tài khoản để tư vấn tra nhanh |

Thứ tự đề xuất: K2 → K3 → K4 → K1 → K5. Không bỏ việc đang chạy: TestFlight + ảnh mascot Gemini vẫn đi trước.

### AI đánh giá — máy chủ gọi AI, chỉ gói Premium (Thanh chốt 20/10 17:2x)

Ngoại lệ DUY NHẤT của luật "máy chủ không gọi AI bằng khoá của mình": chỉ tính năng AI đánh giá/summary, chỉ gia đình Premium,
model rẻ, giới hạn lượt mỗi tháng. Mọi phần khác giữ nguyên (AiiRob vẫn dạy qua AI của người dùng bằng MCP).

- **Env** (đặt trên Vercel, không ghi vào repo): `AI_PROVIDER` (`gemini` | `anthropic`), `AI_API_KEY`, `AI_MODEL` (tuỳ chọn),
  `AI_LUOT_THANG` (mặc định 30 lượt/gia đình/tháng). **Thiếu `AI_API_KEY` thì tính năng ẩn hẳn** — API `cau-hinh` trả `aiDanhGia:false`,
  app/web không hiện nút. Không tự tạo khoá: master tạo khi anh duyệt.
- **Đầu vào chỉ là số liệu đã có** (tiến độ/điểm/thời gian, không gửi tên thật của con — thay bằng "Con"), đầu ra một đoạn
  tiếng Việt ≤120 chữ + 2–3 gợi ý cho phụ huynh. Lưu kết quả theo tuần, bấm lại trong tuần thì trả bản đã lưu (không tốn lượt).
- **Đề xuất provider** (giá niêm yết theo hiểu biết đến 06/2026 — master kiểm lại trang giá trước khi tạo khoá):

  | Provider · model | Giá /1M token vào–ra | Một lượt (~3k vào, ~500 ra) | 30 lượt/gia đình/tháng |
  |---|---|---|---|
  | **Google Gemini Flash-Lite** (đề xuất mặc định) | ~0,10 – 0,40 USD | ~0,0005 USD ≈ 13đ | ≈ 400đ |
  | Google Gemini Flash | ~0,30 – 2,50 USD | ~0,0022 USD ≈ 55đ | ≈ 1.700đ |
  | Anthropic Claude Haiku | ~1 – 5 USD | ~0,0055 USD ≈ 140đ | ≈ 4.200đ |

  1.000 gia đình Premium dùng hết lượt: Flash-Lite ≈ 0,4 triệu đ/tháng, Haiku ≈ 4,2 triệu đ/tháng — đều nhỏ so với giá gói.
- **AiiRob cụ thể:** đầu vào = khoá, ngày x/y, các buổi đã học, câu trả lời đúng/sai đã lưu trong tiến độ. Code ở `ai_danh_gia.py` (mới), gọi bằng
  `httpx` thẳng tới API provider — không dùng SDK, không log header khoá (bài học `x-goog-api-key` lộ log Vercel, CLAUDE.md).
- **Đã làm (20/10):** Thanh chốt Gemini Flash-Lite, CHƯA tạo khoá. `ai_danh_gia.py` + `GET con/:id/danh-gia` (bản tuần này, tạo nếu chưa có)
  / `POST {lamMoi:true}` (viết lại, tốn lượt). Lỗi: `chua_bat` 404, `can_premium` 402 (app hiện nút "Xem gói Premium"), `chua_hoc` 409,
  `het_luot` 429, `ai_loi` 502. Premium = thu tiền chưa bật hoặc gói còn hạn/miễn. Lưu `ai_dg/<con>__<tuần ISO>`, lượt `ai_luot/<chủ>__<tháng>`.
  App: thẻ "AI nhận xét tuần" ở hồ sơ con, chỉ gọi khi bấm. Test `test_ai_danh_gia.py`. Bật: đặt `AI_API_KEY` (+ `AI_PROVIDER=gemini`) trên Vercel.
