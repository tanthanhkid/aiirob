// Quy trình kiểu BPMN lai giao diện: các hành trình chính vẽ thành pool/lane theo vai.
// Mỗi nút: { id, loai, lan, ten, man? }
//   loai: 'bd' bắt đầu · 'kt' kết thúc · 'gio' sự kiện hẹn giờ · 'tin' sự kiện tin/thông báo
//         'cong' gateway (rẽ nhánh) · 'he' việc hệ thống (khối chữ) · 'man' việc có giao diện (man = key màn)
//   lan: 'con' Con (học viên, dùng máy của phụ huynh) · 'chu' Máy chủ AiiRob · 'bm' Phụ huynh (app)
// Mỗi cạnh: [từ, tới, nhãn?]. Cùng lane = luồng liền; khác lane = message flow (đứt).
// sec: các section hiện quy trình này; hanh: các hành trình (canvas) mà quy trình đã bao — section sẽ không sinh tự động lại.
// Nguồn nghiệp vụ: docs/MOBILE.md, docs/HOC-TRONG-APP.md (dulich-mvp).

export const LAN_QT = [
  { id: 'con', ten: 'Con · học trong app' },
  { id: 'chu', ten: 'Máy chủ AiiRob' },
  { id: 'bm', ten: 'Phụ huynh · app' },
];

const n = (id, loai, lan, ten, man) => ({ id, loai, lan, ten, ...(man ? { man } : {}) });

export default [
  {
    id: 'qt-lan-dau', ten: 'Lần đầu dùng: đăng ký → thêm con → chọn khoá', sec: ['ph-dau'], hanh: ['ph-lan-dau'],
    nut: [
      n('bd', 'bd', 'bm', 'Tải app'),
      n('chao', 'man', 'bm', 'Chào', 'ph-chao'),
      n('dk', 'man', 'bm', 'Đăng ký phụ huynh', 'ph-dang-ky'),
      n('tao', 'he', 'chu', 'Tạo tài khoản phụ huynh, cấp token 180 ngày'),
      n('trong', 'man', 'bm', 'Các con (chưa có con)', 'ph-cac-con-trong'),
      n('them', 'man', 'bm', 'Thêm con («Na, Bin»)', 'ph-them-con'),
      n('ho-so', 'he', 'chu', 'Tạo hồ sơ từng con (tối đa 6)'),
      n('ds', 'man', 'bm', 'Các con', 'ph-cac-con'),
      n('khoa', 'man', 'bm', 'Chọn khoá', 'ph-chon-khoa'),
      n('ghi', 'he', 'chu', 'Ghi khoá đang học của con'),
      n('kt', 'kt', 'bm', 'Con học được ngay'),
    ],
    noi: [['bd', 'chao'], ['chao', 'dk', 'Đăng ký phụ huynh'], ['dk', 'tao', 'Tạo tài khoản'], ['tao', 'trong'], ['trong', 'them', 'Thêm con'],
      ['them', 'ho-so', 'Thêm'], ['ho-so', 'ds'], ['ds', 'khoa', 'Chọn khoá'], ['khoa', 'ghi'], ['ghi', 'kt']],
  },
  {
    id: 'qt-hoc', ten: 'Con học hằng ngày cùng gia sư Rob', sec: ['ph-hoc'], hanh: ['ph-hoc'],
    nut: [
      n('bd', 'bd', 'bm', 'Phụ huynh mở tab Học'),
      n('ai', 'man', 'bm', 'Hôm nay ai học?', 'ph-tab-hoc'),
      n('dua', 'tin', 'con', 'Phụ huynh đưa máy cho con'),
      n('hoc', 'man', 'con', 'Trang học', 'ph-trang-hoc'),
      n('cham', 'he', 'chu', 'Chấm câu trả lời, cộng điểm thưởng, lưu tiến độ'),
      n('hieu', 'cong', 'con', 'Hiểu bài?'),
      n('hoi', 'man', 'con', 'Hỏi Rob', 'ph-hoi-rob'),
      n('gia-su', 'he', 'chu', 'Gia sư Rob trả lời (giới hạn lượt/tháng)'),
      n('xong', 'cong', 'chu', 'Hết buổi?'),
      n('kt', 'kt', 'con', 'Xong buổi hôm nay'),
    ],
    noi: [['bd', 'ai'], ['ai', 'dua', 'Chạm tên con'], ['dua', 'hoc'], ['hoc', 'cham', 'Trả lời'], ['cham', 'hieu'], ['hieu', 'hoi', 'Chưa'], ['hoi', 'gia-su'],
      ['gia-su', 'hoc', 'Quay lại bài'], ['hieu', 'xong', 'Hiểu'], ['xong', 'hoc', 'Chưa'], ['xong', 'kt', 'Hết']],
  },
];
