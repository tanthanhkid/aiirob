// Chữ mô tả một khoá + lọc theo môn — phần thuần, không vẽ. Dùng ở màn Khóa của con (#332) và thẻ con ở tab Các con (#330).
// Kiểm: node --test src/lib/mo-ta-khoa.test.mjs
import type { Khoa, KhoaDangHoc, Mon } from "@/lib/api";

/** Các môn có trong danh sách khoá, theo thứ tự gặp. Khoá không có môn (hoặc máy chủ cũ) thì bỏ qua. */
export function dsMon(ds: Pick<Khoa, "mon">[]): Mon[] {
  const theo = new Map<string, Mon>();
  for (const k of ds) if (k.mon && !theo.has(k.mon.ma)) theo.set(k.mon.ma, k.mon);
  return [...theo.values()];
}

/** «6–8 tuổi», «6 tuổi», «từ 13 tuổi», «đến 8 tuổi»; chưa nhập thì "". */
export function doTuoi({ tuoiTu, tuoiDen }: Pick<Khoa, "tuoiTu" | "tuoiDen">) {
  if (tuoiTu && tuoiDen) return tuoiTu === tuoiDen ? `${tuoiTu} tuổi` : `${tuoiTu}–${tuoiDen} tuổi`;
  return tuoiTu ? `từ ${tuoiTu} tuổi` : tuoiDen ? `đến ${tuoiDen} tuổi` : "";
}

/** Dòng phụ của khoá chưa có trong danh sách đang học: «6–8 tuổi · 2 buổi · 10 phút/buổi», thiếu phần nào bỏ phần đó.
 *  Khoá từng học rồi ngừng thì số buổi thay bằng tiến độ cũ «Buổi 2/3». */
export function moTaKhoa(k: Khoa) {
  const buoi = k.xong ? "đã xong" : !k.soNgay ? "" : k.daHoc ? `Buổi ${k.ngay}/${k.soNgay}` : `${k.soNgay} buổi`;
  return [doTuoi(k), buoi, k.phutBuoi ? `${k.phutBuoi} phút/buổi` : ""].filter(Boolean)
    .map((x) => x.replaceAll(" ", "\u00a0")).join(" · ") || "chưa học";   // hẹp thì xuống dòng ở dấu «·», không tách «10 / phút»
}

/** Thẻ con: khoá học gần nhất (`hien`) đứng đầu, các khoá khác giữ thứ tự thêm. */
export function xepGanNhat<T extends { ma: string }>(ds: T[], hien: { ma: string } | null): T[] {
  return [...ds.filter((k) => k.ma === hien?.ma), ...ds.filter((k) => k.ma !== hien?.ma)];
}

/** Thẻ con, dòng phụ một khoá: «Đang học · buổi 1/2», «Mới thêm · 4 buổi», «Đã xong». */
export function trangThaiKhoa(k: KhoaDangHoc) {
  if (k.xong) return "Đã xong";
  const so = k.buoi?.so ?? k.ngay, tong = k.buoi?.tong ?? k.soNgay;
  if (k.daHoc) return tong ? `Đang học · buổi ${so}/${tong}` : "Đang học";
  return tong ? `Mới thêm · ${tong} buổi` : "Mới thêm";
}
