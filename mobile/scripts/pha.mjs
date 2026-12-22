// «Cố tình phá» tự động (Premium G): chạy bản WEB EXPORT của app AiiRob (phụ huynh) trong một Chrome headless RIÊNG (hồ sơ tạm — không đụng
// trình duyệt của ai), chặn MỌI lời gọi /api/m bằng CDP Fetch và trả dữ liệu giả theo kịch bản: mất mạng lúc mở / giữa luồng, danh
// sách trống, hết lượt hỏi Rob, nhiều khoá (thêm / ngừng), thanh toán lỗi, gói hết hạn có ngày. Không gọi máy chủ thật.
//
//   EXPO_PUBLIC_API=http://localhost:8091 npx expo export --platform web --output-dir <thư mục>
//   node scripts/pha.mjs <thư mục> [đường chrome]
//   node scripts/pha.mjs <thư mục> --giao-dien     # cổng chuẩn giao diện (scripts/giao-dien.mjs)
// Kết quả: từng kịch bản «đạt/SAI» + mã thoát 1 nếu có SAI. Ghi chỗ lệch vào docs/TRANG-THAI.md.
import http from "node:http";
import { readFileSync, writeFileSync, existsSync, statSync, mkdtempSync, rmSync } from "node:fs";
import { join, resolve, sep, extname } from "node:path";
import { tmpdir } from "node:os";
import { spawn } from "node:child_process";

