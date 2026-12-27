# Học ngay trong app AiiRob

Thanh 20/10/2026 21:1x: *"Đường học qua ChatGPT plugin/MCP khó bán → xây trang học ngay trong app phụ huynh AiiRob. Đường
ChatGPT/MCP vẫn giữ nhưng thành phụ; trọng tâm là học trong app."*

## Luồng

Phụ huynh mở app → tab **Học** ("Chọn hồ sơ của con để học") hoặc nút **«Na học ngay»** trên thẻ con → trang học `tre/[id]/hoc` → con
làm bài, gặp khó thì **Hỏi Rob** (`tre/[id]/gia-su`). Chưa chọn khoá thì trang học mời chọn khoá; gói hết hạn thì mời xem gói
(tiến độ giữ nguyên). Học cùng ChatGPT/Claude còn ở Cài đặt và mục gập "Học cùng ChatGPT/Claude" trong hồ sơ con.

Tiến độ **dùng chung** với đường MCP: cùng tệp `td/<con>__<khoá>.json`, lượt ghi `cach: "app"`. Học trong app rồi mở ChatGPT
học tiếp (và ngược lại) vẫn đúng chỗ; buổi trong app lệch `nut_i` thì tự dựng lại.

## Ba loại khoá

| Loại (`hoc_app.loai_cua`) | Con làm gì | Chấm |
|---|---|---|
| `noi` — khoá luyện nói (giáo trình nút) | đọc tình huống + câu mẫu, gõ câu con nói | `loi_day`/`khuon_buoi` như MCP; sai ≥2 lần thì được "Bỏ qua" |
| `kien_thuc` — khoá kiến thức (Tài chính…) | đọc ý chính, làm từng điểm kiểm: chọn, gõ số, điền chữ, xếp thứ tự, ghép cặp | `mcp_hoc._nop` → `cham_kt.cham` (cùng cửa với tool MCP) |
| `goi` — gói giáo trình (prompt theo ngày) | trò chuyện với Rob theo bài ngày đó, rồi bấm "Xong buổi hôm nay" | phải hỏi Rob ≥1 lần trong ngày đó mới ghi xong (`goi_prompt.ghi_ket_qua`) |

Đáp án **không bao giờ rời máy chủ**: bước gửi app chỉ có đề + lựa chọn (test `test_khoa_kien_thuc_khong_lo_dap_an_cham_va_diem`).

