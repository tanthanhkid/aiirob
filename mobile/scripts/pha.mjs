// «Cố tình phá» tự động (Premium G): chạy bản WEB EXPORT của app AiiRob (phụ huynh) trong một Chrome headless RIÊNG (hồ sơ tạm — không đụng
// trình duyệt của ai), chặn MỌI lời gọi /api/m bằng CDP Fetch và trả dữ liệu giả theo kịch bản: mất mạng lúc mở / giữa luồng, danh
// sách trống, hết lượt hỏi Rob, đổi khoá + Hoàn tác, thanh toán lỗi, gói hết hạn có ngày. Không gọi máy chủ thật.
//
//   EXPO_PUBLIC_API=http://localhost:8091 npx expo export --platform web --output-dir <thư mục>
//   node scripts/pha.mjs <thư mục> [đường chrome]
// Kết quả: từng kịch bản «đạt/SAI» + mã thoát 1 nếu có SAI. Ghi chỗ lệch vào docs/TRANG-THAI.md.
import http from "node:http";
import { readFileSync, existsSync, statSync, mkdtempSync, rmSync } from "node:fs";
import { join, extname } from "node:path";
import { tmpdir } from "node:os";
import { spawn } from "node:child_process";

const DIR = process.argv[2] ?? "dist";
const CHROME = process.argv[3] ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const CONG = 8091, CDP = 9399, GOC = `http://localhost:${CONG}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------- web tĩnh (SPA: đường lạ → index.html)
const LOAI = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png", ".ico": "image/x-icon", ".json": "application/json", ".ttf": "font/ttf", ".webp": "image/webp" };
const may = http.createServer((req, res) => {
  const p = decodeURIComponent((req.url ?? "/").split("?")[0]);
  let f = join(DIR, p);
  if (!existsSync(f) || statSync(f).isDirectory()) f = join(DIR, "index.html");
  res.writeHead(200, { "content-type": LOAI[extname(f)] ?? "application/octet-stream" });
  res.end(readFileSync(f));
}).listen(CONG);

// ---------------------------------------------------------------- dữ liệu giả
const khoa = (ma, ten) => ({ ma, ten, ngay: 3, soNgay: 20, daHoc: true, xong: false, lanCuoi: new Date(Date.now() - 86400000).toISOString() });
const KA = khoa("EN-KS", "Khách sạn"), KB = khoa("EN-T", "Bài thử");
const con0 = (chon = "EN-KS") => ({ id: "c1", ten: "Na", lop: [], chon, hien: chon === "EN-KS" ? KA : KB, khoa: [KA, KB],
  lanCuoi: new Date(Date.now() - 86400000).toISOString(), cauHoc: null, goi: null, diemThuong: 120 });
const luot = (con = 5) => ({ luotCon: con, luotThang: 20, lamMoi: "2026-11-01", premium: false, giaLap: true });
const coBan = {
  "GET cau-hinh": { oauth: [], thuTien: false, web: GOC, mcp: `${GOC}/mcp`, giaSu: { bat: true, giaLap: true } },
  "GET toi": { ph: { id: "p1", ten: "Mẹ Na", tenDangNhap: "thu@vidu.vn" }, ketNoi: { daKetNoi: false, client: null }, soCon: 1 },
  "GET gia-dinh": { con: [con0()] },
  "GET ho-tro/chua-doc": { n: 0 },
  "GET ho-tro": { id: null, trangThai: "mo", adminXemLuc: null, tin: [] },
  "GET con/c1/hoc/hoi": { tin: [], ...luot() },
  "POST con/c1/khoa": { ok: true, bao: "Đã chọn khoá." },
};
let kb = { ...coBan };          // bảng trả lời hiện tại: "METHOD đường" → dữ liệu | { status, body } | "mat_mang"
let matMang = false;
const nhatKy = [];              // mọi lời gọi app gửi lên: { m, d, body }

// ---------------------------------------------------------------- Chrome + CDP
const hoSo = mkdtempSync(join(tmpdir(), "aiic-pha-"));
const chrome = spawn(CHROME, ["--headless=new", `--remote-debugging-port=${CDP}`, `--user-data-dir=${hoSo}`, "--no-first-run",
  "--no-default-browser-check", "--window-size=420,900", "--lang=vi-VN", "about:blank"], { stdio: "ignore" });
let trang;
for (let i = 0; i < 60 && !trang; i++) {
  try { trang = (await (await fetch(`http://127.0.0.1:${CDP}/json/list`)).json()).find((x) => x.type === "page"); } catch { /* chờ Chrome */ }
  if (!trang) await sleep(500);
}
const ws = new WebSocket(trang.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let so = 0; const cho = {};
ws.onmessage = async (e) => {
  const m = JSON.parse(e.data);
  if (m.id && cho[m.id]) { cho[m.id](m.result ?? m.error); delete cho[m.id]; return; }
  if (m.method !== "Fetch.requestPaused") return;
  const { requestId, request } = m.params;
  const u = new URL(request.url);
  const d = u.pathname.replace(/^\/api\/m\//, "");
  const khoa = `${request.method} ${d}`;
  let body = null; try { body = request.postData ? JSON.parse(request.postData) : null; } catch { /* không JSON */ }
  nhatKy.push({ m: request.method, d, body });
  if (request.method === "OPTIONS") return goi("Fetch.fulfillRequest", { requestId, responseCode: 204, responseHeaders: [] });
  const tl = matMang ? "mat_mang" : kb[khoa];
  if (tl === "mat_mang") return goi("Fetch.failRequest", { requestId, errorReason: "InternetDisconnected" });
  const { status, data } = tl === undefined ? { status: 404, data: { error: "khong_co_duong", message: `pha.mjs chưa giả ${khoa}` } }
    : tl && typeof tl === "object" && "status" in tl ? { status: tl.status, data: tl.body } : { status: 200, data: tl };
  if (tl === undefined) console.log("   (chưa giả)", khoa);
  goi("Fetch.fulfillRequest", { requestId, responseCode: status, responseHeaders: [{ name: "content-type", value: "application/json" }],
    body: Buffer.from(JSON.stringify(data)).toString("base64") });
};
const goi = (method, params = {}) => new Promise((r) => { cho[++so] = r; ws.send(JSON.stringify({ id: so, method, params })); });
await goi("Page.enable");
await goi("Fetch.enable", { patterns: [{ urlPattern: `${GOC}/api/*`, requestStage: "Request" }] });
// PHA_RONG=320: chạy mọi kịch bản ở bề ngang máy nhỏ nhất (UI-FOUNDATIONS #25) và kiểm thêm không phần tử nào tràn ngang.
const RONG = Number(process.env.PHA_RONG) || 390;
await goi("Emulation.setDeviceMetricsOverride", { width: RONG, height: 844, deviceScaleFactor: 2, mobile: true });
await goi("Emulation.setLocaleOverride", { locale: "vi-VN" });   // chữ app theo ngôn ngữ máy — người dùng Việt
const js = async (expr) => (await goi("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true })).result?.value;
const chu = () => js("document.body.innerText");
const di = async (duong, token = "tok-thu") => {
  await goi("Page.navigate", { url: `${GOC}/` });
  await sleep(300);
  await js(token ? `localStorage.setItem("aiirob_token", ${JSON.stringify(token)})` : `localStorage.clear()`);
  await goi("Page.navigate", { url: `${GOC}${duong}` });
};
const doi = async (txt, ms = 8000) => { for (let t = 0; t < ms; t += 250) { if ((await chu())?.includes(txt)) return true; await sleep(250); } return false; };
/** Bấm vào chữ `txt` bằng chuột thật (CDP Input) — Pressable của react-native-web nghe pointer, không nghe .click(). */
const bam = async (txt) => {
  const r = await js(`(() => { const t = ${JSON.stringify(txt)};
    const el = [...document.querySelectorAll("div,span")].filter((e) => e.innerText?.trim() === t).pop();
    if (!el) return null; el.scrollIntoView({ block: "center" }); const b = el.getBoundingClientRect(); return { x: b.x + b.width / 2, y: b.y + b.height / 2 }; })()`);
  if (!r) return false;
  for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) await goi("Input.dispatchMouseEvent", { type, x: r.x, y: r.y, button: "left", clickCount: 1 });
  await sleep(400);
  return true;
};


// ---------------------------------------------------------------- kịch bản
let sai = 0;
const kq = [];
const xet = (dk, ten) => { kq.push([dk, ten]); console.log(`${dk ? "đạt" : "SAI"} ${ten}`); if (!dk) sai++; };
const kichBan = async (ten, fn) => { console.log(`\n# ${ten}`); kb = { ...coBan }; matMang = false; nhatKy.length = 0; try { await fn(); } catch (e) { xet(false, `${ten}: lỗi ${e}`); }
  if (RONG < 390) {
    // Chỉ xét phần tử có chữ (chữ, nút) + bề ngang cuộn của trang: ảnh mascot trang trí cố ý chờm mép ở góc (right -8, bị cắt, không cuộn).
    const tran = await js(`[...document.querySelectorAll("div,span,img")].filter((e) => { const b = e.getBoundingClientRect(); return b.width > 0 && e.innerText?.trim() && (b.right > innerWidth + 1 || b.left < -1); }).map((e) => (e.innerText || e.getAttribute("src") || e.tagName).trim().slice(0, 30)).concat(document.scrollingElement.scrollWidth > innerWidth ? ["trang cuộn ngang"] : [])`);
    xet(!tran.length, `không tràn ngang ở ${RONG}pt${tran.length ? ": " + tran.slice(0, 6).join(" | ") : ""}`);
  }
};

await kichBan("Mở app khi mất mạng (đang có phiên)", async () => {
  matMang = true;
  await di("/");
  xet(await doi("Chưa kết nối được mạng"), "hiện màn chờ mạng, không coi là đăng xuất");
  xet(!(await chu()).includes("Đăng nhập"), "không về màn Đăng nhập/Chào");
  matMang = false;
  xet(await doi("Na", 9000), "có mạng lại → tự vào app");
});

await kichBan("Danh sách trống", async () => {
  kb["GET gia-dinh"] = { con: [] };
  await di("/");
  xet(await doi("Thêm con"), "Gia đình trống có lời mời Thêm con");
  await di("/hoc");
  xet(await doi("Chưa có con nào") && await doi("Thêm con"), "tab Học trống có câu giải thích + Thêm con");
});

await kichBan("Lần đầu dùng: con chưa chọn khoá / chưa có khoá / chưa học buổi nào", async () => {
  kb["GET gia-dinh"] = { con: [
    { ...con0(), id: "c1", ten: "Na", chon: null, hien: null },
    { ...con0(), id: "c2", ten: "Bin", chon: null, hien: null, khoa: [] },
    { ...con0(), id: "c3", ten: "Su", lanCuoi: null },
  ] };
  await di("/hoc");
  xet(await doi("Chọn khoá để bắt đầu học"), "Học: con chưa chọn khoá → mời chọn khoá");
  xet(await doi("Nhập mã lớp để có khoá học"), "Học: con chưa có khoá → mời nhập mã lớp");
  xet(await doi("Chạm để học buổi đầu"), "Học: con chưa học buổi nào → mời học buổi đầu");
  await di("/");
  xet(await doi("Chọn khoá cho Na") && await doi("Nhập mã lớp cho Bin") && await doi("Su học ngay"), "Gia đình: mỗi con một bước tiếp");
});

await kichBan("Mất mạng giữa luồng", async () => {
  await di("/");
  xet(await doi("Na"), "vào Gia đình");
  matMang = true;
  await bam("Na");
  xet(await doi("Mất kết nối mạng"), "hồ sơ con báo mất mạng (không «Có lỗi»)");
  xet(await doi("Thử lại ngay"), "có nút Thử lại ngay");
  matMang = false;
  xet(await doi("Khách sạn", 9000), "có mạng lại → tự tải lại");
});

await kichBan("Hết lượt hỏi Rob có ngày làm mới", async () => {
  kb["GET con/c1/hoc/hoi"] = { tin: [], ...luot(0) };
  await di("/tre/c1/gia-su");
  xet(await doi("0/20 lượt"), "huy hiệu «0/20 lượt»");
  xet(await doi("Làm mới ngày 01/11"), "«Làm mới ngày 01/11» theo ngày máy chủ");
  xet(await doi("Xem gói Premium"), "có Xem gói Premium");
});

await kichBan("Đổi khoá + Hoàn tác", async () => {
  await di("/tre/c1/khoa");
  xet(await doi("Bài thử"), "màn chọn khoá");
  kb["GET gia-dinh"] = { con: [con0("EN-T")] };
  await bam("Bài thử");
  xet(await doi("Đã đổi khoá của Na sang «Bài thử»"), "toast «Đã đổi khoá…»");
  kb["GET gia-dinh"] = { con: [con0("EN-KS")] };
  await bam("Hoàn tác");
  await sleep(1000);
  const lenh = nhatKy.filter((x) => x.m === "POST" && x.d === "con/c1/khoa").map((x) => x.body?.ma);
  xet(lenh[0] === "EN-T" && lenh.at(-1) === "EN-KS", `Hoàn tác về khoá cũ (gửi: ${lenh.join(" → ")})`);
});

await kichBan("Thanh toán lỗi (web/Android: máy chủ chưa mở IAP)", async () => {
  kb["GET goi"] = { thuTien: true, giaApp: { thang: 59000, nam: 590000 }, gd: { trangThai: "dung_thu", han: null, den: "2026-10-27", conNgay: 6, mien: false },
    con: [{ id: "c1", ten: "Na" }], phuThu: { tuCon: 6, giaCon: 25000, soConThem: 0, tienThang: 0 }, goi: [], iapIos: false, sanPham: { thang: null, nam: null } };
  kb["POST goi/iap"] = { status: 503, body: { error: "chua_bat", message: "Thanh toán trong ứng dụng chưa mở" } };
  await di("/goi");
  xet(await doi("Mua 1 năm"), "có nút mua");
  await bam("Mua 1 năm");
  xet(await doi("Thanh toán trong ứng dụng chưa mở"), "báo rõ lý do");
  xet(await doi("Hỏi AiiLab về gói"), "có nút Hỗ trợ tại chỗ");
});

await kichBan("Gói đã hết hạn có ngày cụ thể", async () => {
  kb["GET con/c1/hoc"] = { con: { id: "c1", ten: "Na" }, khoa: null, buoc: null, xongKhoa: false, hetHan: true, hetHanLuc: "2026-10-12",
    diemThuong: 120, giaSu: luot() };
  await di("/tre/c1/hoc");
  xet(await doi("Premium hết hạn ngày 12/10"), "«Premium hết hạn ngày 12/10»");
  xet(await doi("Xem gói học"), "có Xem gói học");
});

// ---------------------------------------------------------------- dọn
ws.close();
chrome.kill();
may.close();
await sleep(500);
try { rmSync(hoSo, { recursive: true, force: true }); } catch { /* Chrome còn giữ tệp */ }
console.log(`\n${kq.filter((x) => x[0]).length}/${kq.length} đạt`);
process.exit(sai ? 1 : 0);
