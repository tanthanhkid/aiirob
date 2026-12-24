// Chạy: node --test src/lib/ngan-xep.test.mjs (Node ≥ 22.18 tự bỏ kiểu TypeScript)
import assert from "node:assert/strict";
import test from "node:test";
import { xepVeHoSo } from "./ngan-xep.ts";

const TAB = { name: "(tab)", key: "t" };
const m = (ten, id = "c1", them = {}) => ({ name: `tre/[id]/${ten}`, params: { id, ...them }, key: ten });
const gon = (ds) => ds.map((r) => [r.name.replace("tre/[id]/", ""), r.params?.id, r.params?.khoa].filter(Boolean).join(":"));

test("từ hồ sơ con: gỡ Khóa của con + Đã thêm, giữ đúng màn hồ sơ đang mở", () => {
  const ds = [TAB, m("index"), m("khoa"), m("da-them")];
  assert.deepEqual(gon(xepVeHoSo(ds, "c1", "TO-1")), ["(tab)", "index:c1", "hoc:c1:TO-1"]);
  assert.deepEqual(xepVeHoSo(ds, "c1"), ds.slice(0, 2));
});
test("từ Trang học trên hồ sơ: bỏ cả màn học cũ", () => {
  assert.deepEqual(gon(xepVeHoSo([TAB, m("index"), m("hoc", "c1", { khoa: "EN" }), m("khoa"), m("da-them")], "c1", "TO-1")), ["(tab)", "index:c1", "hoc:c1:TO-1"]);
});
test("hồ sơ chưa mở (tab Các con, Trang học từ tab Học): đặt hồ sơ vào dưới màn học", () => {
  assert.deepEqual(gon(xepVeHoSo([TAB, m("khoa"), m("da-them")], "c1", "TO-1")), ["(tab)", "index:c1", "hoc:c1:TO-1"]);
  assert.deepEqual(gon(xepVeHoSo([TAB, m("hoc"), m("khoa"), m("da-them")], "c1")), ["(tab)", "index:c1"]);
  assert.deepEqual(gon(xepVeHoSo([m("da-them")], "c1", "TO-1")), ["index:c1", "hoc:c1:TO-1"]);
});
test("hồ sơ của con khác không bị nhầm", () => {
  assert.deepEqual(gon(xepVeHoSo([TAB, m("index", "c2"), m("khoa"), m("da-them")], "c1")), ["(tab)", "index:c2", "index:c1"]);
});
