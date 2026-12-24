// Chạy: node --test src/lib/tieu-phan-hoi.test.mjs (Node ≥ 22.18 tự bỏ kiểu TypeScript)
import assert from "node:assert/strict";
import test from "node:test";
import { tieuPhanHoi } from "./tieu-phan-hoi.ts";

test("đúng", () => assert.equal(tieuPhanHoi({ dung: true, ganDung: false }), "Đúng rồi!"));
test("gần đúng", () => assert.equal(tieuPhanHoi({ dung: false, ganDung: true }), "Gần được rồi!"));
test("sai hẳn (asdf, trắc nghiệm sai) ⇒ mời thử lại", () => assert.equal(tieuPhanHoi({ dung: false, ganDung: false }), "Mình thử lại nhé!"));
test("bỏ qua ⇒ không mời thử lại câu đã qua", () => assert.equal(tieuPhanHoi({ dung: false, ganDung: false }, true), "Mình học tiếp nhé!"));
