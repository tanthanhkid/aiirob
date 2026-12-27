// Gọi API máy chủ AiiRob (/api/m, xem api_m.py và docs/MOBILE.md). Token giữ trong SecureStore.
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

export const GOC = (process.env.EXPO_PUBLIC_API ?? "https://aiirob.aiilab.vn").replace(/\/$/, "");
const KHOA = "aiirob_token";

let token: string | null = null;
let khiHetPhien: (() => void) | null = null;
export const onHetPhien = (fn: () => void) => (khiHetPhien = fn);

const kho = {
  doc: () => (Platform.OS === "web" ? Promise.resolve(globalThis.localStorage?.getItem(KHOA) ?? null) : SecureStore.getItemAsync(KHOA)),
  ghi: (v: string) => (Platform.OS === "web" ? Promise.resolve(globalThis.localStorage?.setItem(KHOA, v)) : SecureStore.setItemAsync(KHOA, v)),
  xoa: () => (Platform.OS === "web" ? Promise.resolve(globalThis.localStorage?.removeItem(KHOA)) : SecureStore.deleteItemAsync(KHOA)),
};

export async function napToken() {
  token = await kho.doc();
  return token;
}
export async function datToken(t: string | null) {
  token = t;
  await (t ? kho.ghi(t) : kho.xoa());
}

export class LoiApi extends Error {
  constructor(public ma: string, msg: string, public status: number) { super(msg); }
}

export async function goi<T = any>(duong: string, body?: unknown): Promise<T> {
  return goiTho<T>(duong, body === undefined ? undefined : JSON.stringify(body), "application/json");
}

// ------------------------------------------------------------------ #275/#276 một con học nhiều khoá
// Khoá con đang học trên màn học hiện tại (đặt bởi trang học khi vào màn). Mọi lời gọi `con/<id>/hoc*`, `con/<id>/buoi-noi*` tự kèm
// `?khoa=<mã>`, `giong/doc` kèm `maKhoa` — các màn con (nói chuyện, xong buổi, hỏi Rob, đọc to) không phải tự truyền mã khoá.
// Không đặt (null) ⇒ máy chủ dùng khoá học gần nhất như app bản cũ.
const khoaDang = new Map<string, string>();
export function datKhoaHoc(conId: string, ma: string | null | undefined) {
  if (ma) khoaDang.set(conId, ma); else khoaDang.delete(conId);
}
/** Khoá `ma` vừa bị ngừng: đang nhớ đúng khoá đó thì quên (lời gọi sau dùng khoá học gần nhất, không 409 `khoa_chua_them`). */
export function quenKhoaHoc(conId: string, ma: string) {
  if (khoaDang.get(conId) === ma) khoaDang.delete(conId);
}
function kemKhoa(duong: string, body: string | Uint8Array | undefined): [string, string | Uint8Array | undefined] {
  const m = /^con\/([^/?]+)\/(hoc|buoi-noi)(\/|\?|$)/.exec(duong);
  if (m) {
    const ma = khoaDang.get(m[1]);
    if (ma && !/[?&]khoa=/.test(duong)) duong += `${duong.includes("?") ? "&" : "?"}khoa=${encodeURIComponent(ma)}`;
  } else if (duong === "giong/doc" && typeof body === "string") {
    try {
      const b = JSON.parse(body);
      const ma = b && typeof b.conId === "string" ? khoaDang.get(b.conId) : undefined;
      if (ma && !b.maKhoa) body = JSON.stringify({ ...b, maKhoa: ma });
    } catch { /* thân không phải JSON: gửi nguyên */ }
  }
  return [duong, body];
}

/** POST thân thô (vd byte ghi âm cho `giong/nghe`) — cùng token, cùng cách báo lỗi như `goi`. `body` undefined ⇒ GET.
 *  Byte gửi dạng Uint8Array, KHÔNG dạng Blob: fetch toàn cục của Expo (expo/fetch) ghi đè Content-Type bằng `blob.type`, mà Blob đọc từ
 *  file:// trên Android có type RỖNG ⇒ máy chủ nhận header rỗng (lỗi 415 APK 1.0.0-4). `han` (ms) ⇒ quá hạn thì huỷ, báo mạng chậm. */
