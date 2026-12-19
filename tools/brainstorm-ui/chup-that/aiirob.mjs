#!/usr/bin/env node
// Chụp DOM app phụ huynh AiiRob (Expo web, react-native-web) thành HTML tĩnh cho bàn brainstorm — web/that/{html,a,ds.json}.
// Cần:
//   1) máy chủ AiiRob local có /api/m:  BASE_URL=http://127.0.0.1:8879 BI_MAT=$(openssl rand -hex 24) .venv/bin/python server.py 8879
//   2) bản web của app:  cd mobile && EXPO_PUBLIC_API=http://127.0.0.1:8879 CI=1 npx expo export --platform web --output-dir <dist>
// Chạy:  node chup-that/aiirob.mjs <dist> [http://127.0.0.1:8879]
// Dữ liệu mẫu (tài khoản thử, hai con Na + Bin, Na chọn khoá EN-DL) tạo qua API của máy chủ local — không đụng máy chủ thật.
import http from "node:http";
import { readFileSync, writeFileSync, existsSync, mkdirSync, rmSync, mkdtempSync, statSync } from "node:fs";
import { join, resolve, sep, extname, dirname } from "node:path";
import { tmpdir } from "node:os";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { CHUP_TRANG, vietLaiUrl, thanhIos } from "./chup-chung.mjs";

const BS = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DIST = resolve(process.argv[2] || "");
const API = (process.argv[3] || "http://127.0.0.1:8879").replace(/\/$/, "");
if (!existsSync(join(DIST, "index.html"))) { console.error("Thiếu bản web: node chup-that/aiirob.mjs <dist> [api]"); process.exit(2); }
const RA = join(BS, "web/that");
const W = 375, H = 812;
setTimeout(() => { console.error("aiirob.mjs quá 12 phút — dừng"); process.exit(1); }, 12 * 60e3).unref();
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// ---- dữ liệu mẫu qua API local ----
async function api(duong, body, token) {
  const r = await fetch(`${API}/api/m/${duong}`, { method: body === undefined ? "GET" : "POST", headers: { "content-type": "application/json", ...(token ? { authorization: `Bearer ${token}` } : {}) }, body: body === undefined ? undefined : JSON.stringify(body) });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`${duong} ${r.status} ${JSON.stringify(j)}`);
  return j;
}
const duoi = Date.now().toString(36);
const dk = (ten, email) => api("dang-ky", { ten, dinhDanh: email, mk: "thu-ban-brainstorm-" + duoi });
const moi = (await dk("Mẹ Lan", `ban-moi-${duoi}@example.com`)).token;          // tài khoản chưa có con
const ph = (await dk("Mẹ Lan", `ban-co-con-${duoi}@example.com`)).token;        // tài khoản có hai con
const { moi: con } = await api("con", { ten: "Na, Bin" }, ph);
const na = con.find((c) => c.ten === "Na").id, bin = con.find((c) => c.ten === "Bin").id;
await api(`con/${na}/khoa`, { ma: "EN-DL" }, ph);
try { await api(`con/${na}/hoc/hoi`, { noiDung: "Rob ơi, «check-in» nghĩa là gì ạ?" }, ph); } catch (e) { console.log("bỏ qua hỏi Rob:", e.message); }

// ---- máy chủ tĩnh cho bản web (SPA: đường lạ → index.html) ----
const KIEU = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".ttf": "font/ttf", ".svg": "image/svg+xml", ".ico": "image/x-icon", ".json": "application/json" };
const sv = http.createServer((q, s) => {
  let p; try { p = decodeURIComponent(new URL(q.url, "http://x").pathname); } catch { s.writeHead(400); s.end(); return; }
  let f = resolve(DIST, `.${p}`);
  if (!f.startsWith(DIST + sep) || !existsSync(f) || statSync(f).isDirectory()) f = join(DIST, "index.html");
  s.writeHead(200, { "content-type": KIEU[extname(f)] || "application/octet-stream" }); s.end(readFileSync(f));
});
await new Promise((r) => sv.listen(0, "127.0.0.1", r));
const GOC = `http://127.0.0.1:${sv.address().port}`;

