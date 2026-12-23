// Lời con nói → câu trả lời của bài kiến thức (học rảnh tay). Hàm thuần, không đụng máy: chỉ trả lời khi CHẮC, không chắc thì null
// (Rob mời nói lại) — chọn nhầm hộ con là con bị tính sai.
import type { DiemKiem, LuaChon } from "./api";

const SO: Record<string, string> = {
  không: "0", một: "1", hai: "2", ba: "3", bốn: "4", năm: "5", sáu: "6", bảy: "7", tám: "8", chín: "9", mười: "10",
  zero: "0", one: "1", two: "2", three: "3", four: "4", five: "5", six: "6", seven: "7", eight: "8", nine: "9", ten: "10",
};
const PHU_DINH = /(^|\s)(không|chẳng|chả|not|no|don't|isn't)(?=\s|$)/;

/** Bỏ mọi ký tự thuộc `ky` ở cuối chuỗi. Vòng lặp thay cho /[…]+$/ (regex đó chạy bậc hai khi giữa chuỗi có dãy dấu dài). */
const gotCuoi = (s: string, ky: string) => {
  let n = s.length;
  while (n && ky.includes(s[n - 1])) n--;
  return s.slice(0, n);
};

/** Chữ thường, bỏ dấu câu; giữ dấu chấm / phẩy / trừ của số («1.500», «2,5», «-3»). */
export const chuanLoi = (s: string) =>
  s.normalize("NFC").toLowerCase().replace(/’/g, "'").replace(/[!?;:"“”«»()…]/g, " ")
    .split(/\s+/).map((t) => gotCuoi(t.replace(/^[.,]+/, ""), ".,-").replace(/^-+(?!\d)/, "")).filter(Boolean).join(" ");
const doiSo = (s: string) => SO[s] ?? s;
const coCum = (dai: string, ngan: string) => ` ${dai} `.includes(` ${ngan} `);

/** Con đọc nội dung lựa chọn (nguyên câu, hoặc trong câu dài hơn: «con chọn quả táo»), hoặc nói thứ tự: «câu hai», «đáp án B». */
export function chonTheoLoi(loi: string, ds: LuaChon[]): string | null {
  const c = chuanLoi(loi);
  if (!c) return null;
  const muc = ds.map((x) => ({ id: x.id, chu: chuanLoi(x.noiDung) })).filter((x) => x.chu);
  const bang = muc.filter((x) => doiSo(x.chu) === doiSo(c));
  if (bang.length) return bang.length === 1 ? bang[0].id : null;
  const co = muc.filter((x) => coCum(c, x.chu)).sort((a, b) => b.chu.length - a.chu.length);
  if (co.length) {
    const [dai, ...con] = co;
    // «không đúng» có chữ «đúng» ⇒ không coi là chọn «đúng»; hai lựa chọn rời nhau cùng được nhắc ⇒ không đoán
    if (con.some((x) => !coCum(dai.chu, x.chu))) return null;
    return PHU_DINH.test(c.replace(dai.chu, " ")) ? null : dai.id;
  }
  const m = /^(?:(?:dạ|con|em|chọn|là)\s+)*(?:câu|ý|số|ô|đáp án|lựa chọn|option|number)(?:\s+(?:thứ|số))?\s+(\S+)$/.exec(c);
  if (!m) return null;
  const chuCai = "abcdef".indexOf(m[1]);
  const i = m[1] === "nhất" ? 0 : m[1] === "nhì" ? 1 : m[1] === "tư" ? 3 : m[1].length === 1 && chuCai >= 0 ? chuCai : Number(doiSo(m[1])) - 1;
  return Number.isInteger(i) && ds[i] ? ds[i].id : null;
}

/** Bài này trả lời bằng lời được không — xếp thứ tự, ghép cặp, chọn nhiều ý phải chạm trên màn. */
export const noiDuoc = (dk: DiemKiem) =>
  dk.loai === "tinh_so" || dk.loai === "dien_cho_trong" || (dk.loai === "trac_nghiem" && !dk.nhieuDapAn && !!dk.luaChon?.length);

/** Câu trả lời gửi máy chủ chấm; null = chưa hiểu con chọn gì ⇒ không gửi. */
export function traLoiTuLoi(loi: string, dk: DiemKiem): string | null {
  if (dk.loai === "trac_nghiem") return chonTheoLoi(loi, dk.luaChon ?? []);
  const c = chuanLoi(loi);
  if (dk.loai === "tinh_so") {
    if (/\d/.test(c)) return c;
    // máy nghe ghi số bằng chữ: chỉ nhận khi câu có ĐÚNG một từ số («con nghĩ là năm»); «hai mươi lăm» ⇒ mời nói lại
    const so = c === "không" ? ["0"] : c.split(" ").filter((t) => t !== "không").map((t) => SO[t]).filter(Boolean);
    return so.length === 1 && !/(^|\s)(mươi|trăm|nghìn|ngàn|triệu|rưỡi|phẩy|lăm|mốt)(\s|$)/.test(c) ? so[0] : null;
  }
  if (dk.loai === "dien_cho_trong") return gotCuoi(loi.normalize("NFC").trim(), ".!?…").trim() || null;
  return null;
}