export async function goiTho<T = any>(duong: string, body: string | Uint8Array | undefined, loai: string, han?: number): Promise<T> {
  [duong, body] = kemKhoa(duong, body);
  let r: Response;
  const huy = han ? new AbortController() : null;
  const hen = huy ? setTimeout(() => huy.abort(), han) : null;
  try {
    r = await fetch(`${GOC}/api/m/${duong}`, {
      method: body === undefined ? "GET" : "POST",
      headers: { "content-type": loai, ...(token ? { authorization: `Bearer ${token}` } : {}) },
      body: body as BodyInit | undefined,
      signal: huy?.signal,
    });
  } catch {
    if (huy?.signal.aborted) throw new LoiApi("qua_han", "Mạng chậm quá — chưa gửi được. Thử lại sau ít giây nhé.", 0);
    throw new LoiApi("mat_mang", "Mất kết nối mạng — kiểm tra Wi‑Fi hoặc 4G rồi thử lại.", 0);
  } finally {
    if (hen) clearTimeout(hen);
  }
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 && token && !duong.startsWith("dang-")) {
    await datToken(null);
    khiHetPhien?.();
  }
  if (!r.ok) throw new LoiApi(j.error ?? "loi", j.message ?? `Máy chủ AiiRob đang trục trặc (mã ${r.status}) — thử lại sau ít phút; nếu lặp lại, nhắn AiiLab ở mục Hỗ trợ.`, r.status);
  return j as T;
}

// ------------------------------------------------------------------ kiểu dữ liệu (khớp api_m.py)
export type PhuHuynh = { id: string; ten: string; tenDangNhap: string;
  /** #280 tên ngắn cho lời chào («Nghi»); "" = không đoán được. Máy chủ cũ không gửi ⇒ lib/loi-chao.ts tự đoán. */ tenGoi?: string };
/** «Na», «Na & Bin», «Na, Bin & Mít», «Na, Bin và 2 con nữa». */
export function noiTenCon(ds: string[]) {
  if (ds.length > 3) return `${ds[0]}, ${ds[1]} và ${ds.length - 2} con nữa`;
  return ds.length > 1 ? `${ds.slice(0, -1).join(", ")} & ${ds[ds.length - 1]}` : ds[0] ?? "";
}
export type PhienMoi = { token: string; moi: boolean; ph: PhuHuynh };
export type CauHinh = {
  oauth: ("google" | "facebook")[]; apple?: boolean; thuTien: boolean; web: string; mcp: string; aiDanhGia?: boolean;
  /** Gia sư AI trong trang học (gia_su.py). `giaLap` = máy chủ chưa có khoá AI, trả lời mẫu. */
  giaSu?: { bat: boolean; giaLap: boolean };
  /** Giọng nói AIVE (giong_noi.py): nút loa + micro trong trang học. Tắt (hoặc máy chủ cũ không có khoá này) ⇒ ẩn nút. */
  giongNoi?: { bat: boolean };
};
/** AI nhận xét tuần (chỉ Premium, máy chủ gọi AI — ai_danh_gia.py). */
export type DanhGia = { tuan: string; vanBan: string; model: string; luc: string; luotCon: number; luotThang?: number; lamMoi?: string; moi: boolean };
export type Khoa = { ma: string; ten: string; ngay: number; soNgay: number; daHoc: boolean; xong: boolean; lanCuoi: string;
  /** #292 số buổi (ngày) đã xong; máy chủ cũ không gửi ⇒ suy từ `ngay`. */ ngayXong?: number;
  /** #331 môn, độ tuổi, số phút mỗi buổi — tuỳ chọn; máy chủ cũ không gửi. */
  mon?: Mon | null; tuoiTu?: number | null; tuoiDen?: number | null; phutBuoi?: number | null };
