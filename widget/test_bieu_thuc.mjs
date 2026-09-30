// Thử bộ tính biểu thức của widget: node widget/test_bieu_thuc.mjs
//
// Cắt đúng đoạn mã giữa hai dòng mốc trong hoc.html (thứ trình duyệt chạy), không chép lại.
// Nếu có bieu_thuc.py ở gốc repo và gọi được Python, so chéo từng ca với server: hợp đồng
// (docs/trang-hoc.md) bắt hai bên hiểu công thức GIỐNG HỆT nhau, và chỉ so chéo mới bắt được
// chỗ lệch — mỗi bên tự thử bằng ca của mình thì cả hai cùng xanh mà vẫn khác nhau.
import { readFileSync, existsSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
import vm from "node:vm";

const thuMuc = path.dirname(fileURLToPath(import.meta.url));
const html = readFileSync(path.join(thuMuc, "hoc.html"), "utf8");
const MOC_DAU = "// BIEU_THUC_BAT_DAU";
const MOC_CUOI = "// BIEU_THUC_HET";
const a = html.indexOf(MOC_DAU);
const b = html.indexOf(MOC_CUOI);
if (a < 0 || b < 0 || b < a) {
  console.error("Không thấy hai dòng mốc BIEU_THUC_BAT_DAU / BIEU_THUC_HET trong hoc.html");
  process.exit(2);
}
const ma = html.slice(a + MOC_DAU.length, b);
if (/\beval\s*\(|new\s+Function/.test(ma)) {
  console.error("Đoạn biểu thức có eval / new Function — hợp đồng cấm.");
  process.exit(2);
}
const tinhBieuThuc = vm.runInNewContext(ma + "\n;tinhBieuThuc;", Object.create(null));
if (typeof tinhBieuThuc !== "function") {
  console.error("Đoạn giữa hai mốc không định nghĩa hàm tinhBieuThuc");
  process.exit(2);
}

const TIEN = { P: 10000000, r: 6, n: 2 };
const CA_DUNG = [
  ["2+3*4", {}, 14],
  ["(2+3)*4", {}, 20],
  ["2^3^2", {}, 512],
  ["-2^2", {}, -4],
  ["10/4", {}, 2.5],
  ["P*(1+r/100)^n", TIEN, 11236000],
  ["P*(1+r/100*n)", TIEN, 11200000],
  ["W/(H/100)^2", { W: 64, H: 160 }, 25],
  // ca coordinator thêm khi sửa ngữ pháp
  ["2^-1", {}, 0.5],
  ["(-2)^2", {}, 4],
  ["-(2)^2", {}, -4],
  // thêm: khoảng trắng, dấu trừ lồng, luỹ thừa với số mũ âm lồng
  ["  3 * ( 4 - 1 ) ", {}, 9],
  ["--3", {}, 3],
  ["2^-2^2", {}, 0.0625],
  ["-2^-2", {}, -0.25],
  ["2*-3", {}, -6],
  ["1.5*2", {}, 3],
];
const CA_LOI = [
  ["2+", {}],
  ["a+1", {}],
  ["alert(1)", {}],
  ["2**3", {}],
  ["1;2", {}],
  // thêm
  ["", {}],
  ["(2+3", {}],
  ["2)", {}],
  ["1/0", {}],
  ["2.", {}],
  [".5", {}],
  ["P*2", {}],
  ["constructor", {}],
  ["__proto__", {}],
  ["toString", {}],
];

let hong = 0;
const gan = (x, y) => Math.abs(x - y) <= 1e-6 * Math.max(1, Math.abs(y));
for (const [bt, bien, mong] of CA_DUNG) {
  let ra;
  try {
    ra = tinhBieuThuc(bt, bien);
  } catch (e) {
    console.log(`HỎNG  ${JSON.stringify(bt)} ném lỗi «${e.message}», mong ${mong}`);
    hong++;
    continue;
  }
  if (typeof ra === "number" && gan(ra, mong)) console.log(`ĐÚNG  ${JSON.stringify(bt)} = ${ra}`);
  else { console.log(`HỎNG  ${JSON.stringify(bt)} = ${ra}, mong ${mong}`); hong++; }
}
for (const [bt, bien] of CA_LOI) {
  try {
    const ra = tinhBieuThuc(bt, bien);
    console.log(`HỎNG  ${JSON.stringify(bt)} phải ném lỗi nhưng ra ${ra}`);
    hong++;
  } catch (e) {
    console.log(`ĐÚNG  ${JSON.stringify(bt)} ném lỗi «${e.message}»`);
  }
}

// ---------- so chéo với server ----------
const goc = path.resolve(thuMuc, "..");
const fileServer = path.join(goc, "bieu_thuc.py");
if (!existsSync(fileServer)) {
  console.log("\n(bỏ qua so chéo: không thấy bieu_thuc.py)");
} else {
  const ca = [...CA_DUNG.map(([bt, bien]) => [bt, bien]), ...CA_LOI];
  const py = `
import json, sys
sys.path.insert(0, ${JSON.stringify(goc)})
import bieu_thuc
out = []
for bt, bien in json.load(sys.stdin):
    try:
        out.append({"ok": True, "v": bieu_thuc.tinh(bt, bien)})
    except bieu_thuc.LoiBieuThuc as e:
        out.append({"ok": False, "loi": str(e)})
print(json.dumps(out))
`;
  const ungVien = [path.join(goc, ".venv/bin/python"), "python3"];
  let kq = null;
  for (const lenh of ungVien) {
    if (lenh.includes("/") && !existsSync(lenh)) continue;
    const r = spawnSync(lenh, ["-c", py], { input: JSON.stringify(ca), encoding: "utf8" });
    if (r.status === 0) { kq = JSON.parse(r.stdout); break; }
  }
  if (!kq) {
    console.log("\n(bỏ qua so chéo: không chạy được Python)");
  } else {
    console.log("\nSo chéo với bieu_thuc.py:");
    let lech = 0;
    ca.forEach(([bt, bien], i) => {
      let w;
      try { w = { ok: true, v: tinhBieuThuc(bt, bien) }; } catch (e) { w = { ok: false, loi: e.message }; }
      const s = kq[i];
      const khop = w.ok === s.ok && (!w.ok || gan(w.v, s.v));
      if (!khop) {
        lech++;
        console.log(`LỆCH  ${JSON.stringify(bt)}: widget ${JSON.stringify(w)} · server ${JSON.stringify(s)}`);
      }
    });
    if (lech) hong += lech;
    else console.log(`KHỚP  ${ca.length}/${ca.length} ca cùng kết quả (cùng số, hoặc cùng ném lỗi)`);
  }
}

console.log(hong ? `\n${hong} ca hỏng` : "\nTất cả ca đều qua");
process.exit(hong ? 1 : 0);
