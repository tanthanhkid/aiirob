// #325 Tiêu đề lời Rob sau khi con trả lời — cùng ba mức với khung phản hồi (`PhanHoi`), không dùng chữ «Sai».
// Kiểm: node --test src/lib/tieu-phan-hoi.test.mjs
import type { KetQua } from "@/lib/api";

/** `quaCau` = đã sang câu khác dù chưa đúng (con bấm «Bỏ qua»). */
export function tieuPhanHoi(kq: Pick<KetQua, "dung" | "ganDung">, quaCau = false) {
  if (kq.dung) return "Đúng rồi!";
  if (quaCau) return "Mình học tiếp nhé!";
  return kq.ganDung ? "Gần được rồi!" : "Mình thử lại nhé!";
}
