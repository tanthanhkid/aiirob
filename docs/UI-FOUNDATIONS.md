# UI Foundations — bộ luật UI/UX cho app AiiLab (AiiRob, AiiControl)

> Tự biên soạn theo danh mục chủ đề TypeUI UI Foundations (typeui.sh), không sao chép nội dung trả phí.

Nguồn kiến thức: Refactoring UI, Apple HIG, Material 3, WCAG 2.2, 12 nguyên lý hoạt hình Disney. Áp dụng cho React Native (iOS/Android) và web (React). 118 luật, 24 nhóm, mỗi luật gồm 1 dòng luật + 1 dòng "Kiểm:" trên RN. Mã luật = `nhóm/ví-dụ`, khớp danh mục trong `urls.txt`.

Quy ước số: pt (iOS) ≈ dp (Android) ≈ px logic RN. Lưới cơ sở 4; thang cách quãng 4/8/12/16/24/32/48/64.

---

## 1. text — Chữ

- **text/type-scale** Dùng thang chữ cố định 12/14/16/20/24/32/40, không tự chế cỡ lẻ; thân bài 16, chú thích tối thiểu 12.
  Kiểm: mọi `fontSize` trong style đều thuộc `theme.type`; grep số lẻ (13, 15, 17) là lỗi.
- **text/good-fonts** Chọn font có nhiều độ đậm (≥5), x-height cao, hỗ trợ đủ dấu tiếng Việt; tối đa 2 họ chữ. Mặc định font hệ thống (SF/Roboto) hoặc Inter/Be Vietnam Pro.
  Kiểm: gõ "Ắ Ề Ợ ữ ặ" cùng dòng, dấu không bị cắt/đè; `fontFamily` chỉ lấy từ theme.
- **text/font-smoothing** Web: bật `-webkit-font-smoothing: antialiased` trên nền tối để chữ khỏi béo; không áp lên nền sáng nếu chữ mảnh.
  Kiểm: web — xem chữ trắng trên nền tối ở màn Retina; RN tự xử lý, không cần thêm.
- **text/text-baseline** Đặt các phần tử cạnh nhau (chữ + số, nhãn + giá trị, chữ + nút) thẳng hàng theo đường cơ sở (baseline), không theo giữa hộp.
  Kiểm: RN `flexDirection:'row'` + `alignItems:'baseline'` cho cụm chữ khác cỡ; web `align-items: baseline`.
- **text/leading** Line-height thân bài 1.4–1.6 (16 -> 24), tiêu đề 1.1–1.25; chữ càng to khoảng dòng càng sát, chữ nhỏ càng thoáng. Tiếng Việt có dấu chồng nên không dưới 1.35.
  Kiểm: `lineHeight` luôn đặt tường minh; Text 16 có lineHeight 22–26; tiêu đề 32 có 36–40.
- **text/quiet-links** Link trong khối chữ dày không cần xanh chói; khác biệt nhẹ (đậm hơn + gạch chân mảnh, màu nhấn) là đủ, tránh rừng link xanh.
  Kiểm: đếm link trong một màn: >3 màu nhấn đậm cạnh nhau thì hạ xuống `fontWeight:'600'` + underline.
- **text/readable-alignment** Văn bản căn trái (LTR); không justify trên di động; chỉ căn giữa cho 1–2 dòng (tiêu đề, trạng thái rỗng). Số thì căn phải.
  Kiểm: `textAlign:'center'` chỉ xuất hiện ở Text ≤2 dòng; không có `textAlign:'justify'`.
- **text/tracking** Letter-spacing: chữ hoa nhỏ (nhãn, overline) +0.5 đến +1.5px; tiêu đề lớn ≥32 siết −0.5 đến −2%; thân bài để 0.
  Kiểm: `letterSpacing` chỉ đặt ở nhãn HOA và tiêu đề display; thân bài không có.
- **text/recognizable-links** Link phải nhận ra được không cần rê chuột: khác màu so với chữ thường và có gạch chân hoặc biểu tượng; tỉ lệ tương phản link/chữ thường ≥3:1.
  Kiểm: chụp màn hình thang xám — link vẫn phân biệt được với chữ thân.
- **text/clear-characters** Tránh cặp ký tự dễ lẫn (I/l/1, O/0) trong mã, OTP, ID: dùng font có 0 gạch/chấm hoặc monospace; chia nhóm 3–4 ký tự.
  Kiểm: ô mã/OTP dùng `fontFamily` mono + `fontVariant:['tabular-nums']`; thử chuỗi "Il1O0" xem phân biệt được.
- **text/contextual-punctuation** Dùng dấu đúng ngữ cảnh: “ ” thay " ", … thay ..., – cho khoảng số (5–10), × thay x, dấu cách không ngắt (U+00A0) giữa số và đơn vị ("5 kg", "20 phút").
  Kiểm: grep chuỗi UI tìm `"..."`, ` x `, `...`; đơn vị dính số dùng ` `.

## 2. text-wrap — Ngắt dòng

- **text-wrap/heading** Tiêu đề nhiều dòng cân bằng, không mồ côi một từ ở dòng cuối: web `text-wrap: balance` (≤6 dòng).
  Kiểm: web — thu hẹp cửa sổ, tiêu đề không còn dòng cuối 1 từ; RN: đặt `maxWidth` hợp lý + `numberOfLines`.
- **text-wrap/description** Đoạn mô tả/thân bài dùng `text-wrap: pretty` để tránh dòng cuối lẻ; RN thì chèn ` ` giữa 2 từ cuối.
  Kiểm: đoạn 2–4 dòng không kết thúc bằng một chữ đơn độc; câu có số + đơn vị không bị tách.
- **text-wrap/link** Link không bị bẻ ngang xấu: dùng `white-space: nowrap` cho link ngắn (≤3 từ), `overflow-wrap: anywhere` cho URL dài.
  Kiểm: URL dài trong Text RN có `ellipsizeMode:'middle'` hoặc rút gọn; thử chuỗi 80 ký tự không khoảng trắng, layout không vỡ.

## 3. line-length — Độ dài dòng

- **line-length/line-length** Dòng thân bài 45–75 ký tự (lý tưởng ~65); web `max-width: 65ch`; tablet/web đừng để chữ chạy hết bề ngang.
  Kiểm: RN tablet/web — bọc nội dung đọc trong `maxWidth: 600–680`, `alignSelf:'center'`; đo một dòng đầy ≤75 ký tự.