export type Mon = { ma: string; ten: string };
/** #275 một khoá con đang học: điểm thưởng của khoá + buổi hiện tại (bài nói; null với khoá khác / đã xong). */
export type KhoaDangHoc = Khoa & { diem: number; buoi: { so: number; tong: number; chuDe: string; cauMau: string } | null };
export type Con = {
  id: string; ten: string; /** #284 hình đại diện (emoji); "" / thiếu = chữ cái đầu. */ avatar?: string; lop: { ma: string; ten: string }[]; chon: string | null; hien: Khoa | null; khoa: Khoa[];
  lanCuoi: string; cauHoc: string | null; goi: unknown; diemThuong?: number;
  /** #275 các khoá con đang học (thứ tự thêm). Máy chủ cũ không gửi ⇒ dùng `dangHocCua`. `chon` / `hien` = khoá học gần nhất. */
  dangHoc?: KhoaDangHoc[];
};
/** Các khoá con đang học — máy chủ cũ (một khoá) thì suy từ `hien`. */
export function dangHocCua(c: Con): KhoaDangHoc[] {
  return c.dangHoc ?? (c.hien ? [{ ...c.hien, diem: 0, buoi: null }] : []);
}
/** #291 `diemThuong` của con có gồm điểm khoá khác không (đang học ≥ 2 khoá, hoặc còn điểm của khoá đã ngừng) ⇒ phải ghi rõ là «Tổng». */
export function laDiemTong(c: Con) {
  const dang = c.dangHoc ?? [];
  return dang.length > 1 || (dang.length === 1 && dang[0].diem !== (c.diemThuong ?? 0));
}
/** Chữ tắt của khoá trên thẻ (EN, TO, TV…): phần đầu mã khoá, không có thì chữ đầu tên. */
export function chuTat(k: { ma: string; ten: string }) {
  const p = k.ma.split(/[-_ ]/)[0].replace(/[^0-9A-Za-z]/g, "").slice(0, 3).toUpperCase();
  return p || k.ten.charAt(0).toUpperCase();
}
/** «Buổi 2/24» / «đã xong»… — dòng tiến độ ngắn của một khoá đang học. */
export function buoiCua(k: KhoaDangHoc) {
  if (k.buoi) return `Buổi ${k.buoi.so}/${k.buoi.tong}`;
  return tienDo(k);
}
/** Tỉ lệ tiến độ 0..1 của một khoá = phần ĐÃ XONG (#292): đang ở buổi 2/3 mà chưa xong buổi 2 thì 1/3. */
export function tiLe(k: Khoa) {
  if (k.xong) return 1;
  return k.soNgay ? Math.min(1, (k.ngayXong ?? Math.max(0, k.ngay - 1)) / k.soNgay) : 0;
}
export type Toi = {
  ph: PhuHuynh; ketNoi: { daKetNoi: boolean; client: string | null }; soCon: number;
  /** Cách đăng nhập đã liên kết (google/facebook/apple) + ngày hết hạn gói App Store còn hạn (null nếu không có) — màn Xoá tài khoản. */
  lienKet?: string[]; goiAppleDen?: string | null;
};

// ------------------------------------------------------------------ học ngay trong app (hoc_app.py) — đáp án không bao giờ về máy
export type LuaChon = { id: string; noiDung: string };
export type DiemKiem = {
  id: string; loai: "trac_nghiem" | "tinh_so" | "sap_xep" | "ghep_cap" | "dien_cho_trong"; de: string; daDat: boolean;
  nhieuDapAn?: boolean; luaChon?: LuaChon[]; donVi?: string; muc?: LuaChon[]; trai?: LuaChon[]; phai?: LuaChon[];
};
/** Một tin trong cuộc trò chuyện AI (hoi_thoai.py). `sua`/`gopY` chỉ có ở tin của con; `nghia`/`bang` chỉ ở tin của Rob. */
export type TinHoiThoai = {
  id: string; vai: "con" | "rob"; noiDung: string; dat?: boolean; sua?: string | null; gopY?: string | null; nghia?: string | null; bang?: string | null;
};
export type HoiThoaiAi = {
  tin: TinHoiThoai[]; dat: number; canDat: number; conLuot: number; xongDuoc: boolean; boQuaDuoc: boolean; canBatDau: boolean; toiDaChu: number;
  /** #244 S6 đóng vai: tình huống của bài («goc») và các biến thể AI gợi ý; chỉ đổi được trước câu nói đầu tiên. Khoá gói / máy chủ cũ không có. */
  tinhHuong?: TinhHuongDongVai | null;
};
export type TinhHuongDongVai = {
  chon: string; doiDuoc: boolean; goiYDuoc: boolean;
  ds: { id: string; ten: string; vaiRob: string | null; vaiCon: string | null; boiCanh: string }[];
};
export type BuocNoi = {
  loai: "noi"; nodeId: string; viTri: number; tong: number; giaiDoan: string; tenGiaiDoan: string; vai: string;
  tinhHuong: string; loiRob: string; mauCau: string; /** mã ngôn ngữ con nói (vi, en, ja, de…), #233 */ ngonNgu?: string; tuMoi: { noiDung: string; nghia: string }[];
  buoi: { so: number; tong: number }; daSai: number;
  /** Trò chuyện AI ở S6 — chỉ gia đình Premium; không có / null ⇒ luyện câu mẫu như cũ. */ hoiThoai?: HoiThoaiAi | null;
};
export type BuocKienThuc = {
  loai: "kien_thuc"; nodeId: string; viTri: number; tong: number; ten: string; mucTieuHoc: string; lang: string;
  kienThuc: LuaChon[]; thuatNgu: { goc: string; dich: string }[]; diemKiem: DiemKiem[]; daDat: string[];
};
export type BuocGoi = { loai: "goi"; nodeId: string; viTri: number; tong: number; ten: string; loiRob: string; ngonNgu?: string; hoiThoai?: HoiThoaiAi | null };
export type Buoc = BuocNoi | BuocKienThuc | BuocGoi;
export type KhoaHoc = { ma: string; ten: string; loai: Buoc["loai"]; ngay: number; soNgay: number };
export type LuotGiaSu = { luotCon: number; luotThang: number; lamMoi?: string; premium: boolean; giaLap: boolean };
export type Hoc = {
  con: { id: string; ten: string }; khoa: KhoaHoc | null; buoc: Buoc | null; xongKhoa: boolean; hetHan: boolean; hetHanLuc?: string | null;
  /** Tổng điểm thưởng của con (mọi khoá). */ diemThuong: number; /** #291 điểm của khoá đang học; máy chủ cũ không gửi. */ diemKhoa?: number | null; giaSu: LuotGiaSu;
  /** Khoá có phần nói chuyện với Rob (#246) — máy chủ cũ không gửi ⇒ không hiện nút. */
  noiChuyen?: boolean;
  /** #249: buổi nói chuyện hiện tại cho trang học (chỉ đọc; mục đã xong có `xong`). null khi xong khoá. */
  noiChuyenBuoi?: NoiChuyenBuoi | null;
  /** #249: vừa xong buổi mà chưa xem tổng kết ⇒ trang học tự mở màn Xong buổi một lần. */
  xongBuoiMoi?: { buoi: number; xongKhoa: boolean; ma: string } | null;
};
export type BuoiSau = { so: number; chuDe: string };
/** #349 kết luận của buổi do máy chủ tính (ngưỡng 70%). `dung/tong` = câu đúng phần kiểm tra, buổi không có kiểm tra (`kiemTra` false) thì là câu nói vững.
 *  null / thiếu = buổi lưu trước khi có kết luận hoặc máy chủ cũ ⇒ ẩn. */
