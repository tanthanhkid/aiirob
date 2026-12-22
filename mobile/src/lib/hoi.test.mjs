// Chạy: node --test src/lib/hoi.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { taoHoi } from "./hoi-goc.ts";

const dung = (web, tl = true) => {
  const goi = [];
  const h = taoHoi({ web, alert: (...a) => goi.push(["Alert", ...a]), trang: { confirm: (c) => { goi.push(["confirm", c]); return tl; }, alert: (c) => goi.push(["alert", c]) } });
  return { goi, ...h };
};

test("web: đồng ý thì làm, huỷ thì không; không gọi Alert.alert", () => {
  for (const tl of [true, false]) {
    let lan = 0;
    const { goi, hoiXacNhan } = dung(true, tl);
    hoiXacNhan({ tieu: "Đăng xuất khỏi máy này?", loi: "Tài khoản: Mẹ Lan (lan)", dongY: "Đăng xuất", lam: () => lan++ });
    assert.deepEqual(goi, [["confirm", "Đăng xuất khỏi máy này?\nTài khoản: Mẹ Lan (lan)"]]);
    assert.equal(lan, tl ? 1 : 0);
  }
});
test("web: không có dòng phụ thì chỉ hiện tiêu đề", () => {
  const { goi, hoiXacNhan } = dung(true);
  hoiXacNhan({ tieu: "Bỏ thay đổi chưa lưu?", dongY: "Bỏ", lam: () => {} });
  assert.deepEqual(goi, [["confirm", "Bỏ thay đổi chưa lưu?"]]);
});
test("native: Alert.alert hai nút, chỉ nút đồng ý mới làm", () => {
  let lan = 0;
  const { goi, hoiXacNhan } = dung(false);
  const lam = () => lan++;
  hoiXacNhan({ tieu: "T", loi: "L", dongY: "Ngừng", huy: "Thôi", nguy: true, lam });
  hoiXacNhan({ tieu: "T", dongY: "Đăng xuất", lam });
  assert.deepEqual(goi, [
    ["Alert", "T", "L", [{ text: "Thôi", style: "cancel" }, { text: "Ngừng", style: "destructive", onPress: lam }]],
    ["Alert", "T", undefined, [{ text: "Huỷ", style: "cancel" }, { text: "Đăng xuất", onPress: lam }]],
  ]);
  assert.equal(lan, 0);
  goi[0][3][1].onPress();
  assert.equal(lan, 1);
});
test("báo tin: web alert, native Alert.alert", () => {
  const w = dung(true), n = dung(false);
  w.baoTin("A", "B"); n.baoTin("A", "B");
  assert.deepEqual(w.goi, [["alert", "A\nB"]]);
  assert.deepEqual(n.goi, [["Alert", "A", "B"]]);
});
