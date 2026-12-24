// Chạy: node --test src/lib/mo-ta-khoa.test.mjs (Node ≥ 22.18 tự bỏ kiểu TypeScript)
import assert from "node:assert/strict";
import test from "node:test";
import { dsMon, moTaKhoa as moTa, trangThaiKhoa, xepGanNhat } from "./mo-ta-khoa.ts";

const EN = { ma: "EN", ten: "Tiếng Anh" }, TO = { ma: "TO", ten: "Toán" };
const moTaKhoa = (k) => moTa(k).replaceAll("\u00a0", " ");
const k = (x = {}) => ({ ma: "A", ten: "A", ngay: 1, soNgay: 2, daHoc: false, xong: false, lanCuoi: "", ...x });

test("danh sách môn: không trùng, bỏ khoá không có môn, máy chủ cũ ⇒ rỗng", () => {
  assert.deepEqual(dsMon([k({ mon: TO }), k({ mon: null }), k({ mon: EN }), k({ mon: { ...TO } })]), [TO, EN]);
  assert.deepEqual(dsMon([k(), k()]), []);
});
test("dòng phụ: thiếu phần nào bỏ phần đó", () => {
  assert.equal(moTaKhoa(k({ tuoiTu: 6, tuoiDen: 8, phutBuoi: 10 })), "6–8 tuổi · 2 buổi · 10 phút/buổi");
  assert.equal(moTaKhoa(k({ tuoiTu: 13, tuoiDen: null, phutBuoi: null })), "từ 13 tuổi · 2 buổi");
  assert.equal(moTaKhoa(k({ tuoiTu: null, tuoiDen: 8 })), "đến 8 tuổi · 2 buổi");
  assert.equal(moTaKhoa(k({ tuoiTu: 7, tuoiDen: 7, soNgay: 0, phutBuoi: 10 })), "7 tuổi · 10 phút/buổi");
  assert.equal(moTaKhoa(k()), "2 buổi");
  assert.equal(moTaKhoa(k({ soNgay: 0 })), "chưa học");
});
test("dòng phụ: khoá đã ngừng giữ tiến độ cũ", () => {
  assert.equal(moTaKhoa(k({ daHoc: true, ngay: 2, soNgay: 3 })), "Buổi 2/3");
  assert.equal(moTaKhoa(k({ daHoc: true, ngay: 2, soNgay: 3, tuoiTu: 6, tuoiDen: 8 })), "6–8 tuổi · Buổi 2/3");
  assert.equal(moTaKhoa(k({ daHoc: true, xong: true })), "đã xong");
});
test("khoá gần nhất đứng đầu, còn lại giữ thứ tự", () => {
  const ds = [{ ma: "A" }, { ma: "B" }, { ma: "C" }];
  assert.deepEqual(xepGanNhat(ds, { ma: "B" }).map((x) => x.ma), ["B", "A", "C"]);
  assert.deepEqual(xepGanNhat(ds, null), ds);
  assert.deepEqual(xepGanNhat(ds, { ma: "Z" }), ds);
});
test("trạng thái trên thẻ con", () => {
  assert.equal(trangThaiKhoa(k({ daHoc: true, buoi: { so: 1, tong: 2 } })), "Đang học · buổi 1/2");
  assert.equal(trangThaiKhoa(k({ daHoc: true, buoi: null, ngay: 3, soNgay: 20 })), "Đang học · buổi 3/20");
  assert.equal(trangThaiKhoa(k({ soNgay: 4, buoi: null })), "Mới thêm · 4 buổi");
  assert.equal(trangThaiKhoa(k({ soNgay: 0, buoi: null })), "Mới thêm");
  assert.equal(trangThaiKhoa(k({ daHoc: true, xong: true, buoi: null })), "Đã xong");
});
