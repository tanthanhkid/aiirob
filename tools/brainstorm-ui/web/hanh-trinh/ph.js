// Hành trình app phụ huynh AiiRob (iPhone 375×812). NGUỒN: màn thật của app Expo `mobile/src/app/**` (dulich-mvp),
// DOM chụp từ bản web (`npx expo export --platform web`) chạy với máy chủ local + dữ liệu mẫu (Mẹ Lan, hai con Na + Bin, Na học «Tiếng Anh du lịch — cơ bản»)
// bằng `chup-that/aiirob.mjs` → web/that/{html,a,ds.json}. HTML dưới đây chỉ là khung giữ chỗ khi thiếu bản chụp.
// Chụp lại khi app đổi: xem README mục «Màn thật AiiRob».
const giuCho = (ten, duong) => `<!doctype html><html lang="vi"><head><meta charset="utf-8"><link rel="stylesheet" href="/assets/aiirob-kit.css"></head>
<body><div class="dt" style="display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:32px;text-align:center">
<h1 class="tieuLon">${ten}</h1><p class="phu">Chưa có bản chụp — ${duong}</p></div></body></html>`;
const m = (key, ten, duong, toi) => ({ key, ten, w: 375, h: 812, html: giuCho(ten, duong), nguon: `mobile/src/app/${duong}`, ...(toi ? { toi } : {}) });

export default [
  { id: 'ph-lan-dau', vai: 'Phụ huynh', nen: 'iPhone', ten: 'Lần đầu dùng', mo: 'Phụ huynh tải app, đăng ký, thêm tên các con rồi chọn khoá cho từng con.',
    buoc: [
      m('ph-chao', 'Chào', '(khach)/index.tsx', 'Bấm «Đăng ký phụ huynh»'),
      m('ph-dang-ky', 'Đăng ký phụ huynh', '(khach)/dang-ky.tsx', 'Bấm «Tạo tài khoản»'),
      m('ph-cac-con-trong', 'Các con (chưa có con)', '(app)/(tab)/index.tsx', 'Bấm «Thêm con»'),
      m('ph-them-con', 'Thêm con', '(app)/them-con.tsx', 'Bấm «Thêm»'),
      m('ph-cac-con', 'Các con', '(app)/(tab)/index.tsx', 'Bấm «Chọn khoá cho Bin»'),
      m('ph-chon-khoa', 'Chọn khoá', '(app)/tre/[id]/khoa.tsx')] },
  { id: 'ph-dang-nhap', vai: 'Phụ huynh', nen: 'iPhone', ten: 'Đã có tài khoản', mo: 'Phụ huynh đã có tài khoản (web hoặc máy khác) đăng nhập lại.',
    buoc: [m('ph-dang-nhap', 'Đăng nhập', '(khach)/dang-nhap.tsx')] },
  { id: 'ph-hoc', vai: 'Phụ huynh', nen: 'iPhone', ten: 'Con học hằng ngày', mo: 'Phụ huynh chọn con, đưa máy cho con học cùng gia sư Rob ngay trong app; chưa hiểu thì hỏi Rob.',
    buoc: [
      m('ph-tab-hoc', 'Hôm nay ai học?', '(app)/(tab)/hoc.tsx', 'Chạm «Na»'),
      m('ph-trang-hoc', 'Trang học', '(app)/tre/[id]/hoc.tsx', 'Bấm «Chưa hiểu? Hỏi Rob»'),
      m('ph-hoi-rob', 'Hỏi Rob', '(app)/tre/[id]/gia-su.tsx')] },
  { id: 'ph-ho-so', vai: 'Phụ huynh', nen: 'iPhone', ten: 'Hồ sơ con', mo: 'Xem tiến độ từng con, đổi khoá, vào lớp bằng mã, học cùng ChatGPT/Claude (tuỳ chọn).',
    buoc: [
      m('ph-ho-so-con', 'Hồ sơ con (chưa chọn khoá)', '(app)/tre/[id]/index.tsx'),
      m('ph-ho-so-na', 'Hồ sơ con (đang học)', '(app)/tre/[id]/index.tsx', 'Bấm «Liên kết»'),
      m('ph-ket-noi', 'Học cùng ChatGPT/Claude', '(app)/ket-noi.tsx')] },
  { id: 'ph-cai-dat', vai: 'Phụ huynh', nen: 'iPhone', ten: 'Cài đặt & hỗ trợ', mo: 'Gói AiiRob, chat hỗ trợ với AiiLab, đăng xuất, xoá tài khoản.',
    buoc: [
      m('ph-cai-dat', 'Cài đặt', '(app)/(tab)/cai-dat.tsx', 'Bấm «Gói AiiRob»'),
      m('ph-goi', 'Gói học AiiRob', '(app)/goi.tsx'),
      m('ph-ho-tro', 'Hỗ trợ AiiLab', '(app)/ho-tro.tsx'),
      m('ph-xoa-tk', 'Xoá tài khoản', '(app)/xoa-tai-khoan.tsx')] },
];