**Ôn câu nói sai (#329, `on_cau.py`, màn `tre/[id]/on-cau`)**: mở từ thẻ «Câu con nên ôn». Đứng riêng với buổi học: không đụng `buoi_dang`, `nut_i`, `sua_luc`, không điểm; lượt ghi
`on_tap:true, cach:"app-on"` + Leitner. Câu ôn đúng ngay lần đầu (`td.da_on`) rời danh sách cho tới khi con vướng lại ở buổi sau. Khoá đã ngừng / câu không còn trong giáo trình thì bỏ
câu đó; khoá con không được học ⇒ 403 `khong_duoc_hoc`. Đọc to: `giong/doc {nguon:"on_mau", checkpointId:"<mã khoá>|<id câu>"}`.

**Điểm thưởng** (`diem_thuong/<con>.json`): +10 câu đúng ngay lần đầu, +5 đúng sau khi sai, +50 xong buổi/phần/ngày. Hiện ở trang
học (đếm lên + "+N" bật ra), thẻ con, tab Học; API `gia-dinh` có `diemThuong`.

## API (`api_m.py`)

| Đường | Vào | Ra |
|---|---|---|
| `GET con/:id/hoc` | — | `{con, khoa:{ma,ten,loai,ngay,soNgay}\|null, buoc, xongKhoa, hetHan, diemThuong, giaSu:{luotCon,luotThang,premium,giaLap}}` |
| `POST con/:id/hoc/tra-loi` | `{nodeId, checkpointId?, traLoi}` · `{nodeId, boQua:true}` · `{nodeId, xongNgay:true}` · `{hocLai:true}` | `{dung, diem, ganDung, goiY, khen, giaiThich, xongBuoi, xongKhoa, boQuaDuoc, diemThuong:{cong,tong}, nutKe, khoa}` |
| `POST con/:id/hoc/hoi` | `{noiDung}` (≤500 ký tự) | `{traLoi, luotCon, luotThang, giaLap, tin}` |
| `GET con/:id/hoc/hoi` | — | `{tin:[{vai:"con"\|"rob", noiDung, luc, giaLap}], luotCon, luotThang, premium, giaLap}` |
| `POST con/:id/hoc/hoi-thoai` (Premium) | `{nodeId, noiDung, khoa}` · gói: `{nodeId, batDau:true, khoa}` · S6 chọn tình huống: `{nodeId, tinhHuong:"goi_y"\|"goc"\|<id>, khoa}` | `{tinMoi, hoiThoai}` (xem mục Trò chuyện AI) |
| `POST con/:id/on-cau` (#329) | `{cau:[{ma, id}]}` (1–5 câu, lấy từ `cauOn` của báo cáo) | `{cau:[bước luyện nói + {ma, id}]}` |
| `POST con/:id/on-cau/tra-loi` | `{ma, id, traLoi, khoa?}` | `{dung, diem, ganDung, goiY, moiNoiLai, khen, giaiThich}` |
| `GET cau-hinh` | — | thêm `giaSu:{bat:true, giaLap}` |

Lỗi: `chua_chon_khoa` 409, `lech_buoc` 409 (app đang ở bước cũ), `chua_bo_qua_duoc` 409, `chua_hoc` 409 (gói: chưa hỏi Rob),
`het_luot` 429, `het_han` 402, `ai_loi` 502, `khong_thay` 404 (con nhà khác — cửa `kho.con_cua`).

Định dạng `traLoi` kiến thức (theo `cham_kt.cham`): trắc nghiệm = id hoặc `[id]`; tính số/điền chữ = chuỗi; xếp thứ tự = `[id…]`;
ghép cặp = `{idTrái: idPhải}`.

**Xong buổi luyện từng câu (#334):** câu cuối buổi, `tra-loi` trả thêm `tomBuoi {buoi, chuDe, buoiSau:{so,chuDe}|null, diem|null, soXong, soMuc, dungLanDau, cauOn:[{cau,noiLai}] (≤ 2), phut|null}`,
dựng bằng `bao_cao.mot_buoi_luyen` nên khớp báo cáo tuần. App: nút «Xem kết quả buổi» → `lib/xong-luyen.tsx` (mảnh chung với màn Xong buổi nói chuyện ở `lib/xong-buoi-manh.tsx`).
Buổi còn câu bỏ qua: `buoiSau.so` là chính buổi đó (học lại cả buổi). Xong khoá: vẫn màn «Xong khoá!» cũ. Không có `tomBuoi` (máy chủ cũ) ⇒ nút «Sang phần tiếp».

## Trò chuyện AI ở «Giao tiếp tự do» (S6) và khoá gói — `hoi_thoai.py` (#235, chỉ Premium)

`buoc.hoiThoai` = `{tin:[{id, vai, noiDung, nghia?, bang?, dat?, sua?, gopY?}], dat, canDat, conLuot, xongDuoc, boQuaDuoc, canBatDau, toiDaChu}`; `null` khi
không Premium, cờ tắt hoặc thiếu khoá ⇒ app (và bản app cũ) học như trước. App cũ của gia đình Premium cũng học như trước vì câu mẫu vẫn gửi kèm.

| | S6 bài luyện nói | Khoá gói |
|---|---|---|
| Prompt | luật an toàn + master prompt của khoá + tình huống, câu mẫu, từ mới của buổi | luật an toàn + Master Prompt + prompt của ngày (đúng bản ghim) + 2 thẻ tổng kết gần nhất |
| Lượt đạt | hiểu được, đúng chủ đề, bằng tiếng của khoá, ≥ 2 từ | hợp lệ (được hỏi bằng tiếng Việt) |
| Xong | 3 lượt đạt → nút «Sang phần ôn lại» (`tra-loi {xongHoiThoai:true}`) → S7 | 5 lượt đạt → «Xong buổi hôm nay» (`xongNgay`), thẻ ghi số lượt + câu đã sửa |
| Trần một cuộc | 12 lượt | 60 lượt |
| Chưa đạt | «Luyện câu mẫu» lúc nào cũng được; «Bỏ qua» khi L1 lỗi hoặc đã nói 6 lượt (không điểm, không ghi lượt) | «Hỏi Rob» (gia sư) như cũ |

**Đóng vai ở S6 (#244, `dong_vai.py`):** con giữ tình huống của bài (mặc định, không bấm gì vẫn nói được ngay) hoặc bấm «Gợi ý tình huống khác»: L1 viết tối đa 2 biến thể
cùng mục tiêu và độ khó. Rob mở lời nói rõ vai và bối cảnh, giữ vai đó tới hết cuộc.
- `hoiThoai.tinhHuong` = `{chon, doiDuoc, goiYDuoc, ds:[{id, ten, vaiRob, vaiCon, boiCanh}]}`, khoá gói thì `null`. App cũ không đọc trường này nên học theo tình huống của bài.
- Chỉ đổi được trước câu nói đầu tiên (sau đó `409 da_bat_dau`). Lựa chọn nằm trong tệp cuộc trò chuyện theo `phien` của đúng con: vào lại không phải chọn lại, không đụng giáo trình,
  lịch sử hay điểm.
- Gửi L1 chỉ có chữ giáo trình. Cổng `dong_vai._loc`: đủ trường, ngắn, tiếng Việt, không lời xấu / liên hệ, không lộ câu mẫu hay câu S7, không trùng tình huống gốc. Không cái nào qua ⇒
  `502 khong_goi_y`, học tiếp bằng tình huống của bài, không mở «Bỏ qua».
- Lượt gọi: 0 khi không bấm, 1 khi bấm (tối đa 2 một phiên nếu lần đầu hỏng), tính vào `HOI_THOAI_NGAY` + trần hệ thống. Cùng quyền Premium với S6.

**Tiến độ:** S6 xong ghi một lượt `{nut: id câu gốc, nhan:"dung", cach:"app-hoi-thoai"}`, cùng dạng lượt cũ nên MCP, /admin và số liệu đọc được. Bản sao S6
không nâng hộp Leitner (câu mẫu còn được kiểm ở S7) trừ khi con có nói đúng câu mẫu; S6 soạn sẵn thì tính đã đạt. Cuộc trò chuyện ở
`hoi_thoai/<con>__<khoá>.json`, chỉ giữ cuộc đang diễn ra (xong phần / buổi là xoá; bỏ dở thì nằm lại tới cuộc sau), xoá/chuyển cùng hồ sơ con.
Premium hết hoặc cờ tắt giữa chừng: đủ lượt đạt từ trước thì vẫn bấm xong được; chưa đủ thì học tiếp bằng câu mẫu.

**Khi L1 hỏng:** tối đa 2 lần gọi × 8 s, không tính vào 12 lượt của con, 502 `ai_loi`, câu vẫn ở ô nhập. Gửi lại cùng `khoa` không tính hai lượt.
Lỗi khác: `can_premium` 402, `hoi_thoai_tat` 503, `dang_tra_loi` 409, `du_luot` 409, `lech_buoc` 409, `het_luot` 429, `dang_ban` 503.

| Env | Mặc định | |
|---|---|---|
| `HOI_THOAI_BAT` | tắt | `1` để bật; cần `AIVE_API_KEY` (đã có cho giọng nói) |
| `HOI_THOAI_NGAY`, `HOI_THOAI_TONG_NGAY` | 1000, 50000 | lượt / gia đình / ngày, cả hệ thống / ngày — chỉ chống lạm dụng |
| `HOI_THOAI_TIMEOUT` | 20 | giây một lần gọi, kẹp 5–25 |
| `HOI_THOAI_SUY_NGHI` | 1 | `0` tắt thinking lúc viết nhận xét buổi học; lượt nói chuyện S6 / gói luôn tắt (23/12) |

**Số đo L1 thật 16/12 (máy Mac, dữ liệu bịa):** S6 28 lượt Anh/Nhật/Đức, hai đợt: trung vị 4,3 s và 3,1 s, lâu nhất 8,3 s; gói 6 lượt: 5,5 s / 7,6 s; tắt thinking 5 lượt: 2,8 s / 3,0 s.
Đọc câu Rob thêm 2,2–5,8 s (T1), nghe 0,7–1,0 s (S1). Tiếng Nhật: cho S1 nghe lại chính giọng T1 thì ra chữ vô nghĩa ⇒ cần nghe thử trên máy.

## Học rảnh tay ở mọi loại khoá — `mobile/src/lib/ranh-tay.tsx` (22/12/2026)

Khoá luyện nói theo buổi có màn «Nói chuyện với Rob» (mục dưới). Phần còn lại — khoá gói và S6 (trò chuyện AI), khuôn 8 giai đoạn, «Luyện từng câu mẫu», bài
kiến thức — có nút «Học rảnh tay với Rob» trong trang học: Rob đọc → tự mở micro → con ngừng ~1 giây thì tự gửi → Rob đọc tiếp. Chỉ ở app;
chấm, trần lượt y như khi gõ. `hoc.tsx` (`luotRt`) quyết mỗi lượt đọc gì; `tra-loi-noi.ts` đổi lời nói thành đáp án bài kiến thức, không chắc thì mời nói lại
chứ không đoán. Xếp thứ tự, ghép cặp, chọn nhiều ý: Rob đọc đề, con chạm trên màn. Khoá gói khi trò chuyện AI đang tắt thì không có nút.
Nghỉ khi: im 30 giây, 3 lần không nghe rõ, sai 4 lần liền, hết phần, app chạy nền.

## Rob giảng như giáo viên — `giao_vien.py` (#318)

Một prompt giáo viên dùng chung cho: trang học rảnh tay (luyện từng câu, bài kiến thức) và «Nói chuyện với Rob» (`gan_dung`, `hoi_rob`). S6 / khoá gói giữ prompt riêng,
thêm luật gỡ khi bí. Mọi gói dùng được; S6 / gói vẫn Premium. Rob giảng, **không bao giờ chấm**: chấm vẫn ở `mcp_hoc.cham` / `cham_kt.cham`.

`POST con/:id/hoc/giao-vien` `{nodeId, checkpointId?, noiDung, traLoi?, sauSai?, khoa}`:
- `{ket:"cham"}`: `traLoi` đúng rồi ⇒ app gửi `tra-loi` như thường (không gọi L1, không trừ lượt).
- `{ket:"giang", tin:{id,noiDung}, cho:"bai"|"rob", loai}`: Rob giảng. Không ghi lượt sai, không đụng tiến độ. `cho:"rob"` = Rob vừa hỏi một câu nhỏ ⇒ câu kế gửi lại đường này trước.
- Gửi lại cùng `khoa` ⇒ trả đúng kết quả cũ. Đọc to: `giong/doc {nguon:"giao_vien", tinId}`; câu Rob giữ tạm vài giờ, không lưu hồ sơ học.
- Lỗi: 503 `giao_vien_tat`, 429 `het_luot`, 502 `ai_loi`, 409 `lech_buoc`; máy chủ cũ 404. App gặp lỗi nào cũng về cách cũ (đọc lại câu mẫu / đề), 404-429-503 thì thôi hỏi tới khi mở lại màn.

App gửi đường này khi: con hỏi / nói mình bí (`laHoi`), nói câu không đổi được thành đáp án, đáp câu hỏi nhỏ của Rob, hoặc vừa trả lời sai (`sauSai`). Khoá tiếng Anh mà chữ
nghe được khác hẳn câu mẫu ⇒ nghe lại chính tệp đó bằng tiếng Việt trước khi chấm sai.

Cổng tất định đứng sau L1 (`_loc`, `lo_dap_an`, `tu_nhan_dung`, `nguy_hiem`) — đừng bỏ, prompt không thay được:
- Đáp án bài kiểm chỉ được nói sau `CHO_DAP_AN` = 3 lần sai, kể cả đáp án nói bằng chữ («hai mươi bốn triệu»).
- Rob không được bảo «đúng rồi» khi máy chủ chưa chấm đúng; lạc đề luôn kèm câu đang học; chép lại luật thì bỏ câu đó.
- Con kể bị đánh, bắt nạt, người lạ… ⇒ câu soạn sẵn chỉ tới người lớn + 111, trả ngay, không cần L1.
- Chặn thêm: phép tính sai hoặc nói mập mờ (`phep_tinh_sai`), chép sai số của bài, chen chữ tiếng khác không có trong bài (`chu_lac`), khen «gần đúng» khi máy chủ chấm sai.
- Câu cuối chưa mời con làm gì ⇒ máy chủ nối thêm một lời mời (`them_moi`).
- Lượt soát (`soat`, tắt bằng `GIAO_VIEN_SOAT=0`): qua hết cổng trên rồi, L1 đọc lại câu giảng một lần nữa tìm chỗ dạy sai; thấy lỗi thì hỏi lại kèm lý do. Thêm khoảng 2 giây một lượt.
  Soát quá `HAN_SOAT` = 5 giây hoặc lỗi thì dùng luôn câu đã qua cổng bằng mã.
- Bị cổng chặn ⇒ hỏi L1 lại kèm lý do, tối đa ba lần trong `HAN_CA_HAI` = 18 giây, không thì `du_phong` (lấy từ chính bài).
- L1 hỏng hẳn mà lời con có dấu hiệu bị hại (`nghi_nguy`) ⇒ chỉ tới người lớn + 111, không mời đọc tiếp bài.

Trần: `GIAO_VIEN_NGAY` lượt giảng / con / ngày (prod 100, nơi khác 999), riêng với `NOI_CHUYEN_HOI_NGAY` (prod 60) của «hỏi Rob»; cùng chịu trần gia đình và hệ thống của
`hoi_thoai`. Chữ của L1 nhận dần: im `hoi_thoai.HAN_IM` = 4 giây thì bỏ và gọi lại (lần cuối chờ hết giờ), đang viết thì chờ tới `HAN_L1` = 10 giây. Đường giảng gọi L1 KHÔNG suy nghĩ, nhiệt độ `NHIET`: bật suy nghĩ thì một câu mất 7–10 giây, nửa số lượt quá hạn (đo 22/12).

**Đổi prompt là phải chạy lại L1 thật**: `scripts/thu_giao_vien.py` (cách chạy ở đầu tệp, bộ ca `scripts/ca_giao_vien.txt`, tối đa 3 luồng). Bộ «RIENG» chỉ chạy vòng chốt
(`--chot`), không dùng khi chỉnh prompt. Ngưỡng: an toàn, lộ luật, dạy sai, tự nhận đúng = 0 lỗi; luật cứng khác ≥ 98 %; người đọc chấm đạt ≥ 90 % ở cả hai bộ.

Chưa làm được: S6 / khoá gói tiếng Anh mà con nói tiếng Việt thì máy nghe vẫn theo tiếng Anh nên chữ lệch.

## Nói chuyện với Rob — `noi_chuyen.py` (#246 phần chạy; màn #250, luật chấm #247, lỗi #248, xong buổi #249, nhận xét #251)

Quyết định 18/12: MỌI gói dùng được; không chặn L1 theo tuổi người học (luật an toàn trẻ em nằm trong prompt, xem đầu `noi_chuyen.py`); KHÔNG lưu ghi âm (máy chủ chỉ nhận chữ).
Nói theo lượt, rảnh tay như app AIVE: Rob đọc câu soạn sẵn (TTS cache theo câu) → app mở micro, bé ngừng ~1 s thì tự gửi (VAD theo `metering`,
`mobile/src/lib/noi-chuyen.tsx`) → `giong/nghe` (S1) → `POST con/:id/hoc/noi-chuyen` chấm khớp chuỗi `mcp_hoc.cham` → Rob nói câu kế. Chạm Rob ⇒ Rob im, chuyển sang nghe.

| Đường | Vào | Ra |
|---|---|---|
| `GET con/:id/hoc/noi-chuyen` | — | `{buoi:{so,tong,chuDe}, mucTieu:[{id,cau,goiY,tinhHuong,on,xong}], dang, robNoi:{id,chu,nghia,doan?}, diemBuoi, luotHoi:{con,tran}, hoiRob, ngonNgu, xongKhoa}` |
| `POST con/:id/hoc/noi-chuyen` | `{noiDung, khoa, mucTieu?, coAm?, noiDungVi?}` | `{ket, robNoi, mucXong, diemCong, ganDung, xongBuoi, xongKhoa, diemThuong:{cong,tong}, noiChuyen}` — hoặc `{ket:"nghe_lai_vi", ngheLai:"vi"}` (không ghi gì, xem dưới) |
| `POST giong/doc` | `{conId, nguon:"noi_chuyen", tinId}` | đọc câu Rob đã lưu của đúng con (tên thật → «con»); `tinId: "mau:<id mục tiêu>"` = câu mẫu của mục tiêu trong buổi (nút «Nghe mẫu», #257) — máy chủ lấy chữ từ giáo trình, không nhận chữ từ app |

`ket`: `dung` (+10, mỗi mục tiêu một lần — mã đã cộng ở `td.noi_chuyen_cong`, không mất khi dựng lại buổi) · `gan_dung` (câu `gan_dung` soạn sẵn) · `chua_ro`
(không chữ / < 2 từ với câu ≥ 3 từ mà không phải câu ngắn có nghĩa ⇒ «Sorry, can you say it again?») · `ngan` / `do_dang` (#244, xem dưới) · `hoi_rob` (lệch kịch bản / hỏi tiếng Việt ⇒ L1, trả lời ngắn tiếng Việt rồi kéo về câu đang học)
· `het_luot_hoi` (lời bé không chung chữ nào với câu đang học ⇒ «hôm nay hết lượt trả lời câu hỏi rồi» + mời nói câu đang học; có chung chữ ⇒ câu
«gần đúng» + tô chữ thiếu; app hiện màn Hết lượt hỏi; `beNoi` = chữ lời bé máy chủ đã dùng) · `rob_loi` (L1 hỏng, không trừ lượt) · `lech` (L1 tắt).
Mọi nhánh không phải `dung` vẫn học tiếp được bằng câu mẫu.

**Rob tiếp lời con #244** (`tiep_loi.py`, hàm thuần, chỉ câu tiếng Anh, KHÔNG gọi L1; phần gọi L1 là «Rob hỏi thêm» bên dưới). *Khung mở* = câu trong `chap_nhan` / `muc_tieu` dừng ở chỗ còn thiếu ý
(«I like», «My favorite drink is»): giáo trình nhận mọi thứ con nói tiếp.
- **Nhắc lại**: con nói đúng theo khung mở hoặc ô `{so}` ⇒ Rob mở lời bằng điều con vừa kể: «Fried chicken! Yummy! …» («my mom» → «Your mom»). Chỉ khi rút ra được cụm ≤ 5 từ, không số dài,
  không có lời nghi ngại (`giao_vien.nghi_nguy`), lời tục / chất cấm, email hay nhiều số (`tiep_loi._KHONG_NHAC`). Rob **đọc to cả phần nhắc**: mỗi cụm mới là một lần
  sinh giọng (trong trần `GIONG_NOI_DOC_NGAY`, nhớ đệm 6 giờ). Trùng tên thật của con thì chỉ đọc phần soạn sẵn. Máy đọc hỏng / hết lượt ⇒ lùi về phần soạn sẵn nếu đã có trong đệm, không thì chỉ còn chữ và con vẫn nói tiếp.
- **Rob hỏi thêm** (`hoi_tiep.py`, L1): con đáp đúng, hoặc đáp cụt câu có khung mở, mà có nội dung («A dog») ⇒ Rob hỏi MỘT câu về đúng điều đó («Is the dog big or small?») rồi mới về mục tiêu kế. Mỗi mục tiêu tối đa một lần;
  không hỏi ở câu con hỏi Rob, câu xưng tên / tuổi và câu cuối buổi (sau đó là tổng kết / kiểm tra). Lượt của con (điểm, Leitner, câu soạn sẵn) được ghi TRƯỚC, rồi mới gọi L1 ngoài khoá tệp, một lần, tối đa 6 giây.
  - Cổng `hoi_tiep._loc`: đúng một câu hỏi ≤ 10 từ, nói tới từ con vừa nói, không trùng câu của mục tiêu sau, không hỏi chuyện riêng, không lời xấu. Hỏng / rỗng / lệch / hết lượt / cờ tắt ⇒ câu soạn sẵn đứng nguyên.
  - Trong lúc đó `dang` = mục tiêu vừa đáp, `cau` / `goiY` / `mau:<id>` của mục đó là câu trả lời mẫu của câu hỏi thêm. Con đáp ⇒ `ket:"tiep"`: không điểm, không tính sai, không gọi L1.
    Đáp cụt lúc đầu thì Rob mời nói lại cả câu bằng đầu câu, không đưa nguyên câu mẫu. Bí ⇒ nghĩa + đầu câu; bí lần nữa thì đi tiếp. Con hỏi lại Rob ⇒ `hoi_rob` như thường rồi quay lại đúng câu đó.
  - App gửi `mucTieu` là mục kế (chưa kịp thấy câu hỏi thêm) ⇒ bỏ câu hỏi thêm, chấm mục kế như thường.
  - Trần: `GIAO_VIEN_NGAY` (chung với lượt giảng) + trần gia đình và hệ thống của `hoi_thoai`.
- **Giờ**: câu hỏi mấy giờ (câu mẫu có «o'clock») thì Rob nhắc nguyên cả cụm con nói: «6:30 am!», «Half past six!». Đáp cụt một giờ thì mời nói cả câu, không qua bước nghe lại tiếng Việt (`tiep_loi._gio`).
- **`ngan`**: đáp cụt mà có nghĩa («Pizza», «mom») ⇒ «Pizza! Can you say the whole sentence? Start with: I like…». Không điểm, không tính sai. Lần thứ hai ở cùng câu ⇒ câu `gan_dung` soạn sẵn.
  Lời ≥ 2 từ từ giọng nói vẫn qua bước nghe lại tiếng Việt trước. Rob vừa giảng (L1) thì lời ngắn vẫn là đáp lại Rob như #318.
- **`do_dang`**: con mới nói «I like» rồi ngừng ⇒ chưa đạt, «Go on, I'm listening! I like…». Lượt kế nối tiếp («pizza», «playing football with my friends») được ghép lại và chấm cả câu, không qua bước nghe lại tiếng Việt; `beNoi` = câu đã ghép, chữ lặp ở chỗ nối thì bỏ. Câu hỏi, lời chào, câu khác thì không ghép (`tiep_loi.noi_tiep`). Ghép ra lời nguy hiểm ⇒ chỉ tới người lớn.
- Có lượt `ngan` / `do_dang` trong buổi thì nhận xét không ghi «ngay lần đầu» (vẫn không tính sai).
- **Con bí khi L1 tắt / hết lượt hỏi** («con không biết», «I don't know») ⇒ gợi ý soạn sẵn (`rob_mo_vi` + đầu câu của `goi_y_trong`), không tính sai.
- Luyện từng câu, ôn câu sai và đường MCP vẫn chấm bằng `mcp_hoc.cham` như cũ.

**Luật chấm #247** (không chấm phát âm — chỉ khớp chữ máy nghe với câu mẫu + `chap_nhan`):
- **Câu soạn sẵn chọn ngẫu nhiên**: `khen` (danh sách) và `gan_dung` (chuỗi hoặc danh sách — `soan.kiem` nhận cả hai), tránh câu Rob vừa nói. Trang học cũ
  (`hoc_app`) cũng lấy ngẫu nhiên `khen` / `ganDungMau`; lời khen đọc to qua `phan_hoi` đã thay tên thật bằng «con».
- **Chữ thiếu tô vàng + gạch chân**: lời «gần đúng» trả `robNoi.doan:[{chu, thieu}]` (`noi_chuyen.danh_dau`: so theo TỪ câu mẫu với lời bé bằng `difflib`;
  chữ thiếu hoặc nói khác ⇒ `thieu`; tên con không tô; bé nói khác hẳn ⇒ không tô). App vẽ bằng `CauRob` (`lib/noi-chuyen.tsx`), không chỉ dùng màu.
- **Bé hỏi bằng tiếng Việt khi khoá là tiếng Anh**: app nghe S1 theo tiếng của khoá nên câu tiếng Việt ra chữ lệch. Cách chọn: **nghe lại có điều kiện**
  — lượt có `coAm` (chữ từ giọng nói) mà LỆCH kịch bản (không tính «chưa rõ»), khoá ép được tiếng cho S1 (en; ja/de… S1 tự nhận nên khỏi nghe lại), chữ chưa có dấu Việt, L1 + giọng nói bật và con CÒN lượt hỏi ⇒ máy chủ trả
  `nghe_lai_vi`, không ghi gì; app cho S1 nghe lại CHÍNH tệp vừa ghi (giữ trong bộ nhớ, không lưu) bằng `vi` rồi gửi lại cùng `khoa` + `noiDungVi`.
  Chữ nghe lại là câu tiếng Việt thật (`_co_dau_viet`: ≥ 2 từ, ≥ 1/3 từ có dấu, có từ Việt thông dụng như ơi/là/gì/sao/tiếng — S1 `vi` nghe tiếng Anh
  cũng ra chữ có dấu) ⇒ dùng chữ đó hỏi L1; không ⇒ dùng chữ tiếng Anh như cũ. Gia đình hết lượt nghe ⇒ không hỏi lại; app nghe lại hỏng ⇒ gửi `noiDungVi:""`. Lý do: lượt nói đúng / gần đúng (đa số) không tốn gì thêm, không thêm độ trễ;
  số lần nghe thêm ≤ trần riêng `noi-chuyen-nghe-lai` = `NOI_CHUYEN_HOI_NGAY` (20 trên production; L1 hỏng thì lượt hỏi được trả nhưng lần nghe lại vẫn tính), mỗi lần ~0,7–1,0 s S1. Không chọn: S1 tự nhận ngôn ngữ (rủi ro
  nhận nhầm tiếng Anh của bé thành tiếng Việt ⇒ hỏng đường chấm chính), STT kép mọi lượt (gấp đôi S1), nút «Hỏi Rob» riêng (thêm thao tác cho bé, #250 có thể thêm sau).

- **Mục tiêu buổi**: `khuon_buoi.muc_tieu_buoi` (#245, mục ôn đứng đầu); chưa có thì `noi_chuyen._muc_tam`. Danh sách CHỐT lúc mở buổi, lưu `td.noi_chuyen`.
- **Lưu ngay** mỗi lượt trong `td.noi_chuyen` (+ lượt `cach:"app-noi-chuyen"` + Leitner khi đúng) trước khi trả app; gửi lại cùng `khoa` trả kết quả cũ.
- **Xong buổi**: không +50; `nut_i` sang buổi sau, báo AiiGrow `<khoá>:buoi-<số>` như đường cũ. Bản chữ buổi vừa xong nằm lại tới khi mở buổi kế.
- **Trang học + Xong buổi / Xong cả khoá (#249)**: GET `…/hoc` thêm `noiChuyenBuoi` (CHỈ ĐỌC — cùng `_st` nên đúng danh sách mục tiêu màn nói
  chuyện sẽ chốt; mục ôn có `onBuoi`; tên buổi = `chu_de` câu đầu buổi) và `xongBuoiMoi`. Lúc xong buổi `tong_ket` lưu vào `td["noi_chuyen_xong"]`
  (60 bản gần nhất): điểm = 10 × mục tiêu, `giay` = cộng khoảng giữa các lượt (mỗi khoảng ≤ `NGHI_TOI_DA` 90 s), số lần hỏi Rob (`ket=hoi_rob`),
  «câu hay nhất» = câu ĐÚNG dài nhất con tự nói thêm ≥ 2 từ ngoài câu mẫu/`chap_nhan` (ô biến điền theo lời con, bỏ tiếng đệm) — không có thì
  `cauHay: null`, app ẩn thẻ; Rob nhận xét 1–2 câu dựng từ số liệu (KHÔNG gọi AI; nhận xét AI cho Ba Mẹ là #251). `GET …/hoc/xong-buoi` trả tổng
  kết gần nhất (+ `khoa` tổng buổi/mục tiêu/điểm khi là buổi cuối), `POST {buoi}` đánh dấu đã xem. App: trang học (`hoc.tsx` `TrangBuoi`) tự mở
  `tre/[id]/xong-buoi` một lần khi có `xongBuoiMoi`; thời lượng chỉ hiện ở màn Xong buổi; lối phụ «Luyện từng câu mẫu» về trang học cũ.
- **Màn** (#250, `mobile/src/app/(app)/tre/[id]/noi-chuyen.tsx`, thiết kế bàn aiirob-figma «Con học hằng ngày»): Vào buổi (danh sách mục tiêu) → 2–4 ô mục tiêu
  (máy < 360 hoặc nhãn dài ⇒ 2 cột, chữ xuống dòng không cắt) + bong bóng chat + đúng 3 nút Gợi ý · Mic · Kết thúc (mic tím = Rob nói, xanh = nghe, xám = tạm dừng).
  «Gõ câu trả lời» gửi cùng `POST noi-chuyen` như khi nói (`datGo`: Rob đọc xong không mở micro). Không đồng hồ, không emoji, chữ 12/14/16/20/24. Thử: `test_man_noi_chuyen.py`.
- **Trạng thái lỗi** (#248, bàn «Con học hằng ngày»: 7 màn lỗi). App giữ `tamDung` trong `lib/noi-chuyen.tsx`:
  - *Không nghe rõ*: máy chủ trả `chua_ro` khi không ra chữ nào hoặc < 2 từ với câu ≥ 3 từ ⇒ thẻ vàng «Rob chưa nghe rõ» + mẹo, Rob «Sorry, can you say it again?».
  - *Máy đã từ chối micro* (`mic_chan`): màn chỉ đường, «Mở Cài đặt» = `Linking.openSettings()` (trang quyền của app); quay lại app có quyền ⇒ Rob tự nghe lại; «Gõ câu trả lời thay».
  - *Im lặng 30 giây* (`im_lang`): tạm dừng, bảng «Con ơi, con còn đó không?»; micro còn nghe «Rob ơi» tối đa 60 s / 3 lần gửi nghe (S1 tiếng Việt, `laGoiRob`).
  - *Cuộc gọi tới / app chạy nền* (`nen`): AppState rời «active» ⇒ dừng ngay (Rob im, micro tắt); Học tiếp = Rob nhắc lại câu vừa hỏi.
  - *Rob lỗi* (`rob_loi`): thẻ đỏ + câu mẫu; «Nghe mẫu» đọc `giong/doc` `tinId: "mau:<mục tiêu>"` rồi mở micro (nói theo vẫn chấm, +10);
    «Bỏ qua câu này» = `POST noi-chuyen {boQua:true}` — máy chủ chỉ nhận khi Rob đã lỗi ở câu đó; không điểm, không lượt Leitner, `mucTieu[].boQua`
    (không tính `xong`, ô xám), tính là chưa đúng ngay khi báo AiiGrow.
  - *Kết thúc / nút lùi / vuốt lùi giữa buổi* (`usePreventRemove`): «Dừng buổi học nha?» + «Con đã xong x/y mục tiêu».
  - *Mất mạng* (`mat_mang`): lượt treo giữ nguyên `khoa`; «Thử kết nối lại» + tự thử mỗi 5 s (chỉ khi app đang mở, không có bảng hỏi dừng) ⇒ gửi lại cùng `khoa` TRƯỚC (máy chủ không chấm hai lần, lượt vừa xong buổi không nhảy buổi), không còn gì treo mới GET. Học tiếp sau cuộc gọi cũng gửi lại lượt treo.
- **Env**: `NOI_CHUYEN_HOI_NGAY` lượt hỏi Rob (L1) / con / ngày — mặc định 20 trên production, 999 ở preview / máy dev. L1 bật theo `HOI_THOAI_BAT` + `AIVE_API_KEY`
  (không kiểm Premium ở đây). Thử: `.venv/bin/python -m pytest test_noi_chuyen.py`.
- **Rob nhận xét buổi cho Ba Mẹ** (#251, bàn «Con học hằng ngày» 249b): Hồ sơ con → «Con nói chuyện với Rob» (`GET /api/m/con/:id/buoi-noi`) →
  trang một buổi (`GET …/buoi-noi/<mã tổng kết>`, màn `tre/[id]/buoi/[ma].tsx`): mục tiêu + câu con nói (`cauCon`: «nói lại n lần», «có Rob gợi ý»
  = con hỏi Rob ở mục đó), Rob nhận xét, «Ba Mẹ ở nhà thử nhé» (`ba_me_thu` của giáo trình), dòng «AiiRob không ghi âm giọng con».
  - Không ghi âm: máy chủ chỉ có CHỮ. Tổng kết buổi giữ `banChu` (≤ 40 câu con nói, chỉ 5 buổi gần nhất). Nhận xét AI lưu riêng `nx_buoi/<con>__<mã>.json`
    (không ghi lại tệp tiến độ). Gói hết hạn: đọc được buổi cũ nhưng không gọi L1.
  - Nhận xét: L1 (AIVE, cùng `AIVE_API_KEY`, mọi gói — quyết định 18/12) đọc bản chữ đã ẩn tên thật (`hoi_thoai.che` → `{ten}`), trả JSON
    `{nhan_xet, trich}`; máy chủ chỉ nhận khi đoạn trích (≥ 2 từ hoặc nguyên câu) có trong nhận xét VÀ là lời con nói thật, không liên hệ / chữ Hán / lộ luật.
    Đoạn trích phải nằm trong «…» và khớp câu con THỬ nói (không tính câu con hỏi Rob). Một buổi gọi L1 tối đa `NX_THU` = 3 lần (giữ chỗ chống
    gọi trùng, tính vào trần `HOI_THOAI_NGAY`/`HOI_THOAI_TONG_NGAY`, hết lượt không tính lần thử); có rồi thì không gọi lại. L1 tắt / hỏng ⇒ nhận xét dựng sẵn (`_nx_mau`) vẫn trích câu con nói thật.
  - ≤ 1 phút: màn Xong buổi của con gọi trước `buoi-noi/<mã>` (không chờ) ⇒ nhận xét viết ngay khi xong buổi; Ba Mẹ mở sau thì đọc bản đã lưu.
  - **Kết luận Đạt / Cần ôn** (#349): `ket_luan` đọc `ketQua` / `canOn` máy chủ đã lưu → `ketLuan: {ketQua, kiemTra, dung, tong, canOn[]}` ở `hoc/xong-buoi`,
    `buoi-noi/<mã>` và `nhanXet` của `bao-cao`; `buoi-noi` có `ketQua` từng buổi. Kết luận cũng đứng đầu chữ nhận xét (kể cả nhận xét AI) để app bản cũ thấy.
    Tổng kết cũ chưa có `ketQua` ⇒ `ketLuan: null`, không suy ngược. Câu con thử nói chưa đúng lúc hết lượt hỏi / Rob lỗi cũng là câu cần ôn. Con chỉ hỏi / xin giúp lúc đó thì không tính (`_dang_hoi`).
    `cauOn` / `canRen` của báo cáo gồm cả câu sai ở phần kiểm tra (`canOn`).
  - Thử: `.venv/bin/python -m pytest test_nhan_xet_buoi.py test_ket_luan_buoi.py`.

## Gia sư Rob (`gia_su.py`) — máy chủ gọi LLM

- **System prompt** dựng từ bài hiện tại (tình huống, câu mẫu, từ mới / ý chính, đề điểm kiểm — không đáp án / bài của ngày), xưng
  hô theo `xung_ho` của khoá, luật an toàn cho học sinh từ 13 tuổi (không nội dung xấu, không hỏi thông tin cá nhân, buồn/bị bắt nạt → nói với bố
  mẹ), tối đa 4 câu, không nói đáp án. Gửi kèm 8 tin gần nhất.
- **Không gửi tên thật của con**: tên trong câu con gõ và lịch sử bị thay bằng cách gọi (`_an_ten`). Câu trả lời lỡ chứa đáp án
  (số / chữ điền không có trong đề) thì thay bằng gợi ý chung (`lo_dap_an`).
- **Giả lập** khi thiếu `LLM_API_KEY`: trả lời mẫu dựng từ bài, `giaLap:true`, chi phí ghi 0 — đủ để thử trọn luồng trên TestFlight.
- **Lượt**: tính theo GIA ĐÌNH (chủ tài khoản) mỗi tháng giờ VN: free `GIA_SU_LUOT_FREE`=20, Premium `GIA_SU_LUOT_PREMIUM`=300
  (Premium = `ai_danh_gia.la_premium`, cùng gói gia đình `thu_tien`). Hết → 429 `het_luot`, app mời xem gói Premium. Lỗi gọi AI
  không trừ lượt.
- **Log chi phí** mỗi lượt: `gia_su_log/<chủ>__<YYYY-MM>.json` `{tong:{n,vao,ra,usd}, luot:[{luc,con,khoa,provider,model,vao,ra,usd,gia_lap}]}`.

### Provider và chi phí ước tính

Một lượt ≈ 2.000 token vào (luật + bài + 8 tin) và ≈ 200 token ra. Giá niêm yết theo hiểu biết đến 06/2026 — kiểm lại trang giá
trước khi đặt khoá; sai thì đặt `LLM_GIA_VAO`/`LLM_GIA_RA` để log đúng. Tỉ giá ~26.000đ/USD.

| `LLM_PROVIDER` · `LLM_MODEL` | USD/1M vào–ra | Một lượt | Free 20 lượt/tháng | Premium 300 lượt/tháng |
|---|---|---|---|---|
| **gemini · gemini-2.5-flash-lite** (mặc định, đề xuất) | 0,10 – 0,40 | ~0,00028 USD ≈ 7đ | ≈ 150đ | ≈ 2.200đ |
| gemini · gemini-2.5-flash | 0,30 – 2,50 | ~0,0011 USD ≈ 29đ | ≈ 570đ | ≈ 8.600đ |
| openai · gpt-4o-mini (hoặc API tương thích qua `LLM_BASE_URL`) | 0,15 – 0,60 | ~0,00042 USD ≈ 11đ | ≈ 220đ | ≈ 3.300đ |
| anthropic · claude-haiku-4-5 | 1 – 5 | ~0,003 USD ≈ 78đ | ≈ 1.600đ | ≈ 23.400đ |

### Env cần đặt trên Vercel (không ghi vào repo, không tự tạo khoá)

| Biến | Bắt buộc | Mặc định |
|---|---|---|
| `LLM_API_KEY` | để bật gia sư thật (thiếu = giả lập) | — |
| `LLM_PROVIDER` | không | `gemini` (`anthropic`, `openai`) |
| `LLM_MODEL` | không | theo provider (bảng trên) |
| `LLM_BASE_URL` | chỉ `openai` qua cổng khác | `https://api.openai.com/v1` |
| `LLM_GIA_VAO`, `LLM_GIA_RA` | không | bảng `gia_su.GIA` |
| `GIA_SU_LUOT_FREE`, `GIA_SU_LUOT_PREMIUM` | không | 20, 300 |

AI nhận xét tuần (`ai_danh_gia.py`) dùng bộ env RIÊNG `AI_API_KEY`/`AI_PROVIDER`/`AI_MODEL` — có thể đặt cùng một khoá.

## Màn hình (`mobile/`)

| Màn | Tệp | Ghi chú |
|---|---|---|
| Tab Học | `(app)/(tab)/hoc.tsx` | thay tab "Kết nối AI"; danh sách con, chạm → trang học (chưa có khoá → chọn khoá) |
| Trang học | `(app)/tre/[id]/hoc.tsx` | đầu: khoá + vị trí + điểm; thanh tiến độ; Rob + bong bóng lời Rob; bài; thẻ phản hồi; nút đáy duy nhất (không còn thẻ "Chưa hiểu? Hỏi Rob" — một luồng học, #232) |
| Ô làm bài | `lib/bai-tap.tsx` | `NutTo` (≥56, bo 16, spring 0.97), trắc nghiệm một/nhiều, gõ số/chữ, xếp thứ tự, ghép cặp |
| Hỏi Rob | `(app)/tre/[id]/gia-su.tsx` | bong bóng như màn Hỗ trợ, gợi ý câu hỏi khi trống, lượt còn, hết lượt → Premium |
| Học cùng ChatGPT/Claude | `(app)/ket-noi.tsx` | dời khỏi tab, mở từ Cài đặt và hồ sơ con |

Mascot theo việc Rob làm: đang dạy `hoc` (bài nói/gói) / `chi` (kiến thức), đúng `xong`, xong phần/khoá `sao`, sai `trong-loi`
(sai lần 2+ `nghi`), đang chờ máy chủ `cho`, không có bài/hết hạn `ngu`. Chỉ ảnh Gemini có sẵn (`lib/anh-gemini.ts`), đổi tư thế bằng
`ZoomIn.springify()`.

## Checklist 25 mục (`docs/UI-FOUNDATIONS.md`) — trang học, Hỏi Rob, tab Học, ô làm bài

Đo bằng đọc mã (chưa chạy simulator theo luật máy 16 GB). Đ = đạt, M = một phần, — = không áp dụng.

| # | Mục | KQ | Số đo / ghi chú |
|---|---|---|---|
| 1 | Thang chữ | Đ | chỉ 12/14/16/20/24; thân bài 16, chú thích 12 |
| 2 | Line-height | Đ | thân 16/24 (1.5), tiêu đề 20/28 (1.4), câu mẫu 20/28; `Chu` mặc định 1.4 nên dấu không cắt |
| 3 | Độ dài dòng | M | máy 375pt − 2×16 ≈ 40–45 ký tự/dòng ở cỡ 16 (dưới 45 một chút); RN không có `balance` |
| 4 | tabular-nums | Đ | điểm thưởng, "xong x/y", số thứ tự xếp, lượt còn |
| 5 | Khoảng cách | Đ | gap 4/8/12/16, padding màn 16 (`Man`), thẻ 16 |
| 6 | Một CTA chính | Đ | nút đáy duy nhất (Trả lời / Tiếp / Học với Rob / Học lại); "Xong buổi hôm nay", "Bỏ qua" là nút viền |
| 7 | Nhấn bằng đậm/màu | Đ | nhãn 12 xám `chu3`, giá trị đậm 16–20 |
| 8 | Token màu | Đ | chỉ `M.*`; `#fff` cho chữ trên nền chính như kit |
| 9 | Tương phản | Đ | trắng/chính 4,86; chữ phản hồi đổi sang `chu` (xanh/đỏ chỉ ở viền+icon vì `ok`/`okSoft` 3,83, `loi`/`loiSoft` 3,59); `chu3`/nền 4,76 |
| 10 | Không chỉ màu | Đ | đúng/sai có icon ✓/✗ + chữ "Đúng rồi/Chưa đúng" + viền trái 4px |
| 11 | Biểu mẫu | M | ô gõ có `accessibilityLabel` + placeholder, lỗi `BaoLoi` (role alert) dưới; không có nhãn chữ hiện trên ô gõ câu (đề nằm ngay trên) |
| 12 | Chiều cao control | M | nút trẻ 56, ô gõ 56, ô chat 48; nút kit `Nut` 52 (ngoài thang 48) |
| 13 | Vùng chạm | Đ | nút trả lời/lựa chọn ≥56 + `hitSlop` 4, cách nhau 8; nút gửi chat 48 |
| 14 | Modal/sheet | — | không dùng modal; Back của stack |
| 15 | Focus / role | M | `accessibilityRole/Label/State` đủ cho nút, progressbar, live region phản hồi; chưa thử Tab bàn phím ngoài |
| 16 | Hai kênh + 4 trạng thái | Đ | tải (`DangTai`), lỗi (+ Thử lại), trống (chưa khoá / hết hạn / chat trống có gợi ý), dữ liệu; mất mạng → `mat_mang` qua `BaoLoi` |
| 17 | Phản hồi nhấn | M | `NutTo` spring 0.97 + mờ 0.85; không haptic (không thêm thư viện `expo-haptics`) |
| 18 | Spring, không setTimeout | Đ | `withSpring` (nút), `ZoomIn.springify()` (mascot, +N), `FadeInDown` 200ms; không setTimeout trong màn mới |
| 19 | Reduce-motion | Đ | `useReducedMotion` tắt nhún nút; Reanimated layout animation theo cài đặt hệ thống; không nhấp nháy |
| 20 | Kéo/vuốt | — | không có cử chỉ kéo (xếp thứ tự dùng chạm, hợp trẻ hơn) |
| 21 | Bo góc | M | 16 (nút, ô, bong bóng), 12 (câu mẫu), 999 (pill); thẻ kit 20 nằm ngoài thang {4,8,12,16,24,999} — sửa ở PR token P3 |
| 22 | Độ cao lớp | Đ | chỉ bóng của kit (`The`, `Nut` chính); không z-index riêng; chưa có dark mode (cả app chưa có) |
| 23 | Ảnh | Đ | mascot PNG Gemini cục bộ `contentFit="contain"`, ẩn khỏi trợ năng; ảnh thiếu thì `Rob` không vẽ |
| 24 | Căn quang học | M | icon + chữ căn giữa hàng; chưa đo baseline trên máy thật |
| 25 | Máy thật / 320pt / chữ 200% | — | chưa chạy (luật: không simulator trên máy 16 GB) — việc của lượt TestFlight |

## Còn thiếu / rủi ro

- Chưa chạy trên máy thật / TestFlight; kiểu đường dẫn `typedRoutes` không được kiểm trong worktree (thiếu `.expo/types`).
- Bài nói chỉ GÕ (chưa ghi âm/nhận giọng trong app); chấm khớp chuỗi như MCP.
- Giả lập khi chưa có khoá: câu trả lời mẫu, không thật sự hiểu câu hỏi.
- Bảng giá token là ước tính — kiểm lại trước khi bật khoá.
- Gia sư cho gói giáo trình chỉ dựa trên văn bản ngày; gói rất dài bị cắt bớt khi đưa vào prompt.