const DIR = process.argv[2] ?? "dist";
const CHROME = process.argv.slice(3).find((x) => !x.startsWith("--")) ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const CONG = Number(process.env.PHA_CONG ?? 8091), CDP = Number(process.env.PHA_CDP ?? 9399), GOC = `http://localhost:${CONG}`;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---------------------------------------------------------------- web tĩnh (SPA: đường lạ → index.html)
const LOAI = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png", ".ico": "image/x-icon", ".json": "application/json", ".ttf": "font/ttf", ".webp": "image/webp" };
const may = http.createServer((req, res) => {
  let p; try { p = decodeURIComponent((req.url ?? "/").split("?")[0]); } catch { res.writeHead(400); res.end(); return; } // %-mã hỏng: không để sập cả lượt pha
  const goc = resolve(DIR);
  let f = resolve(goc, `.${p}`); // chỉ phục vụ tệp NẰM TRONG DIR (chặn /../)
  if (!f.startsWith(goc + sep) || !existsSync(f) || statSync(f).isDirectory()) f = join(goc, "index.html");
  res.writeHead(200, { "content-type": LOAI[extname(f)] ?? "application/octet-stream" });
  // react-native-web luôn báo fontScale 1 ⇒ cho kịch bản giả cỡ chữ hệ thống qua localStorage «pha_fs» (chỉ trong máy chủ thử này)
  res.end(extname(f) === ".js" ? readFileSync(f, "utf8").replaceAll(/fontScale:\s*1\b/g, 'fontScale:Number(localStorage.getItem("pha_fs"))||1') : readFileSync(f));
}).listen(CONG, "localhost"); // chỉ loopback, khớp GOC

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
// liên kết AiiGrow (aiigrow_webhook.py): mặc định chưa liên kết; mã thật dài 41 ký tự ⇒ đo tràn dòng ở 320px
const MA_AIIGROW = "3f9a1c0e7b2d4a6f8e1c.c1d2e3f4a5b6c7d8e9f0";
coBan["GET con/c1/aiigrow"] = { ma: null };
coBan["GET con/c1/bao-cao"] = {                                // #285
  tuan: { tu: "2026-12-21", den: "2026-12-27", soBuoi: 1, buoi: 1, diem: 80, diemTong: 120, soXong: 7, soMuc: 8, phut: 15, tuTin: "Rất tự tin" },
  nhanXet: { khoa: "Khách sạn", buoi: 1, chu: "Na nói được 7/8 câu, như «I'm ready!». Ba Mẹ luyện thêm với con nhé.", diemTot: ["I'm ready!"], canRen: ["Room 302, please."],
    baMeThu: "Đố con số phòng ở nhà." }, chon: "EN-KS",
  khoa: [{ ...KA, buoiCuaKhoa: [{ so: 1, chuDe: "Chào và xác nhận thông tin đặt phòng", trangThai: "xong", diem: 80 },
    { so: 2, chuDe: "Hỏi đường ở sân bay", trangThai: "sap-hoc", diem: null }, { so: 3, chuDe: "Đặt phòng khách sạn", trangThai: "chua-mo", diem: null }] },
  { ...KB, buoiCuaKhoa: null }],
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
  void goi("Fetch.fulfillRequest", { requestId, responseCode: status, responseHeaders: [{ name: "content-type", value: "application/json" }],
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
// không phân biệt hoa/thường: tiêu đề nhóm (`Nhom`) viết hoa bằng CSS nên innerText ra chữ HOA
const doi = async (txt, ms = 8000) => { for (let t = 0; t < ms; t += 250) { if ((await chu())?.toLowerCase().includes(txt.toLowerCase())) return true; await sleep(250); } return false; };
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


// ---------------------------------------------------------------- cổng chuẩn giao diện (--giao-dien, scripts/giao-dien.mjs)
// node scripts/pha.mjs <thư mục> --giao-dien — đo 5 luật (TUONG-PHAN, NUT-2-DONG, DE-ANH, TRAN, GIAN-CHU) trên mọi màn chính ở 320 / 390 /
// 390 + giãn chữ, dữ liệu giả đủ dài để lộ lỗi (tên con dài, tên khoá dài). Mã thoát 1 khi còn lỗi. GD_CHUP=<thư mục> chụp màn có lỗi.
if (process.argv.includes("--giao-dien")) {
  const { chayCong } = await import("./giao-dien.mjs");
  const KD = { ...khoa("EN-KS", "Tiếng Anh du lịch — Nhận phòng khách sạn"), ngay: 3, soNgay: 20 };
  const dai = { ...con0(), ten: "Nguyễn Ngọc Bảo Anh", hien: KD, khoa: [KD, KB], lop: [{ ma: "L1", ten: "Lớp Tiếng Anh cô Hoa" }] };
  const them = {
    "GET toi": { ph: { id: "p1", ten: "Mẹ Bảo Anh", tenDangNhap: "me.bao.anh@vidu.vn" }, ketNoi: { daKetNoi: true, client: "ChatGPT" }, soCon: 2,
      lienKet: ["google", "apple"], goiAppleDen: "2027-05-01" },
    "GET gia-dinh": { con: [dai, { ...con0(), id: "c2", ten: "Bin", chon: null, hien: null, lanCuoi: null, diemThuong: 0 }] },
    "GET con/c1/hoc": { con: { id: "c1", ten: "Nguyễn Ngọc Bảo Anh" }, khoa: { ma: "EN-KS", ten: KD.ten, loai: "noi", ngay: 3, soNgay: 20 },
      buoc: { loai: "noi", nodeId: "n03", viTri: 3, tong: 10, giaiDoan: "S5", tenGiaiDoan: "Câu mới", vai: "Lễ tân khách sạn",
        tinhHuong: "Con đến quầy lễ tân khách sạn và muốn nhận phòng đã đặt trước bằng tên của mình.",
        loiRob: "Con thử nói với lễ tân rằng con đã đặt phòng trước nhé!", mauCau: "I have a reservation under the name Bao Anh.",
        tuMoi: [{ noiDung: "reservation", nghia: "sự đặt chỗ trước" }, { noiDung: "check in", nghia: "nhận phòng" }], buoi: { so: 1, tong: 3 }, daSai: 0 },
      xongKhoa: false, hetHan: false, hetHanLuc: null, diemThuong: 120, giaSu: luot() },
    "GET con/c1/hoc/hoi": { tin: [
      { vai: "con", noiDung: "Reservation nghĩa là gì vậy Rob?", luc: new Date(Date.now() - 60000).toISOString() },
      { vai: "rob", noiDung: "Reservation là «sự đặt chỗ trước» — ví dụ đặt phòng khách sạn trước khi đến. Con thử đặt câu với từ này nhé!", luc: new Date().toISOString() }],
      ...luot(12) },
    "GET goi": { thuTien: true, giaApp: { thang: 59000, nam: 590000 }, gd: { trangThai: "dung_thu", han: null, den: "2026-10-27", conNgay: 6, mien: false },
      con: [{ id: "c1", ten: "Nguyễn Ngọc Bảo Anh" }, { id: "c2", ten: "Bin" }], phuThu: { tuCon: 6, giaCon: 25000, soConThem: 0, tienThang: 0 }, goi: [],
      iapIos: false, sanPham: { thang: null, nam: null } },
    "GET ho-tro": { id: "t1", trangThai: "mo", adminXemLuc: null, tin: [
      { id: "h1", vai: "ph", noiDung: "Con nhà mình học khoá khách sạn bị kẹt ở câu 3, nhờ AiiLab xem giúp.", kichHoat: null, luc: new Date(Date.now() - 3600000).toISOString() },
      { id: "h2", vai: "admin", noiDung: "Chào chị, AiiLab đã mở lại bài cho bé. Chị bấm «Mở lại bài» trong màn học giúp em nhé.", kichHoat: null, luc: new Date().toISOString() }] },
  };
  const M = (ten, duong, cho, tc = {}) => ({ ten, duong, cho, ...tc });
  const dsMan = [
    M("Chào (chưa đăng nhập)", "/", "Đăng", { token: null }),
    M("Đăng nhập", "/dang-nhap", "Mật khẩu", { token: null }),
    M("Đăng ký", "/dang-ky", "Mật khẩu", { token: null }),
    M("Các con", "/", "Bảo Anh"),
    M("Các con trống", "/", "Thêm con", { kb: { "GET gia-dinh": { con: [] } } }),
    M("Học (chọn con)", "/hoc", "Bảo Anh"),
    M("Cài đặt", "/cai-dat", "Rob đồng hành cùng"),
    M("Hồ sơ các con", "/ho-so-cac-con", "Thêm con mới"),
    M("Hồ sơ con", "/tre/c1", "Bảo Anh"),
    M("Hồ sơ con (AiiGrow chưa liên kết)", "/tre/c1", "Dán mã liên kết"),
    M("Hồ sơ con (AiiGrow đã liên kết)", "/tre/c1", MA_AIIGROW, { kb: { "GET con/c1/aiigrow": { ma: MA_AIIGROW } } }),
    M("Chọn khoá", "/tre/c1/khoa", "Bài thử"),
    M("Học bài", "/tre/c1/hoc", "reservation"),
    M("Hỏi Rob", "/tre/c1/gia-su", "Rob"),
    M("Thêm con", "/them-con", "Tên con"),
    M("Sửa hồ sơ", "/tre/c1/sua", "Lưu thay đổi"),
    M("Báo cáo học tập", "/tre/c1/bao-cao", "Cùng con học Buổi 2"),
    M("Gói", "/goi", "Gói"),
    M("Hỗ trợ", "/ho-tro", "Mở lại bài"),
    M("Học cùng ChatGPT/Claude", "/ket-noi", "ChatGPT"),
    M("Xoá tài khoản", "/xoa-tai-khoan", "Xoá vĩnh viễn"),
  ];
  const vao = async (m) => {
    kb = { ...coBan, ...them, ...(m.kb ?? {}) };
    await di(m.duong, m.token === undefined ? "tok-thu" : m.token);
    if (await doi(m.cho, 8000)) return true;
    console.log(`    KHÔNG TẢI: chưa thấy «${m.cho}» ở ${m.duong}: ${(await chu())?.replace(/\s+/g, " ").slice(0, 160)}`);
    return false;   // cổng tính là lỗi — màn trắng/lỗi tải không được «đạt» (Codex P1 #210)
  };
  const tong = await chayCong({ goi, js, sleep, dsMan, vao });
  ws.close(); chrome.kill(); may.close();
  await sleep(500);
  try { rmSync(hoSo, { recursive: true, force: true }); } catch { /* Chrome còn giữ tệp */ }
  process.exit(tong ? 1 : 0);
}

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

// PHA_CHUP=<thư mục>: lưu ảnh màn đang mở
const chup = async (ten) => { if (process.env.PHA_CHUP) writeFileSync(join(process.env.PHA_CHUP, `${ten}-${RONG}.png`), Buffer.from((await goi("Page.captureScreenshot", { format: "png" })).data, "base64")); };
/** Giả chữ hệ thống lớn: nhân 1,6 cỡ chữ + giãn dòng của mọi chữ (web không có cỡ chữ hệ thống như máy thật). */
const phongChu = async () => {
  await js(`[...document.querySelectorAll("div[dir=auto]")].map((e) => [e, getComputedStyle(e)]).map(([e, c]) => [e, parseFloat(c.fontSize), parseFloat(c.lineHeight)])
    .forEach(([e, f, l]) => { e.style.fontSize = f * 1.6 + "px"; if (l) e.style.lineHeight = l * 1.6 + "px"; })`);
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
  xet(await doi("Chọn hồ sơ của con để học") && await doi("Khoá đang học") && await doi("Chưa chọn khoá"), "Học: thẻ từng con có nhãn «Khoá đang học» (#281)");
  xet(await doi("Chọn khoá"), "Học: con chưa chọn khoá → nút Chọn khoá");
  xet(await doi("Nhập mã lớp"), "Học: con chưa có khoá → nút Nhập mã lớp");
  xet(await doi("Học ngay"), "Học: con có khoá → nút Học ngay");
  await di("/ho-so-cac-con");
  xet(await doi("Chưa chọn khoá học") && await doi("Chọn khoá để con bắt đầu học") && await doi("120 điểm thưởng") && await doi("Thêm con mới"), "Hồ sơ các con (#283): thẻ từng con + Thêm con mới");
  await di("/");
  xet(await doi("Chọn khoá cho Na") && await doi("Nhập mã lớp cho Bin") && await doi("Học ngay") && await doi("Khoá"), "Gia đình: mỗi con một bước tiếp, con có khoá thêm nút «＋ Khoá» (#279)");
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

await kichBan("Nhãn nút học cùng trạng thái cùng chữ, nút không dính thanh tiến độ (#302)", async () => {
  const dh = (ma, ten, them) => ({ ...khoa(ma, ten), diem: 40, buoi: { so: 2, tong: 24, chuDe: "Nhận phòng", cauMau: "Hello" }, ...them });
  const ds = [dh("EN-A", "Tiếng Anh du lịch — cơ bản", { daHoc: false }), dh("EN-B", "Tiếng Anh du lịch — nâng cao"), dh("EN-C", "Toán lớp 2", { xong: true, buoi: null })];
  kb["GET gia-dinh"] = { con: [{ ...con0("EN-C"), dangHoc: ds, hien: ds[2] }] };
  const nhan = () => js(`[...document.querySelectorAll('[role=button][aria-label^="Na "]')].map((e) => e.innerText.trim()).join("|")`);
  // khoảng hở nhỏ nhất (px) giữa thanh tiến độ và nút của cùng khoá nằm ngay trên nó
  const ho = () => js(`(() => { const nut = [...document.querySelectorAll('[role=button][aria-label^="Na "]')].map((e) => e.getBoundingClientRect());
    const h = [...document.querySelectorAll("[role=progressbar]")].map((t) => t.getBoundingClientRect().top).map((y) => Math.min(...nut.filter((b) => b.bottom <= y + 60 && b.top < y).map((b) => y - b.bottom)));
    return h.length === 3 ? Math.min(...h) : -999; })()`);
  await di("/tre/c1/hoc");
  await doi("hôm nay học khoá nào?"); await sleep(300);   // chờ đủ ba thẻ dựng xong
  xet(await doi("hôm nay học khoá nào?") && await nhan() === "Học|Học tiếp|Ôn", `Trang học: Học / Học tiếp / Ôn (thấy ${await nhan()})`);
  await di("/tre/c1");
  xet(await doi("Na đang học 3 khoá") && await nhan() === "Học|Học tiếp|Ôn", `Hồ sơ con: Học / Học tiếp / Ôn (thấy ${await nhan()})`);
  xet(await ho() >= 12, `Hồ sơ con: nút cách thanh tiến độ ≥ 12 ở ${RONG}pt (đo ${await ho()})`);
  await chup("ho-so");
  await phongChu();
  await sleep(300);
  xet(await ho() >= 12, `Hồ sơ con, chữ lớn 1,6×: nút vẫn cách thanh ≥ 12 ở ${RONG}pt (đo ${await ho()})`);
  await js(`document.querySelector("[role=progressbar]").scrollIntoView({ block: "center" })`);
  await chup("ho-so-chu-lon");
});

await kichBan("Nhiều khoá: Trang học, thêm khoá, ngừng khoá (#276)", async () => {
  const dh = (k, diem, buoi) => ({ ...k, diem, buoi });
  const DA = dh(KA, 40, { so: 2, tong: 24, chuDe: "Nhận phòng", cauMau: "I have a reservation" });
  const DB = dh({ ...KB, daHoc: false, ngay: 1 }, 0, { so: 1, tong: 4, chuDe: "Chào hỏi", cauMau: "Hello" });
  kb["GET gia-dinh"] = { con: [{ ...con0(), dangHoc: [DA, DB] }] };
  await di("/tre/c1/hoc");
  xet(await doi("hôm nay học khoá nào?") && await doi("Học tiếp") && await doi("Mới thêm"), "Trang học: 2 thẻ, khoá gần nhất «Học tiếp», khoá mới «Mới thêm»");
  kb["GET con/c1/hoc"] = { con: { id: "c1", ten: "Na" }, khoa: null, buoc: null, xongKhoa: false, hetHan: false, diemThuong: 40, giaSu: luot() };
  await bam("Học");
  await sleep(800);
  xet(nhatKy.some((x) => x.m === "GET" && x.d === "con/c1/hoc"), "bấm «Học» ở khoá khác ⇒ mở trang học");
  // Khóa của Na: ngừng (hỏi lại) + thêm; mất mạng ⇒ báo lỗi, không đổi danh sách giả
  kb["GET gia-dinh"] = { con: [{ ...con0(), dangHoc: [DA] }] };
  await di("/tre/c1/khoa");
  xet(await doi("Na đang học · 1 khóa") && await doi("Thêm khóa khác") && await doi("Ngừng học"), "Khóa của Na: hai phần");
  matMang = true;
  await bam("+ Thêm");
  xet(await doi("Mất kết nối mạng"), "mất mạng khi «+ Thêm» ⇒ báo lỗi");
  matMang = false;
  kb["POST con/c1/khoa/ngung"] = { ok: true, dangHoc: [] };
  await js("window.confirm = () => true");
  kb["GET gia-dinh"] = { con: [{ ...con0(null), dangHoc: [] }] };
  await bam("Ngừng học");
  await sleep(1000);
  const ng = nhatKy.filter((x) => x.m === "POST" && x.d === "con/c1/khoa/ngung").map((x) => x.body?.ma);
  xet(ng.at(-1) === "EN-KS", `Ngừng học gửi đúng khoá (gửi: ${ng.join(", ")})`);
});

await kichBan("Thanh toán lỗi (web/Android: máy chủ chưa mở IAP)", async () => {
  kb["GET goi"] = { thuTien: true, giaApp: { thang: 59000, nam: 590000 }, gd: { trangThai: "dung_thu", han: null, den: "2026-10-27", conNgay: 6, mien: false },
    con: [{ id: "c1", ten: "Na" }], phuThu: { tuCon: 6, giaCon: 25000, soConThem: 0, tienThang: 0 }, goi: [], iapIos: false, sanPham: { thang: null, nam: null } };
  kb["POST goi/iap"] = { status: 503, body: { error: "chua_bat", message: "Thanh toán trong ứng dụng chưa mở" } };
  await di("/goi");
  xet(await doi("Mua 1 năm") && await doi("Tiết kiệm") && await doi("Đang dùng"), "thẻ đang dùng + thẻ Premium kỳ năm có «Tiết kiệm» + nút mua (#287)");
  await bam("1 tháng");
  xet(await doi("Mua 1 tháng") && !(await chu()).includes("Tiết kiệm"), "đổi kỳ tháng ⇒ nút và nhãn đổi theo");
  await bam("1 năm");
  await bam("Mua 1 năm");
  xet(await doi("Thanh toán trong ứng dụng chưa mở"), "báo rõ lý do");
  xet(await doi("Hỏi AiiLab về gói"), "có nút Hỗ trợ tại chỗ");
});

await kichBan("Vượt bậc gói App Store: màn Gói và lúc thêm con nhắc nâng bậc", async () => {
  kb["GET goi"] = { thuTien: true, giaApp: { thang: 59000, nam: 590000 },
    gd: { trangThai: "hieu_luc", han: "2027-05-01", den: "2027-05-01", conNgay: 190, mien: false, bacApple: 5, canNangBac: true },
    con: ["Na", "Bin", "Su", "Tí", "Tèo", "Mai"].map((ten, i) => ({ id: `c${i + 1}`, ten, coPremium: i < 5 })),
    phuThu: { tuCon: 6, giaCon: 25000, soConThem: 1, tienThang: 25000 }, goi: [], iapIos: false, sanPham: { thang: null, nam: null } };
  await di("/goi");
  xet(await doi("Gói cho 5 con") && await doi("Mai chưa có Premium"), "màn Gói: «Gói cho 5 con» + nói rõ con nào chưa có Premium");
  kb["POST con"] = { moi: [{ id: "c7", ten: "Bo" }], loi: [], canNangBac: true, bacApple: 5 };
  await di("/them-con");
  xet(await doi("Tên con") && await doi("Chưa cần chọn lớp"), "màn Hồ sơ của con (#282)");
  await js(`(() => { const o = document.querySelector("input"); const s = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
    s.call(o, "Bo"); o.dispatchEvent(new Event("input", { bubbles: true })); })()`);
  await sleep(200);
  await bam("Lưu hồ sơ của Bo");
  xet(await doi("cần nâng bậc gói") && await doi("Xem gói") && await doi("Để sau"), "thêm con vượt bậc: ở lại báo cần nâng bậc + Xem gói");
});

await kichBan("Gói đã hết hạn có ngày cụ thể", async () => {
  kb["GET con/c1/hoc"] = { con: { id: "c1", ten: "Na" }, khoa: null, buoc: null, xongKhoa: false, hetHan: true, hetHanLuc: "2026-10-12",
    diemThuong: 120, giaSu: luot() };
  await di("/tre/c1/hoc");
  xet(await doi("Premium hết hạn ngày 12/10"), "«Premium hết hạn ngày 12/10»");
  xet(await doi("Xem gói học"), "có Xem gói học");
});

/** Số dòng đang hiện + chữ có bị bẻ giữa một từ không, của phần tử chữ trong cùng có nội dung `txt`. */
const doChu = (txt) => js(`(() => { const t = ${JSON.stringify(txt)}; const el = [...document.querySelectorAll("div[dir=auto],span")].filter((e) => e.textContent.trim() === t).pop();
  if (!el) return null; const n = document.createTreeWalker(el, NodeFilter.SHOW_TEXT).nextNode(), rg = document.createRange(), khung = el.getBoundingClientRect(); let be = false; const y = new Set();
  for (const m of n.textContent.matchAll(/\\S+/g)) { rg.setStart(n, m.index); rg.setEnd(n, m.index + m[0].length);
    const d = [...rg.getClientRects()].filter((r) => r.width > 1 && r.bottom <= khung.bottom + 3); d.forEach((r) => y.add(Math.round(r.top))); if (new Set(d.map((r) => Math.round(r.top))).size > 1) be = true; }
  return { dong: y.size, be, rong: Math.round(khung.width) }; })()`);
const TEN_DAI = "Nguyễn Hoàng Minh Khôi An Nhiên Thảo";
const conDai = () => ({ con: [{ ...con0(), ten: TEN_DAI, hien: { ...khoa("EN-CB", "Tiếng Anh du lịch — cơ bản"), daHoc: false, ngay: 0, soNgay: 3 } }, { ...con0(), id: "c2" },
  { ...con0(), id: "c3", ten: "Bin", hien: { ...KA, xong: true } }, { ...con0(), id: "c4", ten: "Mai" }] });
const phLan = { ph: { id: "p1", ten: "Mẹ Lan", tenGoi: "Lan", tenDangNhap: "lan@vidu.vn" }, ketNoi: { daKetNoi: false, client: null }, soCon: 4 };

await kichBan("Các con: tên dài không vỡ thẻ (#304), chào cùng tên với Cài đặt (#280)", async () => {
  kb["GET gia-dinh"] = conDai();
  kb["GET toi"] = phLan;
  await di("/");
  xet(await doi("Chào Mẹ Lan!"), "Các con chào «Chào Mẹ Lan!»");
  await sleep(700);
  const cao = () => js(`[...document.querySelectorAll('[role=button][aria-label$=" học ngay"]')].map((e) => { let k = e; while (k && getComputedStyle(k).borderTopLeftRadius !== "24px") k = k.parentElement; return Math.round(k.getBoundingClientRect().height); })`);
  const kiem = async (nhan) => {
    const t = await doChu(TEN_DAI), c = await cao();
    xet(t && t.dong <= 2 && !t.be, `${nhan}: tên ≤ 2 dòng, không bẻ giữa chữ (${JSON.stringify(t)})`);
    console.log(`   cao thẻ ${nhan}: ${c}`);
    return c;
  };
  const c = await kiem("chữ thường");
  xet(c[0] <= c[1] * 1.3, `thẻ tên dài ≤ 1,3 lần thẻ «Na» (${c[0]} / ${c[1]})`);
  await js(`[...document.querySelectorAll('[role=button][aria-label$=" học ngay"]')][0].scrollIntoView({ block: "center" })`);
  await chup("cac-con-ten-dai");
  await phongChu(); await sleep(300);
  await kiem("chữ 1,6×");
  await chup("cac-con-ten-dai-chu-lon");
});

await kichBan("Cài đặt: lời chào, nút chat không đè hàng (#308), Đăng xuất hỏi rồi mới làm (#309)", async () => {
  kb["GET gia-dinh"] = conDai();
  kb["GET toi"] = { ...phLan, ph: { ...phLan.ph, ten: "8524_Trần Thị Kim Nghi", tenGoi: "Nghi" } };
  // phần tử bấm được / mũi tên bị nút chat đè, xét ở mọi vị trí cuộn (bước 40 px)
  const de = () => js(`(async () => { const nut = document.querySelector('[role=button][aria-label="Hỗ trợ"]');
    if (!nut) return ["không thấy nút chat"]; const k = nut.getBoundingClientRect(), ra = new Set();
    const cuon = [...document.querySelectorAll("div")].find((e) => /auto|scroll/.test(getComputedStyle(e).overflowY) && e.scrollHeight > e.clientHeight + 4 && e.getBoundingClientRect().width > 0); if (!cuon) return [];
    for (let y = 0; y <= cuon.scrollHeight; y += 40) { cuon.scrollTop = y; await new Promise((r) => setTimeout(r, 15));
      const v = cuon.getBoundingClientRect();
      for (const e of cuon.querySelectorAll("[role=button]")) { const b = e.getBoundingClientRect(); const duoi = Math.min(b.bottom, v.bottom);
        if (Math.min(b.right, k.right) - Math.max(b.left, k.left) > 1 && Math.min(duoi, k.bottom) - Math.max(b.top, k.top) > 1) ra.add((e.innerText || "?").split("\\n")[0].slice(0, 24)); } }
    cuon.scrollTop = 0; return [...ra]; })()`);
  await di("/cai-dat");
  xet(await doi("Chào Phụ huynh Nghi"), "chào «Chào Phụ huynh Nghi»");
  await sleep(900);
  const t = await doChu("Chào Phụ huynh Nghi");
  xet(t && t.dong <= 3 && !t.be, `lời chào ≤ 3 dòng (${JSON.stringify(t)})`);
  await chup("cai-dat");
  if (RONG < 390) { const d = await de(); xet(!d.length, `Cài đặt: nút chat không đè nút/hàng nào khi cuộn${d.length ? ": " + d.join(" | ") : ""}`); }
  await js(`window.__hoi = []; window.confirm = (c) => { window.__hoi.push(c); return false; }`);
  await bam("Đăng xuất");
  const hoi = await js("window.__hoi");
  xet(hoi.length === 1 && hoi[0].includes("Đăng xuất khỏi máy này?") && hoi[0].includes("lan@vidu.vn"), `bấm Đăng xuất ⇒ hỏi, có tên tài khoản (${JSON.stringify(hoi)})`);
  xet(!nhatKy.some((x) => x.d === "dang-xuat") && (await chu()).includes("Xoá tài khoản"), "Huỷ ⇒ vẫn ở Cài đặt");
  await chup("cai-dat-cuoi");
  await phongChu(); await sleep(300);
  await js(`document.querySelectorAll("div").forEach((e) => { e.scrollTop = 0; })`);
  await chup("cai-dat-chu-lon");
  kb["POST dang-xuat"] = { ok: true };
  await js("window.confirm = () => true");
  await bam("Đăng xuất");
  xet(await doi("Đăng ký") && nhatKy.some((x) => x.m === "POST" && x.d === "dang-xuat") && !(await js(`localStorage.getItem("aiirob_token")`)), "Đồng ý ⇒ về màn đầu, xoá phiên");
  await js("history.back()"); await sleep(800);
  xet(!(await chu()).includes("Xoá tài khoản"), "nút Back không vào lại màn trong");
  kb["GET toi"] = phLan;
  await di("/cai-dat");
  xet(await doi("Chào Mẹ Lan") && !(await chu()).includes("Chào Mẹ Lan!"), "Cài đặt chào «Chào Mẹ Lan»");
  await di("/hoc");
  await doi("Chọn hồ sơ của con để học"); await sleep(900);
  if (RONG < 390) { const d = await de(); xet(!d.length, `tab Học: nút chat không đè nút nào khi cuộn${d.length ? ": " + d.join(" | ") : ""}`); }
  await chup("hoc");
  await phongChu(); await sleep(300); await chup("hoc-chu-lon");
});

await kichBan("Nhập mã 6 số: số hiện trong ô, ô thật ẩn hẳn trên web (#305)", async () => {
  kb["POST dang-ky/gui-ma"] = { guiLai: 45 };
  await di("/dang-ky", null);
  await doi("Mật khẩu");
  const go = async (nhan, v) => { await js(`document.querySelector('input[aria-label^="${nhan}"]').focus()`); await goi("Input.insertText", { text: v }); await sleep(100); };
  await go("Email", "lan@vidu.vn"); await go("Mật khẩu", "matkhau123"); await go("Nhập lại", "matkhau123");
  await bam("Gửi mã xác nhận →");
  xet(await doi("Nhập mã xác nhận"), "tới màn nhập mã");
  const o = () => js(`(() => { const i = document.querySelector("input[aria-label='Mã xác nhận 6 số']"); const cs = getComputedStyle(i);
    return { mo: cs.opacity, ac: i.autocomplete, v: i.value, so: [...i.parentElement.firstElementChild.children].map((e) => e.innerText.trim()).join(""), vien: [...i.parentElement.firstElementChild.children].findIndex((e) => getComputedStyle(e).borderTopWidth === "2px") }; })()`);
  await go("Mã xác nhận", "123"); await sleep(200);
  let k = await o();
  xet(k.so === "123" && k.vien === 3 && k.mo === "0" && k.ac === "off", `gõ 123 ⇒ hiện 123, ô thứ 4 viền tím, ô thật ẩn (${JSON.stringify(k)})`);
  await chup("nhap-ma");
  for (const type of ["keyDown", "keyUp"]) await goi("Input.dispatchKeyEvent", { type, key: "Backspace", code: "Backspace", windowsVirtualKeyCode: 8 });
  await sleep(150); k = await o();
  xet(k.so === "12" && k.vien === 2, `xoá lùi ⇒ còn 12, viền lùi (${JSON.stringify(k)})`);
  await js(`document.querySelector("input[aria-label='Mã xác nhận 6 số']").select()`);
  await goi("Input.insertText", { text: "123 456" }); await sleep(200); k = await o();
  xet(k.so === "123456", `dán «123 456» ⇒ đủ 6 số (${k.so})`);
});

await kichBan("Thanh tab: chữ không bị cắt ở màn hẹp và chữ hệ thống lớn (#316)", async () => {
  for (const rong of [320, 360, 400]) for (const co of [1, 1.3, 2]) {
    await goi("Emulation.setDeviceMetricsOverride", { width: rong, height: 700, deviceScaleFactor: 2, mobile: true });
    await js(`localStorage.setItem("pha_fs", "${co}")`);
    await di("/");
    await doi("Cài đặt"); await sleep(700);
    // từng tab: dòng chữ phải nằm trọn trong mọi khung cắt (khung chữ, thanh tab, màn hình), vùng bấm ≥ 44, không chạm nút chat
    const d = await js(`(() => { const chat = document.querySelector('[role=button][aria-label="Hỗ trợ"]')?.parentElement.getBoundingClientRect(), thanh = document.querySelector("[role=tablist]").getBoundingClientRect();
      return [...document.querySelectorAll("[role=tab]")].map((t) => { const b = t.getBoundingClientRect(), n = document.createTreeWalker(t, NodeFilter.SHOW_TEXT).nextNode(), e = n.parentElement, k = e.getBoundingClientRect();
        const rg = document.createRange(); rg.selectNodeContents(n); const c = rg.getBoundingClientRect(), loi = [];
        if (c.bottom > Math.min(thanh.bottom, innerHeight) + 0.5) loi.push("cắt đáy " + (c.bottom - Math.min(thanh.bottom, innerHeight)).toFixed(1));
        if (c.height > k.height + 0.5 || e.scrollWidth > e.clientWidth) loi.push("khung chữ " + [k.width, k.height, c.width, c.height].map(Math.round));
        if (b.width < 44 || b.height < 44) loi.push("vùng bấm " + Math.round(b.width) + "×" + Math.round(b.height));
        if (chat && b.right > chat.left + 1 && b.bottom > chat.top && innerWidth < 390) loi.push("chạm nút chat");
        return n.textContent + (loi.length ? ": " + loi.join(", ") : "") + " [" + parseFloat(getComputedStyle(e).fontSize) + "px]"; }); })()`);
    xet(d?.length === 3 && !d.some((x) => x.includes(":")), `${rong}pt, chữ ×${co}: ${d?.join(" · ")}`);
    await chup(`tab-${rong}-x${co}`);
  }
  await js(`localStorage.removeItem("pha_fs")`);
  await goi("Emulation.setDeviceMetricsOverride", { width: RONG, height: 844, deviceScaleFactor: 2, mobile: true });
});

// ---------------------------------------------------------------- dọn
ws.close();
chrome.kill();
may.close();
await sleep(500);
try { rmSync(hoSo, { recursive: true, force: true }); } catch { /* Chrome còn giữ tệp */ }
console.log(`\n${kq.filter((x) => x[0]).length}/${kq.length} đạt`);
process.exit(sai ? 1 : 0);
