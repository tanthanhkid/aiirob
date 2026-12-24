// Chạy: node --test src/lib/nhan-hoc.test.mjs (Node ≥ 22.18 tự bỏ kiểu TypeScript)
import assert from "node:assert/strict";
import test from "node:test";
import { docNhanHoc, nhanHoc, nhanHocThe } from "./nhan-hoc.ts";

test("chưa học ⇒ Học", () => assert.equal(nhanHoc({ daHoc: false, xong: false }), "Học"));
test("đang học ⇒ Học tiếp", () => assert.equal(nhanHoc({ daHoc: true, xong: false }), "Học tiếp"));
test("đã xong ⇒ Ôn", () => {
  assert.equal(nhanHoc({ daHoc: true, xong: true }), "Ôn");
  assert.equal(nhanHoc({ daHoc: false, xong: true }), "Ôn");
});
test("thẻ con: Bắt đầu / Học tiếp / Ôn lại", () => {
  assert.equal(nhanHocThe({ daHoc: false, xong: false }), "Bắt đầu");
  assert.equal(nhanHocThe({ daHoc: true, xong: false }), "Học tiếp");
  assert.equal(nhanHocThe({ daHoc: true, xong: true }), "Ôn lại");
});
test("nhãn đọc màn hình chứa chữ trên nút", () => {
  assert.equal(docNhanHoc("Na", { ten: "Khách sạn", daHoc: true, xong: true }), "Na ôn Khách sạn");
  assert.equal(docNhanHoc("Na", { ten: "Khách sạn", daHoc: true, xong: false }), "Na học tiếp Khách sạn");
});