export type KetLuan = { ketQua: "dat" | "can_on"; kiemTra: boolean; dung: number; tong: number; canOn: string[] };
export type NoiChuyenBuoi = {
  buoi: { so: number; tong: number; chuDe: string }; buoiSau: BuoiSau | null; diemBuoi: number;
  mucTieu: { id: string; cau: string; tinhHuong: string; on: boolean; onBuoi: number | null; xong: boolean }[];
};
/** #249 GET …/hoc/xong-buoi: tổng kết buổi nói chuyện gần nhất; `khoa` chỉ có khi đó là buổi cuối. */
export type XongBuoi = {
  tongKet: {
    buoi: number; tong: number; chuDe: string; soMuc: number; soXong: number; diem: number; phut: number; hoiRob: number;
    nhanXet: string; cauHay: string | null; buoiSau: BuoiSau | null; xongKhoa: boolean; daXem: boolean;
    /** #251 mã tổng kết — trang buổi cho Ba Mẹ (`con/:id/buoi-noi/<ma>`). */
    ma?: string | null; ketLuan?: KetLuan | null;
  } | null;
  khoa?: { ten: string; buoi: number; mucTieu: number; diem: number; nhanXet: string } | null;
};
/** #251 Hồ sơ con: một buổi nói chuyện với Rob đã xong (GET con/:id/buoi-noi). */
export type BuoiNoiTom = { ma: string; buoi: number; tong: number; chuDe: string; luc: string; phut: number; diem: number; soXong: number; soMuc: number; /** #349 */ ketQua?: KetLuan["ketQua"] | null };
/** #251 GET con/:id/buoi-noi/<ma>: trang buổi cho Ba Mẹ — câu con nói, Rob nhận xét (L1 đọc bản chữ, không ghi âm), Ba Mẹ ở nhà thử. */
export type BuoiNoi = BuoiNoiTom & {
  ten: string; ketLuan?: KetLuan | null;
  cauCon: { id: string; tieu: string; cau: string; noi: string; on: boolean; onBuoi: number | null; xong: boolean; boQua: boolean; noiLai: number; goiY: boolean }[];
  nhanXet: { chu: string; ai: boolean; dangViet: boolean };
  baMeThu: string; khongGhiAm: string;
};
/** #285 GET con/:id/bao-cao: số liệu tuần này (T2–CN giờ VN, cộng mọi khoá), Rob nhận xét buổi gần nhất trong tuần, từng buổi của các khoá đang học. */
/** #329 một câu trong lượt ôn (`POST con/:id/on-cau`), và kết quả chấm (`…/on-cau/tra-loi`) — không điểm thưởng, không đụng buổi đang học. */
export type BuocOn = BuocNoi & { ma: string; id: string };
export type KetQuaOn = Pick<KetQua, "dung" | "diem" | "ganDung" | "goiY" | "moiNoiLai" | "khen" | "giaiThich">;
export type CauOn = { cau: string; noiLai: number; ma: string; id: string };
export type BaoCao = {
  tuan: {
    tu: string; den: string; soBuoi: number; /** số buổi khi tuần chỉ có một buổi. */ buoi: number | null; diem: number; diemTong: number;
    soXong: number; soMuc: number; phut: number; tuTin: string | null;
    /** #307: số buổi xong bằng luyện từng câu, không đo được phút / chưa ghi điểm (máy chủ cũ không trả). */ buoiThieuPhut?: number; buoiThieuDiem?: number;
    /** #324 số câu nói đúng ngay lần đầu. Máy chủ cũ không trả, null = tuần có buổi cũ không ghi từng câu ⇒ giữ ô «Đúng câu mẫu». */ dungLanDau?: number | null;
    /** #324 câu nên ôn, sai nhiều đứng trước. `noiLai` 0 = con cần gợi ý hoặc chưa nói được. */ cauOn?: CauOn[];
    /** #329 máy chủ có đường ôn các câu này ⇒ hiện nút «Ôn N câu này». */ onDuoc?: boolean;
  };
  nhanXet: { khoa: string; buoi: number; chu: string; diemTot: string[]; canRen: string[]; baMeThu: string; ketLuan?: KetLuan | null } | null;
  /** Mã khoá học gần nhất. */ chon: string | null;
  /** `buoiCuaKhoa` null = khoá không chia buổi nói chuyện ⇒ chỉ hiện «Buổi x/y». */
  khoa: (Khoa & { buoiCuaKhoa: { so: number; chuDe: string; trangThai: "xong" | "sap-hoc" | "chua-mo"; diem: number | null }[] | null })[];
};
/** #334 tổng kết buổi luyện từng câu (cùng số với báo cáo tuần). `buoiSau.so` = `buoi` khi còn câu bỏ qua (học lại buổi đó); null khi xong khoá. */
export type TomBuoi = {
  buoi: number; chuDe: string; buoiSau: BuoiSau | null; diem: number | null; soXong: number; soMuc: number; dungLanDau: number;
  cauOn: { cau: string; noiLai: number }[]; phut: number | null;
};
export type KetQua = {
  dung: boolean; diem: number; ganDung: boolean; goiY: string | null; moiNoiLai: string | null; khen: string | null;
  giaiThich: string | null; xongBuoi: boolean; xongKhoa: boolean; ket: string | null; boQuaDuoc: boolean;
  diemThuong: { cong: number; tong: number; khoa?: number }; nutKe: Buoc | null; khoa: KhoaHoc | null;
  /** #334 chỉ ở câu cuối buổi luyện từng câu. Máy chủ cũ không trả ⇒ giữ nút «Sang phần tiếp». */ tomBuoi?: TomBuoi | null;
};
/** Một lượt Rob giảng bài khi học rảnh tay (giao_vien.py, #318). `cham` = con nói đúng đáp án rồi ⇒ gửi `tra-loi` như thường. */
export type LuotGiang = { ket: "cham" } | { ket: "giang"; tin: { id: string; noiDung: string }; /** "rob" = Rob vừa hỏi một câu nhỏ */ cho: "bai" | "rob"; loai: string };
export type TinGiaSu = { vai: "con" | "rob"; noiDung: string; luc: string; giaLap: boolean };
export type TraLoiGiaSu = LuotGiaSu & { traLoi: string; tin: TinGiaSu[] };

// ------------------------------------------------------------------ hiển thị
export function truoc(d: string | null | undefined) {
  if (!d) return "chưa học";
  const p = Math.round((Date.now() - new Date(d).getTime()) / 60000);
  if (!Number.isFinite(p)) return d;
  if (p < 1) return "vừa xong";
  if (p < 60) return `${p} phút trước`;
  if (p < 1440) return `${Math.round(p / 60)} giờ trước`;
  return `${Math.round(p / 1440)} ngày trước`;
}

/** "Buổi 3/20", "đã xong", "20 buổi · chưa học" — một cách gọi cho mọi loại khoá (#292). */
export function tienDo(k: Khoa) {
  if (k.xong) return "đã xong";
  if (k.soNgay && k.daHoc) return `Buổi ${k.ngay}/${k.soNgay}`;
  return k.soNgay ? `${k.soNgay} buổi · chưa học` : "chưa học";
}

export const vnd = (n: number) => `${n.toLocaleString("vi-VN")}đ`;