// ---- Chrome headless riêng (profile tạm), bỏ CORS vì /api/m không mở CORS ----
const CDP = 9721;
const hoSo = mkdtempSync(join(tmpdir(), "aiirob-chup-"));
const chrome = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", `--remote-debugging-port=${CDP}`, `--user-data-dir=${hoSo}`, "--no-first-run", "--disable-web-security", "--hide-scrollbars", "--lang=vi-VN", "about:blank"], { stdio: "ignore" });
process.on("exit", () => { try { chrome.kill(); } catch {} try { rmSync(hoSo, { recursive: true, force: true }); } catch {} });
let trang; for (let i = 0; i < 40 && !trang; i++) { try { trang = (await (await fetch(`http://127.0.0.1:${CDP}/json/list`)).json()).find((x) => x.type === "page"); } catch {} if (!trang) await sleep(300); }
if (!trang) throw new Error("không mở được Chrome headless");
const ws = new WebSocket(trang.webSocketDebuggerUrl); await new Promise((r) => (ws.onopen = r));
let n = 0; const cho = {}; ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && cho[m.id]) { cho[m.id](m.result ?? { loi: m.error }); delete cho[m.id]; } };
const goi = (method, params = {}) => new Promise((r) => { cho[++n] = r; ws.send(JSON.stringify({ id: n, method, params })); });
const js = async (expr) => (await goi("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true })).result?.value;
await goi("Page.enable"); await goi("Runtime.enable");
await goi("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 2, mobile: true });
await goi("Emulation.setTouchEmulationEnabled", { enabled: true });
// tai thỏ + thanh home như iPhone (react-native-safe-area-context đọc env(safe-area-inset-*) ⇒ padding nằm sẵn trong DOM chụp)
{ const kq = await goi("Emulation.setSafeAreaInsetsOverride", { insets: { top: 50, bottom: 34, left: 0, right: 0 } }); if (kq?.loi) console.log("(không đặt được safe area)", JSON.stringify(kq.loi)); }
await goi("Emulation.setLocaleOverride", { locale: "vi-VN" }); await goi("Emulation.setTimezoneOverride", { timezoneId: "Asia/Ho_Chi_Minh" });
const di = async (url) => { await goi("Page.navigate", { url }); await sleep(400); for (let i = 0; i < 40; i++) { if (await js("document.readyState") === "complete") break; await sleep(250); } };
const datToken = async (t) => { await di(`${GOC}/__trong`); await js(t ? `localStorage.setItem("aiirob_token", ${JSON.stringify(t)})` : `localStorage.clear()`); };
const choChu = async (chu, ms = 8000) => { for (let i = 0; i < ms / 250; i++) { if (await js(`document.body.innerText.includes(${JSON.stringify(chu)})`)) return true; await sleep(250); } return false; };
const bam = (chu) => js(`(() => { const ds = [...document.querySelectorAll('[role=button],button,a')].filter((e) => e.innerText.trim().includes(${JSON.stringify(chu)})); const e = ds.sort((a, b) => a.innerText.length - b.innerText.length)[0]; if (!e) return false; e.click(); return true; })()`);

// ---- danh sách màn: key khớp web/hanh-trinh/*.js ----
const MAN = [
  { key: "ph-chao", t: null, url: "/", chu: "Đăng ký phụ huynh" },
  { key: "ph-dang-ky", t: null, url: "/dang-ky", chu: "Mẹ Lan" },
  { key: "ph-dang-nhap", t: null, url: "/dang-nhap", chu: "Đăng nhập" },
  { key: "ph-cac-con-trong", t: moi, url: "/", chu: "con" },
  { key: "ph-them-con", t: moi, url: "/them-con", chu: "Na, Bin" },
  { key: "ph-cac-con", t: ph, url: "/", chu: "Bin" },
  { key: "ph-ho-so-con", t: ph, url: `/tre/${bin}`, chu: "Bin" },
  { key: "ph-chon-khoa", t: ph, url: `/tre/${bin}/khoa`, chu: "Tiếng Anh" },
  { key: "ph-tab-hoc", t: ph, url: "/hoc", chu: "Na" },
  { key: "ph-trang-hoc", t: ph, url: `/tre/${na}/hoc`, chu: "Hỏi Rob", cho2: 2500 },
  { key: "ph-hoi-rob", t: ph, url: `/tre/${na}/gia-su`, chu: "Rob", cho2: 2500 },
  { key: "ph-ho-so-na", t: ph, url: `/tre/${na}`, chu: "Na" },
  { key: "ph-cai-dat", t: ph, url: "/cai-dat", chu: "Mẹ Lan" },
  { key: "ph-goi", t: ph, url: "/goi", chu: "" },
  { key: "ph-ket-noi", t: ph, url: "/ket-noi", chu: "ChatGPT" },
  { key: "ph-ho-tro", t: ph, url: "/ho-tro", chu: "" , cho2: 2500 },
  { key: "ph-xoa-tk", t: ph, url: "/xoa-tai-khoan", chu: "Xoá" },
];
const chi = process.env.CHI ? new RegExp(process.env.CHI) : null;

mkdirSync(join(RA, "html"), { recursive: true });
const tepDs = join(RA, "ds.json");
const ds = existsSync(tepDs) ? JSON.parse(readFileSync(tepDs, "utf8")) : {};
const gio = "08:45";
let tokenDang;
for (const m of MAN) {
  if (chi && !chi.test(m.key)) continue;
  if (tokenDang !== m.t) { await datToken(m.t); tokenDang = m.t; }
  await di(GOC + m.url);
  const thay = m.chu ? await choChu(m.chu) : true;
  await js("document.fonts.ready.then(() => true)");
  await sleep(m.cho2 ?? 1600);
  await js(`Promise.race([new Promise((r) => setTimeout(r, 3000)), Promise.all([...document.images].map((i) => i.complete ? 1 : new Promise((r) => { i.addEventListener("load", r, { once: true }); i.addEventListener("error", r, { once: true }); })))])`);
  // chiều cao «100%» của html/body/#root ⇒ px cố định: ảnh thu nhỏ (html-to-image) và ảnh MCP dựng màn trong khung không có html/body thật
  await js(`for (const e of [document.documentElement, document.body, ...document.querySelectorAll("#root, #root *")]) { if (Math.round(e.getBoundingClientRect().height) === ${H} && getComputedStyle(e).position !== "fixed") e.style.height = "${H}px"; }`);
  // đóng băng hoạt ảnh vào (Reanimated/RN-web dùng CSS animation opacity 0→1): giữ giá trị đang thấy, bỏ animation — ảnh thu nhỏ dựng lại DOM sẽ không chạy lại từ opacity 0
  await js(`for (const e of document.querySelectorAll("#root *")) { const c = getComputedStyle(e); if (c.animationName === "none") continue; const o = c.opacity, t = c.transform; e.style.animation = "none"; e.style.opacity = o; if (t && t !== "none") e.style.transform = t; }`);
  let html = await js(CHUP_TRANG);
  if (!html) { console.log("CHỤP LỖI", m.key); continue; }
  html = vietLaiUrl(html, { dist: DIST, goc: GOC, raThuMuc: join(RA, "a") });
  // địa chỉ máy chủ local + email thử ⇒ chữ như bản thật
  html = html.split(API).join("https://aiirob.aiilab.vn").split(new URL(API).host).join("aiirob.aiilab.vn").replace(/ban-(moi|co-con)-[a-z0-9]+@example\.com/g, "melan@gmail.com");
  // thanh trạng thái đặt CUỐI body: ảnh thu nhỏ của bàn chụp phần tử con đầu tiên của body (phải là #root, không phải thanh trạng thái)
  html = html.replace("</body>", () => thanhIos(gio) + "</body>");
  writeFileSync(join(RA, "html", m.key + ".html"), html);
  const chuTrang = (await js("document.body.innerText")) || "";
  ds[m.key] = { w: W, h: H, anh: "", nguon: `mobile/src/app — ${m.url.replace(/hv-[a-z0-9]+/g, ":id")}`, ke: null };
    console.log(thay ? "chụp" : "CHƯA THẤY CHỮ", m.key, (html.length / 1024).toFixed(0) + "KB", "·", chuTrang.replace(/\s+/g, " ").slice(0, 110));
}
writeFileSync(tepDs, JSON.stringify(ds, null, 1) + "\n");
sv.close(); ws.close(); process.exit(0);
