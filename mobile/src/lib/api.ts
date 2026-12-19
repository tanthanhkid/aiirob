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

/** POST thân thô (vd byte ghi âm cho `giong/nghe`) — cùng token, cùng cách báo lỗi như `goi`. `body` undefined ⇒ GET.
 *  Byte gửi dạng Uint8Array, KHÔNG dạng Blob: fetch toàn cục của Expo (expo/fetch) ghi đè Content-Type bằng `blob.type`, mà Blob đọc từ
 *  file:// trên Android có type RỖNG ⇒ máy chủ nhận header rỗng (lỗi 415 APK 1.0.0-4). `han` (ms) ⇒ quá hạn thì huỷ, báo mạng chậm. */
export async function goiTho<T = any>(duong: string, body: string | Uint8Array | undefined, loai: string, han?: number): Promise<T> {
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
export type PhuHuynh = { id: string; ten: string; tenDangNhap: string };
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
export type Khoa = { ma: string; ten: string; ngay: number; soNgay: number; daHoc: boolean; xong: boolean; lanCuoi: string };
export type Con = {
  id: string; ten: string; lop: { ma: string; ten: string }[]; chon: string | null; hien: Khoa | null; khoa: Khoa[];
  lanCuoi: string; cauHoc: string | null; goi: unknown; diemThuong?: number;
};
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
  diemThuong: number; giaSu: LuotGiaSu;
  /** Khoá có phần nói chuyện với Rob (#246) — máy chủ cũ không gửi ⇒ không hiện nút. */
  noiChuyen?: boolean;
  /** #249: buổi nói chuyện hiện tại cho trang học (chỉ đọc; mục đã xong có `xong`). null khi xong khoá. */
  noiChuyenBuoi?: NoiChuyenBuoi | null;
  /** #249: vừa xong buổi mà chưa xem tổng kết ⇒ trang học tự mở màn Xong buổi một lần. */
  xongBuoiMoi?: { buoi: number; xongKhoa: boolean; ma: string } | null;
};
export type BuoiSau = { so: number; chuDe: string };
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
    ma?: string | null;
  } | null;
  khoa?: { ten: string; buoi: number; mucTieu: number; diem: number; nhanXet: string } | null;
};
/** #251 Hồ sơ con: một buổi nói chuyện với Rob đã xong (GET con/:id/buoi-noi). */
export type BuoiNoiTom = { ma: string; buoi: number; tong: number; chuDe: string; luc: string; phut: number; diem: number; soXong: number; soMuc: number };
/** #251 GET con/:id/buoi-noi/<ma>: trang buổi cho Ba Mẹ — câu con nói, Rob nhận xét (L1 đọc bản chữ, không ghi âm), Ba Mẹ ở nhà thử. */
export type BuoiNoi = BuoiNoiTom & {
  ten: string;
  cauCon: { id: string; tieu: string; cau: string; noi: string; on: boolean; onBuoi: number | null; xong: boolean; boQua: boolean; noiLai: number; goiY: boolean }[];
  nhanXet: { chu: string; ai: boolean; dangViet: boolean };
  baMeThu: string; khongGhiAm: string;
};
export type KetQua = {
  dung: boolean; diem: number; ganDung: boolean; goiY: string | null; moiNoiLai: string | null; khen: string | null;
  giaiThich: string | null; xongBuoi: boolean; xongKhoa: boolean; ket: string | null; boQuaDuoc: boolean;
  diemThuong: { cong: number; tong: number }; nutKe: Buoc | null; khoa: KhoaHoc | null;
};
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

/** "ngày 3/20", "đã xong", "20 ngày · chưa học" — cùng câu chữ với trang web phụ huynh. */
export function tienDo(k: Khoa) {
  if (k.xong) return "đã xong";
  if (k.soNgay && k.daHoc) return `ngày ${k.ngay}/${k.soNgay}`;
  return k.soNgay ? `${k.soNgay} ngày · chưa học` : "chưa học";
}

export const vnd = (n: number) => `${n.toLocaleString("vi-VN")}đ`;