## 4. tabular-numbers — Số thẳng cột

- **tabular-numbers/tabular-numbers** Số thay đổi/xếp cột (tiền, điểm, đồng hồ, bộ đếm) dùng chữ số cùng độ rộng, khỏi giật khi đổi giá trị.
  Kiểm: RN `fontVariant: ['tabular-nums']`; web `font-variant-numeric: tabular-nums`. Đồng hồ đếm ngược thử 1:11 -> 0:00, không rung bề ngang.
- **tabular-numbers/table-alignment** Cột số căn phải (hoặc căn theo dấu thập phân), tiêu đề cột cùng phía; cùng số chữ số thập phân trong một cột.
  Kiểm: `textAlign:'right'` cho ô số; "1.250.000" và "980.000" thẳng hàng hàng đơn vị.

## 5. layout — Bố cục

- **layout/white-space** Thà dư khoảng trắng rồi bớt; mặc định thoáng: padding màn 16 (di động) / 24 (tablet), giữa khối 24–32, giữa mục cùng nhóm 8–12.
  Kiểm: không có hai khối khác nhóm cách nhau <16; mọi margin/padding là bội của 4/8.
- **layout/content-width** Nội dung có bề ngang tối ưu riêng, không kéo giãn theo màn: form ≤480, bài đọc ≤680, dashboard ≤1200; phần còn lại để trống.
  Kiểm: RN web/tablet — container có `maxWidth` + `width:'100%'`; xem ở 1440 px không có ô nhập dài 1200.
- **layout/flexible-grid** Lưới co giãn thay vì rộng cố định: dùng `flex`/`flexBasis`, `flexWrap`; thẻ có minWidth (~160) và tự xuống hàng.
  Kiểm: xoay ngang, đổi cỡ chữ hệ thống 200%, màn 320 pt — không cắt, không cuộn ngang.
- **layout/independent-sizes** Kích thước từng phần tử quyết định theo nội dung/ vai trò của nó, không ép bằng nhau chỉ vì đứng cạnh nhau (sidebar 240 cố định, nội dung `flex:1`).
  Kiểm: cột phụ có `width` cố định, cột chính `flex:1`; không dùng `width:'50%'` cho cột có nội dung khác bản chất.
- **layout/proximity** Gần = liên quan: khoảng cách trong nhóm nhỏ hơn giữa nhóm ít nhất 2 lần (8 vs 24); nhãn sát trường của nó hơn trường kế bên.
  Kiểm: che hết khung/đường kẻ vẫn nhìn ra nhóm; nhãn cách ô nhập ≤8, cách trường trên ≥16.
- **layout/weight-contrast** Cân bằng thị giác bằng tương phản độ nặng: một vùng nặng (ảnh, nút chính) cân với vùng nhẹ rộng; không rải ba vùng nặng ngang nhau.
  Kiểm: nheo mắt/làm mờ ảnh chụp màn hình — còn một điểm nhấn rõ, phần còn lại lùi.

## 6. hierarchy — Thứ bậc

- **hierarchy/importance** Mỗi màn một việc chính: một CTA nổi nhất, một tiêu đề lớn nhất; thứ cấp nhỏ/nhạt đi theo ba bậc (chính, phụ, mờ).
  Kiểm: đếm phần tử "nặng" (nút fill, chữ ≥24 đậm) trên màn: ≤2.
- **hierarchy/weight-not-size** Nhấn bằng độ đậm và màu trước, tăng cỡ chữ sau; dùng 2–3 độ đậm (400, 500/600, 700) — tránh 300 trên nền sáng.
  Kiểm: nhãn quan trọng đổi `fontWeight:'600'` đã đủ; không dùng cỡ lẻ để nhấn.
