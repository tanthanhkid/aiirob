// Chạy: node --test src/lib/loi-chao.test.mjs
import assert from "node:assert/strict";
import test from "node:test";
import { chaoCacCon, chaoPhuHuynh } from "./loi-chao.ts";

const ca = [
  ["Mẹ Lan", "Lan", "Chào Mẹ Lan!", "Chào Mẹ Lan"],
  ["12_mẹ Trần Thị Lan", "Lan", "Chào Mẹ Lan!", "Chào Mẹ Lan"],
  ["8524_Trần Thị Kim Nghi", "Nghi", "Chào Nghi!", "Chào Phụ huynh Nghi"],
  ["Mẹ Lan", undefined, "Chào Mẹ Lan!", "Chào Mẹ Lan"],           // máy chủ cũ không gửi tenGoi
  ["Phụ huynh", "", "Chào bạn!", "Chào Phụ huynh"],
  ["nghi.tran@vidu.vn", undefined, "Chào bạn!", "Chào Phụ huynh"],
];
for (const [ten, tenGoi, cacCon, caiDat] of ca) {
  test(`«${ten}» (tenGoi ${tenGoi}) ⇒ «${cacCon}» / «${caiDat}»`, () => {
    const ph = { id: "p", ten, tenDangNhap: "x", tenGoi };
    assert.equal(chaoCacCon(ph), cacCon);
    assert.equal(chaoPhuHuynh(ph), caiDat);
  });
}
test("chưa tải xong tài khoản", () => {
  assert.equal(chaoCacCon(null), "Chào bạn!");
  assert.equal(chaoPhuHuynh(undefined), "Chào Phụ huynh");
});
