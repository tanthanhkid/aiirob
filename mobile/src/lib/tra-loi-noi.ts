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

const HANG: Record<string, number> = { nghìn: 1e3, ngàn: 1e3, triệu: 1e6, tỷ: 1e9, tỉ: 1e9 };
const LE: Record<string, number> = { mốt: 1, tư: 4, lăm: 5, bẩy: 7 };
/** Nói tắt nghe ra hai số khác nhau («hai mươi năm» = 25 hay 20 năm, «một triệu hai» = 1,2 triệu) ⇒ không đoán hộ con. */
const MAP_MO = /(?:^|\s)(?:(?:mười|mươi) năm|(?:trăm|nghìn|ngàn|triệu|tỷ|tỉ) (?:một|hai|ba|bốn|tư|năm|lăm|sáu|bảy|bẩy|tám|chín)(?! (?:mươi|trăm|nghìn|ngàn|triệu|tỷ|tỉ|phẩy)))(?=\s|$)/;
/** Mọi con số viết bằng chữ trong câu. «không» chỉ là số 0 khi đứng một mình hoặc trước «phẩy» (còn lại là phủ định). */
function soBangChu(c: string): string[] {
  if (MAP_MO.test(c)) return [];
  const ra: string[] = [], t = c.split(" ");
  let tong = 0, nhom = 0, dv: number | null = null, co = false, le = "", hang = 1;   // nhom: trăm + chục đã đọc; dv: hàng đơn vị đang chờ; le: sau dấu phẩy
  const gop = () => (le ? Number(`${nhom + (dv ?? 0)}.${le}`) : nhom + (dv ?? 0));
  const xong = () => { if (co) ra.push(String(Number((tong + gop()).toPrecision(15)))); tong = 0; nhom = 0; dv = null; co = false; le = ""; hang = 1; };
  for (let i = 0; i < t.length; i++) {
    const w = t[i], so = w === "mười" || w === "ten" ? undefined : SO[w] ?? (co ? LE[w]?.toString() : undefined);
    if (w === "không" && t.length > 1 && t[i + 1] !== "phẩy" && !(co && t[i + 1] === "trăm") && !le) { xong(); continue; }
    if (so !== undefined) {
      if (le || (co && t[i - 1] === "phẩy")) { le += so; continue; }
      if (dv !== null) xong();                             // «hai năm»: hai số rời nhau
      dv = Number(so); co = true;
    } else if (w === "mười" || w === "ten") { if (dv !== null || nhom % 100) xong(); nhom += 10; co = true; }
    else if (w === "mươi" && dv !== null) { nhom += dv * 10; dv = null; }
    else if (w === "trăm" && dv !== null) { nhom += dv * 100; dv = null; }
    else if (HANG[w] && co) { tong += gop() * HANG[w]; hang = HANG[w]; nhom = 0; dv = null; le = ""; }
    else if (w === "rưỡi" && co) { tong += gop() + (t[i - 1] === "trăm" ? 50 : hang / 2); nhom = 0; dv = null; hang = 1; xong(); }
    else if (co && (w === "phẩy" || ((w === "linh" || w === "lẻ") && (nhom || tong)))) continue;
    else xong();
  }
  xong();
  return ra;
}

/** Câu trả lời gửi máy chủ chấm; null = chưa hiểu con chọn gì ⇒ không gửi. */
export function traLoiTuLoi(loi: string, dk: DiemKiem): string | null {
  if (dk.loai === "trac_nghiem") return chonTheoLoi(loi, dk.luaChon ?? []);
  const c = chuanLoi(loi);
  if (dk.loai === "tinh_so") {
    if (/\d/.test(c)) return c;
    // máy nghe ghi số bằng chữ («ba triệu», «hai mươi lăm», «hai phẩy năm»): chỉ nhận khi câu có ĐÚNG một số
    const so = soBangChu(c);
    return so.length === 1 ? so[0] : null;
  }
  if (dk.loai === "dien_cho_trong") return gotCuoi(loi.normalize("NFC").trim(), ".!?…").trim() || null;
  return null;
}

// ------------------------------------------------------------------ con hỏi bài / nói mình bí (#318) — không phải câu trả lời, không được chấm

const HOI = new RegExp("(?:^|\\s)(?:" + [
  "(?:không|chưa|chẳng|chả|hông|hổng|ko) (?:hiểu|biết|nhớ|rõ|làm được|nghĩ ra|nói được)", "(?:là|nghĩa là|nghĩa|làm) (?:gì|sao)", "(?:tại|vì) sao",
  "(?:thế|như thế|như) nào", "(?:nói|đọc|làm|viết|tính) (?:sao|kiểu gì)", "gợi ý", "(?:giúp|chỉ|giải thích|giảng|nhắc)(?: lại)? (?:con|em|mình|cho|lại|với|giùm)",
  "(?:nói|đọc|lặp) lại (?:đi|giúp|cho|được)", "khó (?:quá|thế|vậy)", "bí rồi", "con chịu", "quên (?:mất|rồi)", "hỏi (?:rob|chút|tí)", "đáp án (?:là gì|đi)", "cho (?:con |em )?(?:xin )?đáp án",
  "(?:do not|don't|dont|didn't) (?:know|understand|get it|remember)", "help me", "what (?:does|is|do|are)", "how (?:do|to|can)", "why", "give me a hint", "say (?:it|that) again",
].join("|") + ")(?=\\s|$)");

const tuCua = (s: string) => chuanLoi(s).replace(/[.,]/g, " ").split(/\s+/).filter(Boolean);
/** Phần chữ của câu mẫu có trong lời con (0–1). */
export function giongMau(loi: string, mau: string): number {
  const co = new Set(tuCua(loi)), m = tuCua(mau);
  return m.length ? m.filter((t) => co.has(t)).length / m.length : 0;
}

/** Con hỏi, xin gợi ý hoặc nói mình không hiểu. Câu mẫu của bài cũng có thể là câu hỏi («What is this?») ⇒ nói gần câu mẫu thì là đang trả lời. */
export const laHoi = (loi: string, mau = "") => HOI.test(chuanLoi(loi)) && !(mau && giongMau(loi, mau) >= 0.5);

/** Chữ máy nghe theo tiếng Việt có thật là câu tiếng Việt không (máy nghe tiếng Anh bằng tai Việt cũng ra chữ có dấu) — như `_co_dau_viet` ở máy chủ. */
const TU_VIET = new Set("ơi à ạ ừ hả nhỉ nhé nha vậy thế sao gì nào đâu không chưa có là của cái con này kia đó nghĩa tiếng nói hỏi gọi mấy mẹ bố làm muốn biết thích hiểu".split(" "));
export function laCauViet(s: string): boolean {
  const t = tuCua(s);
  return t.length >= 2 && 3 * t.filter((x) => /[ăđơưĩũạ-ỹàáâãèéêìíòóôõùúý]/.test(x)).length >= t.length && t.some((x) => TU_VIET.has(x));
}
