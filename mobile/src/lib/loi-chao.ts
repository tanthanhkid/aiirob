// Lời chào phụ huynh — nơi duy nhất ghép tên, dùng ở tab Các con và Cài đặt (#280 #286). Kiểm: node --test src/lib/loi-chao.test.mjs
import type { PhuHuynh } from "@/lib/api";

/** Tên gọi ngắn máy chủ trả («Lan»); máy chủ cũ không gửi thì lấy chữ cuối của tên. "" = không đoán được. */
function tenGoiCua(ph: PhuHuynh | null | undefined) {
  if (!ph) return "";
  if (ph.tenGoi !== undefined) return ph.tenGoi;
  const t = ph.ten.trim().split(/\s+/).pop() ?? "";
  return /[\d@_.]/.test(t) ? "" : t;
}

/** Danh xưng phụ huynh tự ghi ở đầu tên: «Mẹ Lan» → «Mẹ». */
function xungCua(ph: PhuHuynh | null | undefined) {
  const x = /^(?:\d+\s*[_\-.:]\s*)?(mẹ|má|bố|ba|cha|ông|bà)\s+\S/i.exec((ph?.ten ?? "").normalize("NFC").trim())?.[1];
  return x ? x.charAt(0).toUpperCase() + x.slice(1).toLowerCase() : "";
}

/** Tab Các con: «Chào Mẹ Lan!», «Chào Nghi!», không có tên thì «Chào bạn!». */
export function chaoCacCon(ph: PhuHuynh | null | undefined) {
  const ten = tenGoiCua(ph), xung = xungCua(ph);
  return `Chào ${ten ? (xung ? `${xung} ${ten}` : ten) : "bạn"}!`;
}

/** Cài đặt: «Chào Mẹ Lan», «Chào Phụ huynh Nghi», không có tên thì «Chào Phụ huynh». */
export function chaoPhuHuynh(ph: PhuHuynh | null | undefined) {
  const ten = tenGoiCua(ph);
  return ten ? `Chào ${xungCua(ph) || "Phụ huynh"} ${ten}` : "Chào Phụ huynh";
}
