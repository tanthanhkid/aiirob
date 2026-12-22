// Đăng ký bằng email + mã 6 số (#293): lượt đăng ký đang dở, giữ trong RAM giữa màn Đăng ký và màn Nhập mã.
// Không đưa mật khẩu qua tham số đường dẫn (URL nằm trong lịch sử trình duyệt ở bản web). Đóng app là mất ⇒ làm lại từ màn Đăng ký.
import { goi } from "./api";

export type LuotDangKy = { email: string; mk: string; /** mốc ISO được gửi lại mã */ guiLaiLuc: string };
let luot: LuotDangKy | null = null;
export const docLuot = () => luot;
export const boLuot = () => { luot = null; };

/** Xin mã. Vừa xin cho đúng email này chưa đủ 45 giây (quay lại màn trước rồi tiến lên) ⇒ dùng tiếp mã đã gửi, không gửi thêm thư. */
export async function xinMa(email: string, mk: string): Promise<LuotDangKy> {
  if (luot?.email === email && Date.parse(luot.guiLaiLuc) > Date.now()) return (luot = { ...luot, mk });
  const { guiLai } = await goi<{ guiLai: number }>("dang-ky/gui-ma", { email });
  return (luot = { email, mk, guiLaiLuc: new Date(Date.now() + guiLai * 1000).toISOString() });
}

export const laEmail = (s: string) => /^[^@\s]+@[^@\s.]+(\.[^@\s.]+)+$/.test(s);