- **hierarchy/de-emphasize** Hạ bớt cái phụ thay vì phóng cái chính: chữ phụ dùng màu xám có tương phản vẫn ≥4.5:1 (ví dụ #5B6472 trên trắng), không dùng opacity thấp làm chữ.
  Kiểm: chữ phụ dùng token `textSecondary` (đã kiểm tương phản), không `opacity:0.4`.
- **hierarchy/data-labels** Với cặp nhãn–giá trị, giá trị là chính (to, đậm, tối), nhãn là phụ (nhỏ, xám); đừng in nhãn đậm bằng giá trị.
  Kiểm: thẻ chỉ số: giá trị 24/600 màu `text`, nhãn 12–14/400 `textSecondary`.
- **hierarchy/semantic-heading** Cấu trúc heading phản ánh nội dung, không phải kiểu dáng: một h1 mỗi màn, cấp không nhảy; kiểu hiển thị tách khỏi vai trò đọc màn hình.
  Kiểm: RN `accessibilityRole="header"` cho tiêu đề; web dùng h1–h3 đúng cấp, style bằng class.
- **hierarchy/action-hierarchy** Ba bậc nút: chính (fill màu nhấn), phụ (viền/tonal), ba (chữ trơn); hành động huỷ/nguy hiểm không giành màu với CTA chính; mỗi vùng tối đa một nút chính.
  Kiểm: màn có hai nút fill cùng màu cạnh nhau là lỗi; Xoá dùng màu danger, kiểu phụ trước khi xác nhận.

## 7. optical-alignment — Căn chỉnh quang học

- **optical-alignment/button-padding** Padding ngang nút ≈ 2× dọc (ví dụ 12 × 24, 8 × 16); nút có icon bên trái bớt padding phía icon ~4.
  Kiểm: nút 40 cao có `paddingHorizontal:20–24`, `paddingVertical:10`; nhìn ra cân đối, không "hình vuông".
- **optical-alignment/play-icon** Tam giác Play lệch vào giữa vòng tròn: dịch sang phải ~8–10% bề rộng icon, vì trọng tâm hình tam giác không trùng tâm hộp.
  Kiểm: nút play tròn — `translateX: +2` (icon 24) và nhìn có nằm giữa; không tin tâm hình học.
- **optical-alignment/icon-area** Icon cùng diện tích thị giác chứ không cùng hộp: hình tròn/vuông to hơn hình mảnh; chuẩn lưới 24 với vùng an toàn 2, đồ thị tròn vẽ vượt đường 1–2.
  Kiểm: xếp tab bar 5 icon — không icon nào trông to/nặng hơn; chỉnh `size` ±1–2 cho icon cá biệt.
- **optical-alignment/color-weight** Màu sáng/ độ bão hoà cao nhìn lớn hơn màu tối/xám; nút tối cạnh nút sáng cùng cỡ thấy không đều — chỉnh cỡ/padding bù.
  Kiểm: hai thẻ màu khác nhau cạnh nhau, che màu (thang xám) — trọng lượng còn đều.
- **optical-alignment/glyph-overshoot** Chữ tròn (O, C, S, o) vượt dòng 1–2% so với chữ phẳng; đừng "sửa" bằng cách cắt/cố định chiều cao hộp chặt đúng cap-height.
  Kiểm: không đặt `height` bằng đúng `fontSize` với `overflow:'hidden'` (cắt dấu và đuôi chữ); chừa lineHeight.
- **optical-alignment/case-scale** Chữ HOA nhìn lớn hơn chữ thường cùng cỡ: khi dùng nhãn HOA giảm 1–2 cỡ (12 thay 14) và thêm letterSpacing.
  Kiểm: `textTransform:'uppercase'` luôn đi cùng `fontSize` nhỏ hơn thân bài và `letterSpacing ≥0.5`.
- **optical-alignment/button-label** Nhãn trong nút căn giữa theo thị giác: dùng `lineHeight` bằng cap-height + đệm, `includeFontPadding:false` (Android) để tránh chữ trôi lên/xuống.
  Kiểm: Android `includeFontPadding:false` + `textAlignVertical:'center'`; so với iOS không lệch quá 1px.
- **optical-alignment/headline** Tiêu đề lớn có lề trái quang học: chữ cái cong (O, G, Q) thụt nhẹ ra ngoài hoặc chữ đầu dòng dịch −1–2px để cạnh trái nhìn thẳng.
  Kiểm: tiêu đề display ≥32 so mép trái với đoạn thân dưới nó: lệch nhìn thấy được thì dịch `marginLeft:-2`.
- **optical-alignment/hanging-punctuation** Dấu câu mở đầu (“ ‘ •) nằm ngoài lề để chữ thẳng hàng; trích dẫn lớn thụt âm bằng bề rộng dấu.
  Kiểm: khối trích dẫn — dấu “ treo ngoài bằng `marginLeft` âm (~0.4em), chữ thẳng cột với đoạn khác; danh sách bullet thẳng hàng chữ.
- **optical-alignment/text-weight-color** Chữ sáng trên nền tối trông đậm hơn; giảm một bậc độ đậm (600 -> 500) hoặc giảm độ sáng chữ (không #FFF thuần, dùng ~#EDEFF2).
  Kiểm: dark mode — so cùng màn sáng/tối; chữ tối không bị "bệu"; text token riêng cho theme tối.

## 8. color — Màu

- **color/palette-roles** Màu theo vai trò, không theo tên: `bg`, `surface`, `border`, `text`, `textSecondary`, `primary`, `success`, `warning`, `danger`, `info`; 1 màu thương hiệu + xám trung tính + 4 màu ngữ nghĩa.
  Kiểm: không có hex rải trong component; mọi màu lấy từ `theme.colors.*`.
- **color/shade-scale** Mỗi màu có thang 9–10 bậc (50…900); nền = bậc 50–100, viền 200–300, chữ trên nền nhạt 700–900, nút 500–600. Tối ưu bằng HSL, tự dựng không bằng `opacity`.
  Kiểm: token dạng `primary.50…900`; không dùng `rgba(…,0.1)` thay cho bậc nhạt trên nền bất kỳ.
- **color/saturation** Giảm bão hoà cho nền diện rộng (S ≤ 15%), chỉ nút/điểm nhấn mới bão hoà cao; xám nhuốm nhẹ màu thương hiệu (S 5–10%) trông liền lạc hơn xám thuần.
  Kiểm: nền màn/thẻ dùng bậc 50–100; thanh toàn màn xanh bão hoà là lỗi.
- **color/color-signals** Không dùng màu làm tín hiệu duy nhất (≈8% nam khó phân biệt đỏ–lục): luôn kèm icon, chữ, hình dạng. WCAG 1.4.1.
  Kiểm: giả lập mù màu (Xcode Accessibility Inspector/Chrome DevTools) — lỗi/thành công vẫn đọc được.

## 9. input-contrast — Tương phản

- **input-contrast/input-contrast** Viền ô nhập/control ≥3:1 so với nền (WCAG 1.4.11); viền #E5E7EB trên trắng (1.2:1) là không đạt, dùng ≥#8A93A0.
  Kiểm: đo viền với nền bằng công cụ tương phản; ô nhập có viền hoặc nền tách rõ.
- **input-contrast/text-contrast** Chữ thường ≥4.5:1, chữ lớn (≥24, hoặc ≥19 đậm) ≥3:1; placeholder cũng ≥4.5:1 nếu mang thông tin.
  Kiểm: đo mọi cặp `text/bg`, `textSecondary/surface` trong theme; ghi số đo cạnh token.
- **input-contrast/button-contrast** Chữ trong nút ≥4.5:1 so với màu nền nút; nút chính ≥3:1 so với nền màn; trạng thái disabled vẫn đọc được (không bắt buộc đạt nhưng phải nhận ra).
  Kiểm: nút vàng/xanh lá nhạt + chữ trắng thường trượt — dùng chữ tối hoặc đậm nền hơn.
- **input-contrast/tinted-text** Chữ màu (xanh, đỏ…) trên nền cùng tông nhạt: dùng bậc 700–800 của chính tông, không dùng chữ xám/đen cho nền màu; kiểm lại 4.5:1.
  Kiểm: huy hiệu "Thành công": nền `success.100`, chữ `success.800`, đo ≥4.5.
- **input-contrast/accessible-color** Màu nhấn phải đạt chuẩn ngay từ bậc token, không "chữa" sau: chọn bậc 600+ cho chữ/link trên trắng; có cặp token đã kiểm sẵn (onPrimary, onSurface).
  Kiểm: mỗi token nền có token `on*` đi kèm; có test tự động đo tương phản các cặp.
- **input-contrast/image-contrast** Chữ đè lên ảnh cần lớp bảo vệ: gradient tối 40–60% từ phía chữ hoặc nền mờ; đo tại điểm sáng nhất của ảnh.
  Kiểm: thử với ảnh trắng toàn phần và ảnh nhiều chi tiết; chữ vẫn ≥4.5:1; RN dùng `LinearGradient` hoặc lớp `rgba(0,0,0,.5)`.

## 10. forms — Biểu mẫu

- **forms/clickable-labels** Bấm nhãn là chọn/focus được control (checkbox, radio, switch, ô nhập); vùng bấm gồm cả nhãn.
  Kiểm: RN bọc hàng trong một `Pressable` có `accessibilityRole`/`accessibilityState`; web `<label htmlFor>`.
- **forms/label-selection** Nhãn nằm trên ô nhập, luôn hiện (không chỉ placeholder); không cho nhãn bị chọn nhầm khi bấm nhanh (`user-select:none` ở nhãn control).
  Kiểm: nhập xong nhãn vẫn còn; `accessibilityLabel` trùng nhãn nhìn thấy.
- **forms/recognizable-buttons** Nút nhìn ra là nút: có nền/viền/vị trí đặc trưng, nhãn là động từ ("Lưu hồ sơ", "Gửi bài"), không dùng "OK/Có/Không" chung chung.
  Kiểm: hộp thoại có nhãn nút nói rõ hệ quả; nhãn ≤3 từ.
- **forms/multiline-checkbox** Checkbox/radio có nhãn nhiều dòng: ô tích căn theo dòng đầu (không giữa khối), nhãn có `flex:1` để xuống dòng không đè.
  Kiểm: `alignItems:'flex-start'`, ô tích `marginTop` bù (≈ (lineHeight−20)/2); thử nhãn 3 dòng.
- **forms/searchable-select** Danh sách chọn >7 mục thì có ô tìm; >50 mục dùng autocomplete; ≤4 mục thì dùng nút phân đoạn/radio thay dropdown.
  Kiểm: chọn trường/lớp, quốc gia... — có `TextInput` lọc ở đầu sheet và gợi ý gần đây.
- **forms/checkbox-column** Nhiều checkbox xếp một cột dọc, thẳng hàng, khoảng cách 12–16 và hàng cao ≥44; tránh xếp ngang rối mắt.
  Kiểm: mỗi hàng `minHeight:44`; ô tích cùng một mép trái.
- **forms/slider-value** Slider luôn hiện giá trị hiện tại (số + đơn vị) và hai đầu mút; khi kéo, giá trị hiện to phía trên ngón; có cách nhập số chính xác nếu cần.
  Kiểm: `accessibilityValue={{min,max,now,text}}`; thumb ≥44 vùng chạm; giá trị tabular-nums.
- **forms/outside-box** Hướng dẫn, lỗi, ký tự đếm đặt ngoài (dưới) ô nhập, không đè lên bên trong; lỗi nằm dưới trường, màu danger + icon, cách ô 4–8.
  Kiểm: lỗi hiện dưới ô, `accessibilityLiveRegion="polite"`; ô nhập không đổi chiều cao khi lỗi xuất hiện (dành chỗ trước).

## 11. control-heights — Chiều cao control

- **control-heights/search** Ô tìm kiếm cao 40 (compact 32, thoải mái 48), bo tròn nhất quán với nút; icon kính lúp 20, nút xoá ≥44 vùng chạm.
  Kiểm: thang control 32/40/48 — ô tìm không 36/42; `hitSlop` cho nút xoá.
- **control-heights/pagination** Nút phân trang và ô chọn trang cùng một chiều cao với control cạnh nó (32 hoặc 40), chỗ bấm ≥44 trên di động (dùng `hitSlop`), số trang tabular-nums.
  Kiểm: thanh phân trang không lệch cao so với ô lọc cạnh; khoảng giữa ô ≥8.
- **control-heights/action-bar** Thanh hành động dưới cùng: nút cao 48–52 (di động), cách mép 16, chừa safe area; các nút trong một hàng cùng chiều cao.
  Kiểm: `useSafeAreaInsets().bottom` cộng vào padding; nút chính `minHeight:48`; nút phụ cùng cao.

## 12. target-size — Vùng chạm

- **target-size/toolbar** Nút trên thanh công cụ có vùng chạm ≥44pt (iOS) / 48dp (Android), dù icon chỉ 24; khoảng cách giữa các vùng chạm ≥8.
  Kiểm: `hitSlop={{top:10,bottom:10,left:10,right:10}}` hoặc `minWidth/minHeight:44`; bật "hiển thị vùng chạm" khi test.
- **target-size/dismiss** Nút đóng/bỏ qua dễ bấm hơn dễ nhìn: ≥44, ở góc cùng phía ngón cái nếu được; không để sát nút chính.
  Kiểm: nút × 24 có `hitSlop` 10–12; cách nút gần nhất ≥12.
- **target-size/pages** Chấm trang/tab nhỏ vẫn có vùng chạm ≥44 hoặc cho vuốt; đừng bắt người dùng nhắm chấm 6px.
  Kiểm: chấm 8px bọc `Pressable` `hitSlop 18`; hoặc chỉ cho vuốt, không cho bấm.
- **target-size/target-bounds** Vùng chạm không chồng lên nhau: hai `hitSlop` kề nhau bị cắt ở điểm giữa; WCAG 2.2 (2.5.8) tối thiểu 24×24 CSS px hoặc có khoảng cách tương đương.
  Kiểm: vẽ viền debug quanh `Pressable`; không có hai vùng chạm giao nhau.
- **target-size/modal-close** Modal/sheet phải đóng được: nút đóng ≥44, vuốt xuống, chạm nền mờ, nút Back Android; không bẫy người dùng.
  Kiểm: `onRequestClose` có xử lý; sheet có tay nắm 36×4 và vùng kéo ≥44 cao.
- **target-size/swipe-room** Cử chỉ vuốt cần chỗ: chừa ≥16–24 hai mép (tránh cử chỉ hệ thống quay lại/trang chủ); hàng vuốt-để-xoá không sát mép.
  Kiểm: nội dung quan trọng không nằm trong 20pt sát mép; carousel chừa vùng cử chỉ hệ thống.
- **target-size/unobscured-result** Ngón tay không che kết quả: hiển thị giá trị/gợi ý phía trên điểm chạm (callout slider, cầm kéo, bàn phím không chặn ô đang nhập).
  Kiểm: `KeyboardAvoidingView` + scroll tới ô đang focus; tooltip kéo nằm cách điểm chạm ≥48 phía trên.
- **target-size/carousel-edges** Carousel ngang để lộ ~10–20% thẻ kế (peek) báo hiệu cuộn được; điểm dừng `snapToInterval`, padding hai đầu bằng lề màn.
  Kiểm: `snapToAlignment`, `contentContainerStyle.paddingHorizontal:16`; thẻ rộng ≈ màn−48.
- **target-size/room-to-click** Phần tử bấm được cần khoảng thở: giữa hai đích bấm ≥8 (≥12 khi hay thao tác nhanh); với trẻ em (AiiRob) tăng lên ≥56 vùng chạm, ≥16 khoảng.
  Kiểm: màn trẻ em dùng `theme.target.kid = 56`; nút nguy hiểm tách xa ≥24 khỏi nút thường.

## 13. focus-visible — Dấu focus

- **focus-visible/focus-visible** Mọi phần tử tương tác có vòng focus rõ (viền 2px, offset 2, tương phản ≥3:1 với nền kề; WCAG 2.4.7, 2.4.11); chỉ hiện khi dùng bàn phím (`:focus-visible`), không `outline:none` trần.
  Kiểm: web Tab xuyên màn — mọi mục có vòng; RN web/Android TV/bàn phím phần cứng: style `focused`/`onFocus`; thứ tự Tab theo thứ tự đọc.

## 14. status-signal — Tín hiệu trạng thái

- **status-signal/status-signal** Trạng thái (đang tải, thành công, lỗi, offline, đã khoá) báo bằng ít nhất hai kênh: màu + icon/chữ; thông báo động có `accessibilityLiveRegion`/`role="status"`; đang tải >1s hiện spinner/skeleton, >10s hiện tiến độ hoặc cách hủy.
  Kiểm: tắt màu vẫn nhận biết; VoiceOver/TalkBack đọc "Đã lưu"; toast tồn tại ≥4–6s và không chứa nút duy nhất.

## 15. press-feedback — Phản hồi khi nhấn

- **press-feedback/button** Nhấn là có phản hồi trong ≤100ms: scale 0.97 (0.95–0.98) + đậm màu 1 bậc; thả ra trả về bằng spring; không để nút "câm".
  Kiểm: `Pressable` + Reanimated `withSpring(pressed ? 0.97 : 1, {damping:20, stiffness:300})`; Android thêm `android_ripple`.
- **press-feedback/bookmark** Hành động bật/tắt (thích, lưu) phản hồi tại chỗ: đổi icon + nảy nhẹ (scale 1 → 1.2 → 1, ~250ms) + haptic nhẹ; cập nhật lạc quan, hoàn tác nếu lỗi.
  Kiểm: `expo-haptics` `impactAsync(Light)`; `accessibilityState={{selected}}`; trạng thái đúng sau khi tắt mạng.
- **press-feedback/chip** Chip/thẻ chọn: nhấn thấy ngay nền đổi bậc + scale 0.98; đã chọn khác biệt không chỉ bằng màu (dấu ✓ hoặc viền dày).
  Kiểm: chip chọn có icon ✓ hoặc viền 2px; `accessibilityRole="button"`, `selected` đúng.

## 16. interruptible-motion — Chuyển động ngắt được

- **interruptible-motion/details** Mọi chuyển động có thể bị ngắt giữa chừng và đảo chiều mượt (giữ vận tốc hiện tại), không chờ xong mới nhận thao tác; dùng spring thay vì tween cố định.
  Kiểm: Reanimated `withSpring`/`withTiming` đặt trên shared value, chạm lại giữa chừng không giật; không `setTimeout` xếp hoạt cảnh.
- **interruptible-motion/sheet** Bottom sheet theo ngón tay 1:1 khi kéo, thả thì có đà (velocity) rồi bám điểm dừng gần nhất; chạm khi đang chạy thì bắt lại ngay.
  Kiểm: Gesture Handler `onEnd` dùng `velocityY` + `withSpring`; `@gorhom/bottom-sheet` snap points; chạm lúc đang trượt vẫn nhận.
- **interruptible-motion/popover** Popover/menu mở ~150–200ms (ease-out, scale 0.95→1 từ điểm neo), đóng nhanh hơn (~120ms); đóng giữa chừng thì quay lại đúng đường cũ, không nhảy.
  Kiểm: `transformOrigin` tại điểm neo; mở rồi đóng ngay không còn trạng thái treo; tôn trọng `reduceMotion`.

## 17. animation-principles — 12 nguyên lý hoạt hình (áp vào UI)

- **animation-principles/squash-stretch** Co giãn nhẹ truyền cảm giác chất liệu: nút nhấn scale 0.97, bật lại 1.03 rồi về 1; giữ thể tích (x co thì y giãn ~2–4%), không méo hơn 10%.
  Kiểm: biên scale trong [0.9, 1.1]; không áp cho phần tử chữ dày đặc.
- **animation-principles/anticipation** Dự báo trước hành động chính: lùi nhẹ 4–8px / scale 0.96 trong 80–120ms trước khi bay đi; kéo-để-làm-mới lộ trước ngưỡng.
  Kiểm: hành động lớn (gửi, xoá) có bước chuẩn bị ngắn; không kéo dài quá 150ms.
- **animation-principles/key-poses** Thiết kế vài tư thế then chốt (đầu–cuối–một điểm nhấn) rồi để máy nội suy; mỗi chuyển cảnh ≤3 key pose.
  Kiểm: bảng chuyển động ghi rõ trạng thái A → B (→ C) với opacity/translate/scale; không animate >3 thuộc tính/phần tử.
- **animation-principles/follow-through** Phần phụ trễ và vượt rồi lắng: thẻ dừng thì phần tử con đuổi theo ~40–80ms; spring có overshoot nhẹ (damping ratio 0.7–0.85), lắng ≤400ms.
  Kiểm: `withSpring` với `damping` vừa đủ có 1 nhịp dao động; không rung ≥3 chu kỳ.
- **animation-principles/easing** Vào = ease-out (cubic-bezier .2,0,0,1), ra = ease-in (.4,0,1,1), di chuyển trong màn = ease-in-out; không dùng linear cho chuyển vị (chỉ cho tiến độ, quay). Ưu tiên spring.
  Kiểm: `Easing.bezier(...)` hoặc spring; grep `Easing.linear` chỉ ở spinner/progress.
- **animation-principles/arcs** Vật chuyển động theo cung, không đường thẳng cứng: phần tử bay giữa hai điểm lệch trục thì dùng quỹ đạo cong (x ease khác y); chuyển hình dạng tay nắm tự nhiên.
  Kiểm: shared-element lệch chéo — animate x và y với timing hơi khác nhau (±40ms) tạo cung.
- **animation-principles/secondary-action** Động tác phụ làm nổi động tác chính nhưng không giành sự chú ý: tick ✓ vẽ sau khi nút chuyển màu, confetti nhẹ sau điểm số; luôn nhỏ, ngắn hơn chính.
  Kiểm: tối đa 1 hiệu ứng phụ mỗi hành động; phụ ≤60% thời lượng chính.
- **animation-principles/timing** Thời lượng: phản hồi nhấn 80–120ms, chuyển trạng thái nhỏ 150–200ms, panel/sheet 250–350ms, chuyển màn 300–400ms; không quá 500ms trừ minh hoạ. Đi ra nhanh hơn đi vào ~20%.
  Kiểm: hằng số `motion.fast=120, base=200, slow=320` trong theme; không có `duration` ngoài bảng.
- **animation-principles/exaggeration** Hoạt cảnh thêm sức sống nhưng đúng liều: trẻ em/AiiRob có thể phóng đại (overshoot 1.15, bounce) còn app quản trị/AiiControl phụ huynh dùng nhẹ (≤1.05).
  Kiểm: mức phóng đại cấu hình theo `theme.motionIntensity` (kid/standard/calm).
- **animation-principles/solid-drawing** Giữ cảm giác khối: bóng, độ sâu và phối cảnh nhất quán khi chuyển động; phần tử nâng lên thì bóng lan rộng và nhạt đi cùng lúc.
  Kiểm: card nâng khi nhấn giữ — `shadowRadius`/`elevation` tăng, `shadowOpacity` giảm; không có bóng đứng yên trong khi thẻ bay.
- **animation-principles/appeal** Chuyển động có cá tính nhưng nhất quán: một bộ đường cong + thời lượng cho cả sản phẩm; nhân vật/mascot có tính cách rõ; tôn trọng `prefers-reduced-motion` (đổi thành mờ dần/tức thời).
  Kiểm: `AccessibilityInfo.isReduceMotionEnabled` / `useReducedMotion()` — tắt chuyển vị, giữ mờ; không rung nhấp nháy >3 lần/giây (WCAG 2.3.1).

## 18. interaction-details — Chi tiết tương tác

- **interaction-details/responsive-drag** Kéo là bám tay: phần tử theo ngón 1:1 không trễ, bắt đầu kéo sau ngưỡng nhỏ (~8–10px), có rubber-band (hệ số ~0.55) khi vượt biên.
  Kiểm: `Gesture.Pan()` + `activeOffsetX([-10,10])`; chạy trên UI thread (Reanimated worklet), 60fps.
- **interaction-details/release-to-dismiss** Vuốt-để-bỏ: đóng khi quá ngưỡng quãng (>~35% chiều) hoặc vận tốc (>~800 px/s), không thì bật về; không mất dữ liệu nếu vô tình bỏ.
  Kiểm: điều kiện `translation > 0.35*H || velocity > 800`; form đang soạn hỏi lại trước khi đóng.
- **interaction-details/continuous-slider** Slider liên tục cập nhật kết quả khi kéo (không chờ thả), debounce phần nặng; có bước (`step`) và haptic ở mốc; giá trị chính xác không chỉ bằng thị giác.
  Kiểm: `onValueChange` cập nhật xem trước; `onSlidingComplete` mới ghi; thêm `accessibilityActions` tăng/giảm.
- **interaction-details/instant-selection** Chọn phải tức thì: đổi trạng thái chọn ngay khi chạm xuống/nhả, không đợi mạng; mạng chạy nền, lỗi thì hoàn tác kèm thông báo.
  Kiểm: UI cập nhật trong 1 frame sau `onPress`; tắt mạng thử — trạng thái đảo lại có toast.

## 19. concentric-radius — Bo góc đồng tâm

- **concentric-radius/simple-card** Bo góc lồng nhau: r_ngoài = r_trong + padding. Thẻ r=16 padding 8 → phần tử trong r=8; padding 12 → r=4. Không dùng cùng một bán kính cho cả hai.
  Kiểm: hàm `innerRadius(outer, padding)=max(outer-padding,0)`; ảnh trong thẻ không bo hơn khung.
- **concentric-radius/input-action** Ô nhập chứa nút hành động bên trong: nút r = r_ô − khoảng_đệm (ô r=12, đệm 4 → nút r=8); nút cách mép đều bốn phía.
  Kiểm: ô tìm có nút "Gửi" bên trong — khoảng hở đều quanh nút, cong song song.
- **concentric-radius/dropdown** Dropdown/menu: panel r=12; mục được chọn bên trong (đệm 4) r=8; mục sát mép không có góc nhọn đâm ra ngoài panel.
  Kiểm: hàng chọn/hover có lề 4 hai bên và `borderRadius:8`; `overflow:'hidden'` ở panel.
- **concentric-radius/navigation** Thanh điều hướng (tab bar nổi, sidebar): viền ngoài r lớn, tab đang chọn lồng bên trong r = r_ngoài − đệm; tab bar dạng viên nang dùng r = chiều cao/2 cho cả hai khi đệm = 0.
  Kiểm: tab chọn dạng pill trong thanh r=24 đệm 4 → r=20; góc song song, không lộ viền.
- **concentric-radius/alert-badge** Huy hiệu trên icon/avatar: bo trọn (r=h/2); cùng cạnh viền nền 2px để tách; huy hiệu trong banner r = r_banner − padding.
  Kiểm: badge số có viền 2px màu nền; chấm báo cắt đúng góc avatar tròn (đặt trên đường tròn ở 45°).
- **concentric-radius/tabs** Phân đoạn/tab dạng thanh: khung r=10, đệm 2–4, đoạn chọn r=khung−đệm; các đoạn bằng nhau, nhãn cân giữa.
  Kiểm: `SegmentedControl` tự dựng — đoạn chọn có `margin:2`, `borderRadius:8` trong khung 10; thang bán kính {4,8,12,16,24,999}.

## 20. depth — Chiều sâu / độ cao lớp (elevation)

- **depth/ethos-level-0** Mức 0 (nền màn hình, nội dung phẳng): không bóng, không viền; phân tách bằng khoảng trắng và đổi sắc nền nhẹ.
  Kiểm: `elevation:0`, không `shadow*`; thẻ liệt kê dày dùng viền 1px hairline thay bóng.
- **depth/ethos-level-2** Mức 2 (thẻ, hàng nổi nhẹ): bóng mềm nhỏ — offset y 1–2, blur 4–8, opacity 6–10%; luôn dùng bóng hai lớp (rộng nhạt + gần đậm).
  Kiểm: token `shadow.sm`; iOS `shadowOffset {0,1}` `shadowRadius 4` `shadowOpacity .08`; Android `elevation:2`.
- **depth/ethos-level-3** Mức 3 (header dính, thẻ nhấn giữ, dropdown): offset y 4, blur 12–16, opacity 10–14%.
  Kiểm: token `shadow.md`; dropdown phải nổi hơn thẻ phía dưới rõ rệt, không lẫn.
- **depth/ethos-level-5** Mức 5 (modal, sheet, dialog): offset y 12–24, blur 32–48, opacity 16–24% + nền mờ (scrim) 40–50% đen; chỉ MỘT lớp mức 5 mỗi lúc.
  Kiểm: token `shadow.xl` + `scrim rgba(0,0,0,.5)`; không có modal chồng modal.
- **depth/ethos-overlay** Lớp phủ (toast, tooltip, popover) cao nhất theo thứ tự z cố định: nội dung < sticky < dropdown < modal < toast; mỗi tầng một hằng số; bóng đổ hướng từ trên xuống nhất quán (ánh sáng 1 nguồn).
  Kiểm: `zIndex` lấy từ bảng `z={base:0,sticky:10,dropdown:20,modal:30,toast:40}`; nền tối dùng sáng nền thay bóng (bề mặt cao = sáng hơn 1 bậc).

## 21. images — Hình ảnh

- **images/photo-quality** Ảnh sắc nét ở mật độ 2–3×, đúng tỉ lệ (16:9, 4:3, 1:1), không méo, không vỡ; dùng `resizeMode:'cover'`/`object-fit` và điểm lấy nét (focal point).
  Kiểm: `Image` đặt `aspectRatio`; kiểm ở thiết bị 3×; ảnh nền có placeholder (blurhash).
- **images/asset-size** Tải đúng cỡ: ảnh hiển thị 300pt ở 3× → 900px, không gửi bản 4000px; ưu tiên WebP/AVIF, ảnh ≤200KB (thẻ), ≤500KB (hero); lazy-load ngoài màn.
  Kiểm: `expo-image` + `contentFit` + cache; DevTools/Network: không ảnh >1MB cho thẻ nhỏ; icon dùng SVG.
- **images/user-images** Ảnh người dùng tải lên không kiểm soát được: đặt khung tỉ lệ cố định + nền trung tính, cắt thông minh, lớp tối nhẹ nếu có chữ đè, avatar có chữ cái đầu dự phòng.
  Kiểm: thử ảnh dọc, ngang, ảnh nhỏ 50px, ảnh lỗi 404 — layout không vỡ; có `onError` placeholder.
- **images/image-outline** Ảnh có viền mờ/inset (1px, 8–10% đen) để rìa ảnh trắng/sáng không tan vào nền; không dùng viền màu đậm.
  Kiểm: avatar/ảnh sản phẩm nền trắng — `borderWidth: StyleSheet.hairlineWidth`, `borderColor: rgba(0,0,0,.08)`; viền bo cùng bán kính ảnh.

## 22. starting — Bắt đầu thiết kế

- **starting/feature-first** Bắt đầu từ tính năng, không từ khung: thiết kế màn cho việc người dùng cần làm trước (xem bài học, khoá máy con), chưa vẽ nav/footer/logo.
  Kiểm: bản phác đầu tiên chỉ có nội dung và thao tác chính; app shell thêm sau.
- **starting/detail-later** Chi tiết (màu, bóng, bo, hoạt cảnh) để sau khi bố cục xám (grayscale, đen–trắng) đã ổn; làm thấp-độ-trung-thực (low fidelity) trước, bút chì trước khi tô.
  Kiểm: duyệt wireframe thang xám cùng nội dung thật (không "Lorem ipsum") rồi mới áp token màu.

## 23. leveling — Nâng trình

- **leveling/notice-decisions** Để ý từng quyết định nhỏ: khi một thứ trông đẹp/xấu, hỏi tại sao rồi ghi thành quy tắc (token) để tái dùng; bắt chước có phân tích (đo khoảng cách, cỡ chữ, màu) các app tốt.
  Kiểm: mỗi lần review thêm ≥1 dòng vào nhật ký quy tắc / token mới nếu chưa có.
- **leveling/rebuild-practice** Luyện bằng cách dựng lại một màn app mình thích ở đúng pixel, rồi đối chiếu số đo; tránh chép mù, rút ra cặp số lặp lại (padding, cỡ, màu).
  Kiểm: bản dựng lại chồng lên ảnh gốc (overlay 50%) lệch ≤2px; ghi lại các số đã học.
- **leveling/personality** Cá tính từ lựa chọn nhất quán: bo góc, font, màu, giọng chữ, chuyển động — AiiRob vui tươi, nhiều bo tròn, màu sáng; AiiControl điềm tĩnh, đáng tin, phẳng hơn, xanh lam/xám.
  Kiểm: bảng "cá tính" mỗi app gồm bán kính, font, bảng màu, `motionIntensity`; màn mới đối chiếu được.
- **leveling/limited-choices** Giới hạn lựa chọn: ít thang cỡ chữ, ít bậc bóng, ít bán kính, một bảng màu; ít quyết định hơn thì nhất quán hơn. Nhiều hơn 7±2 lựa chọn trong menu thì nhóm lại.
  Kiểm: token đóng (union type), lint chặn giá trị ngoài thang; menu không quá 7 mục cùng cấp.

## 24. finishing — Hoàn thiện

- **finishing/defaults** Thay mặc định xấu: bỏ viền/outline trình duyệt mặc định (thay bằng focus-visible đẹp), thanh cuộn, vùng bôi chọn, màu nền chạm (`-webkit-tap-highlight-color`), nút/ô nhập mặc định hệ điều hành, favicon.
  Kiểm: web `-webkit-tap-highlight-color: transparent` + focus riêng; RN đã đặt `selectionColor`, `cursorColor`, `underlayColor`.
- **finishing/accent-borders** Điểm nhấn bằng đường viền màu: cạnh trái/trên thẻ 3–4px màu nhấn cho cảnh báo, mục đang chọn, trích dẫn; bo góc theo luật đồng tâm hoặc cắt thẳng.
  Kiểm: thẻ cảnh báo có `borderLeftWidth:4` màu ngữ nghĩa + icon + chữ (không chỉ màu).
- **finishing/backgrounds** Nền có chút kết cấu: gradient rất nhẹ (cùng tông, chênh ≤8% sáng), hoa văn, hình khối lớn mờ; không làm giảm tương phản chữ; trang trí `pointerEvents="none"`, ẩn khỏi trợ năng.
  Kiểm: chữ trên nền gradient vẫn ≥4.5:1 ở điểm tệ nhất; trang trí `accessibilityElementsHidden`.
- **finishing/empty-states** Trạng thái rỗng thiết kế thật: minh hoạ nhỏ + một câu nói rõ vì sao rỗng + một CTA ("Thêm bé đầu tiên"); không để màn trắng. Làm tương tự trạng thái lỗi, đang tải (skeleton), offline.
  Kiểm: mỗi danh sách có đủ 4 trạng thái: loading/empty/error/data; thử với DB trống.
- **finishing/fewer-borders** Bớt viền: tách bằng đổ bóng nhẹ, khác sắc nền, hoặc thêm khoảng trắng thay vì đường kẻ khắp nơi; danh sách dùng khoảng cách/khác sắc thay `borderBottom` từng hàng.
  Kiểm: đếm đường viền trên màn — nếu hơn ~4, thử bỏ và thay bằng khoảng cách; còn dùng thì hairline + màu `border`.

---

## Checklist rà soát màn hình (25 mục)

Dùng khi tự review màn trước khi báo xong. Mỗi mục đạt/không đạt kèm số đo.

1. [ ] Cỡ chữ chỉ thuộc thang 12/14/16/20/24/32; thân bài ≥16, chú thích ≥12.
2. [ ] Line-height đặt tường minh: thân 1.4–1.6, tiêu đề 1.1–1.25; dấu tiếng Việt không bị cắt.
3. [ ] Dòng đọc 45–75 ký tự; tiêu đề `balance`, đoạn `pretty`/không mồ côi.
4. [ ] Số đổi/xếp cột dùng `fontVariant:['tabular-nums']`, cột số căn phải.
5. [ ] Khoảng cách chỉ bội 4/8; trong nhóm nhỏ hơn giữa nhóm ≥2 lần; padding màn 16.
6. [ ] Mỗi màn có một CTA chính; ba bậc nút (chính/phụ/ba) rõ; tối đa 2 phần tử "nặng".
7. [ ] Nhấn bằng đậm/màu trước, cỡ sau; nhãn xám nhỏ, giá trị đậm lớn.
8. [ ] Màu lấy từ token vai trò; không hex rải rác; nền bão hoà thấp, nhấn bão hoà cao.
9. [ ] Chữ ≥4.5:1 (lớn ≥3:1); viền control & icon ≥3:1; chữ trên ảnh có lớp bảo vệ.
10. [ ] Không dùng màu làm tín hiệu duy nhất; có icon/chữ kèm; thử thang xám.
11. [ ] Biểu mẫu: nhãn luôn hiện trên ô, lỗi dưới ô (live region), bấm nhãn kích hoạt control.
12. [ ] Chiều cao control thuộc 32/40/48; hàng bấm ≥44; cùng hàng thì cùng cao.
13. [ ] Vùng chạm ≥44pt iOS / 48dp Android (trẻ em ≥56), có `hitSlop`; không chồng nhau, cách ≥8.
14. [ ] Modal/sheet đóng được bằng ×, vuốt, nền mờ, nút Back; nội dung chừa safe area.
15. [ ] Vòng focus 2px thấy rõ khi Tab; thứ tự focus theo thứ tự đọc; `accessibilityRole/Label` đủ.
16. [ ] Trạng thái hai kênh (màu + icon/chữ); có loading/empty/error/offline cho mọi danh sách.
17. [ ] Mọi `Pressable` có phản hồi nhấn ≤100ms: scale 0.97 + đổi màu; haptic cho hành động chính.
18. [ ] Hoạt cảnh dùng spring Reanimated, ngắt/đảo chiều được; thời lượng 120/200/320ms; không `setTimeout`.
19. [ ] Tôn trọng reduce-motion; không nhấp nháy >3 lần/giây; hoạt cảnh chỉ ≤3 thuộc tính.
20. [ ] Kéo/vuốt bám tay 1:1, có ngưỡng quãng/vận tốc để đóng, rubber-band ở biên.
21. [ ] Bo góc lồng nhau r_ngoài = r_trong + padding; thang {4,8,12,16,24,999}.
22. [ ] Độ cao lớp theo token (0/2/3/5 + overlay), z-index theo bảng, một nguồn sáng; dark mode sáng nền thay bóng.
23. [ ] Ảnh đúng tỉ lệ & cỡ (≤200KB thẻ), có placeholder/lỗi 404, viền hairline cho ảnh nền sáng.
24. [ ] Chi tiết căn quang học: icon play lệch, nút padding 2:1, nhãn HOA nhỏ hơn + tracking, baseline thẳng.
25. [ ] Bản xám duyệt trước, chi tiết sau; kiểm trên máy thật nhỏ nhất (320pt), cỡ chữ hệ thống 200%, dark mode, nội dung dài.
