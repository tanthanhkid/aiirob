"""Onboard BẮT BUỘC cho mọi vai (Thanh 17/10 22:2x): lần đầu vào web là đi qua một chuỗi màn, mỗi màn
đúng MỘT bước, xong bước mới mở bước sau; xong hết mới vào trang chính. Tự dùng được, không cần ai chỉ.

    học viên  /chon-khoa/bat-dau   ai học (mình / con) → công cụ AI → từng bước nối → máy chủ xác nhận
                                   → chọn khoá (cha mẹ: thêm bé → chọn khoá cho bé) → xong
    giáo viên /giao-vien/bat-dau   công cụ AI → từng bước nối → máy chủ xác nhận → khoá nháp đầu tiên → xong
    quản trị  /admin/bat-dau       tài khoản giáo viên đầu tiên → tài khoản học viên đầu tiên → gửi hướng dẫn → xong

Bước «đã kết nối» KHÔNG cho người dùng tự tích: chỉ qua khi `kho.ghi_ket_noi` đã ghi — tức máy chủ đã nhận
một lượt MCP mang token hợp lệ của chính người đó (server.McpApp). Các bước khác cũng đo trên dữ liệu thật
(đã có khoá chọn, đã có hồ sơ bé, đã có khoá nháp do mình là tác giả…). Màn chờ tự hỏi `…/bat-dau/kiem`
mỗi 3 giây, thấy xong là tự sang màn sau.

Kết nối lại / đổi công cụ: `…/bat-dau?lai=1` — chạy lại riêng đoạn công cụ AI, đòi một lượt MCP MỚI (sau mốc
bấm), xong quay về trang chính. Tắt cổng (cho test cũ): `ONBOARD=0`.
"""
import os
import time

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse

import kho
import oauth
import trang_oauth as t

H = {"Cache-Control": "no-store"}


def bat() -> bool:
    return os.environ.get("ONBOARD", "1") != "0"


def can_onboard(khoa: str) -> bool:
    return bat() and not kho.doc_ob(khoa).get("xong")


# ---------------------------------------------------------------- công cụ AI

def _url(duong: str) -> str:
    return oauth.goc() + duong


# Mỗi công cụ: các màn hướng dẫn (mỗi màn một việc); màn CUỐI là màn chờ máy chủ xác nhận.
# `{mcp}` = địa chỉ cho app trò chuyện (ChatGPT/Claude), `{soan}` = địa chỉ cho công cụ dòng lệnh.
CONG_CU = {
    "chatgpt": {
        "ten": "ChatGPT", "mo": "chatgpt.com, app ChatGPT", "vai": ("hv", "gv"),
        "buoc": [
            ("Mở cài đặt ứng dụng", "Trên máy tính, mở <b>chatgpt.com</b> → bấm tên bạn (góc dưới trái) → <b>Cài đặt</b> → "
             "<b>Ứng dụng</b> (Settings → Apps). Không thấy nút <b>Tạo</b> thì bật <b>Developer mode</b> ở mục <b>Nâng cao</b>."),
            ("Tạo ứng dụng AiiRob", "Bấm <b>Tạo</b> (Create). Tên: <b>AiiRob</b>. Ô địa chỉ máy chủ (MCP Server URL) dán:"
             "{chep:mcp}Xác thực chọn <b>OAuth</b>, tích ô «Tôi hiểu…» rồi bấm <b>Tạo</b>."),
            ("Đăng nhập AiiRob", "ChatGPT mở trang đăng nhập AiiRob: gõ <b>tên đăng nhập + mật khẩu</b> của bạn → <b>Tiếp tục</b>. "
             "Quay về ChatGPT, mở chat mới, gõ <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
    "claude": {
        "ten": "Claude", "mo": "claude.ai, app Claude", "vai": ("hv", "gv"),
        "buoc": [
            ("Mở Connectors", "Mở <b>claude.ai</b> → <b>Cài đặt</b> (Settings) → <b>Connectors</b> → "
             "bấm <b>Add custom connector</b>."),
            ("Thêm AiiRob", "Tên: <b>AiiRob</b>. Ô URL dán:{chep:mcp}Bấm <b>Add</b>."),
            ("Đăng nhập AiiRob", "Bấm <b>Connect</b> cạnh AiiRob → trang đăng nhập AiiRob hiện ra: gõ <b>tên đăng nhập + mật khẩu</b>. "
             "Rồi mở chat mới, gõ <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
    "claude_code": {
        "ten": "Claude Code", "mo": "dòng lệnh, cho giáo viên soạn bài", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào Claude Code", "Mở <b>Terminal</b>, dán lệnh này rồi Enter:"
             "{chep:claude mcp add --transport http aiirob {soan}}"),
            ("Đăng nhập AiiRob", "Gõ <b>claude</b> để mở Claude Code → gõ <b>/mcp</b> → chọn <b>aiirob</b> → <b>Authenticate</b>. "
             "Trình duyệt mở trang AiiRob: đăng nhập bằng tài khoản giáo viên. Xong gõ <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
    "codex": {
        "ten": "Codex", "mo": "OpenAI Codex CLI", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào Codex", "Mở <b>Terminal</b>, dán lệnh này rồi Enter:{chep:codex mcp add aiirob --url {soan}}"),
            ("Đăng nhập AiiRob", "Dán tiếp lệnh này:{chep:codex mcp login aiirob}Trình duyệt mở trang AiiRob: đăng nhập bằng "
             "tài khoản giáo viên. Rồi gõ <b>codex</b> và nói <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
    "openclaw": {
        "ten": "OpenClaw", "mo": "trợ lý OpenClaw (Open Claude)", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào OpenClaw", "Mở <b>Terminal</b> trên máy chạy OpenClaw, dán lệnh này rồi Enter:"
             "{chep:openclaw mcp add aiirob --url {soan} --transport streamable-http}"),
            ("Đăng nhập AiiRob", "Dán tiếp:{chep:openclaw mcp login aiirob}Đăng nhập bằng tài khoản giáo viên trên trang AiiRob. "
             "Khởi động lại OpenClaw rồi nhắn <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
    "khac": {
        "ten": "Công cụ khác", "mo": "trợ lý AI nào hỗ trợ MCP", "vai": ("gv",),
        "buoc": [
            ("Thêm máy chủ MCP", "Trong công cụ AI của bạn, thêm một máy chủ MCP kiểu <b>HTTP (Streamable HTTP)</b>, "
             "xác thực <b>OAuth</b>, địa chỉ:{chep:soan}"),
            ("Đăng nhập AiiRob", "Công cụ mở trang đăng nhập AiiRob: đăng nhập bằng tài khoản của bạn. "
             "Rồi nhắn <b>«AiiRob ơi, chào bạn»</b>."),
        ],
    },
}


def _dien(s: str) -> str:
    """{chep:…} → ô chép một chạm; {mcp}/{soan} → địa chỉ thật."""
    s = s.replace("{mcp}", _url("/mcp")).replace("{soan}", _url("/mcp-soan"))
    while "{chep:" in s:
        a = s.index("{chep:")
        b = s.index("}", a)
        gt = s[a + 6:b]
        gt = _url("/mcp") if gt == "mcp" else _url("/mcp-soan") if gt == "soan" else gt
        s = (s[:a] + f'<span class="chep-o"><code>{t._e(gt)}</code><button type="button" class="chep" '
             f'data-chep="{t._e(gt)}">Chép</button></span>' + s[b + 1:])
    return s


def ds_cong_cu(vai: str) -> list[str]:
    return [k for k, c in CONG_CU.items() if vai in c["vai"]]


def da_ket_noi(ob: dict) -> bool:
    kn = ob.get("ket_noi") or {}
    return bool(kn.get("ts")) and kn["ts"] >= ob.get("moc", 0)


# ---------------------------------------------------------------- khung màn

CSS_OB = """
.tien{display:flex;gap:6px;margin:0 0 14px}.tien i{flex:1;height:5px;border-radius:3px;background:var(--vien-o)}
.tien i.da{background:var(--chinh)}.so-buoc{color:var(--mo);font-size:13px;margin:0 0 4px}
.chep-o{display:flex;gap:8px;align-items:center;margin:12px 0;padding:8px 10px;border:1px solid var(--vien-o);border-radius:10px;
background:var(--o)}.chep-o code{flex:1;min-width:0;overflow-wrap:anywhere;font-size:13px}
.chep-o button{width:auto;min-height:36px;margin:0;padding:6px 12px;flex:none}
.chon-cc button{justify-content:flex-start;text-align:left}.chon-cc small{display:block;font-weight:400;opacity:.8}
.cho{display:flex;gap:10px;align-items:center;margin:16px 0 0;padding:10px 12px;border-radius:10px;background:var(--o)}
.cho .xoay{width:16px;height:16px;border:2px solid var(--vien-o);border-top-color:var(--chinh);border-radius:50%;
animation:xoay 1s linear infinite;flex:none}@keyframes xoay{to{transform:rotate(360deg)}}
.ok{padding:10px 12px;border-radius:10px;background:var(--o);margin:14px 0 0}
.lui{background:none;border:0;color:var(--mo);text-decoration:underline;min-height:36px;margin-top:6px}
.lui:hover{background:none;color:var(--chu)}
"""

JS_OB = """
document.querySelectorAll('button.chep').forEach(function(b){b.addEventListener('click',function(){
var v=b.dataset.chep;(navigator.clipboard?navigator.clipboard.writeText(v):Promise.reject()).then(function(){b.textContent='Đã chép ✓';
setTimeout(function(){b.textContent='Chép'},1800)}).catch(function(){var r=document.createRange();r.selectNodeContents(b.previousSibling);
var s=getSelection();s.removeAllRanges();s.addRange(r);});});});
(function(){var c=document.querySelector('[data-kiem]');if(!c)return;var u=c.dataset.kiem;
function hoi(){fetch(u,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json()}).then(function(d){
if(d.ok){location.reload();}else{setTimeout(hoi,3000);}}).catch(function(){setTimeout(hoi,5000);});}setTimeout(hoi,3000);})();
"""


def _man(duong: str, i: int, n: int, tieu_de: str, than: str, lui: str = "") -> str:
    """Một màn: thanh tiến trình, «Bước i/n», tiêu đề, nội dung (đã có đúng một nút chính)."""
    tien = "".join(f'<i class="{"da" if k < i else ""}"></i>' for k in range(n))
    nut_lui = (f'<form method="post" action="{duong}"><input type="hidden" name="buoc" value="{lui}">'
               '<button type="submit" class="lui">← Quay lại</button></form>') if lui else ""
    return t._khung(f'<style>{CSS_OB}</style><div class="tien" aria-hidden="true">{tien}</div>'
                    f'<p class="so-buoc">Bước {i}/{n}</p><h1>{tieu_de}</h1>{than}{nut_lui}'
                    '<p class="ghi">Cần trợ giúp? <a href="/huong-dan" target="_blank" rel="noopener">Hướng dẫn &amp; hỏi đáp</a>'
                    ' · Hotline 0707 678 469</p>'
                    f'<script>{JS_OB}</script>', chan=False, tab="Bắt đầu")


def _nut(duong: str, buoc: str, nhan: str, an: dict | None = None, phu: bool = False) -> str:
    them = "".join(f'<input type="hidden" name="{k}" value="{t._e(v)}">' for k, v in (an or {}).items())
    return (f'<form method="post" action="{duong}"><input type="hidden" name="buoc" value="{buoc}">{them}'
            f'<button type="submit"{" class=nut-phu" if phu else ""} data-cho="Đang xử lý…">{nhan}</button></form>')


def _cho(duong: str, loi_cho: str) -> str:
    return (f'<div class="cho" role="status" data-kiem="{duong}/kiem"><span class="xoay"></span>'
            f'<span>{loi_cho}</span></div>')


# ---------------------------------------------------------------- đoạn công cụ AI (chung cho học viên + giáo viên)

def _doan_ai(duong: str, vai: str, ob: dict, i: int, n: int, lui_dau: str = "") -> str | None:
    """Màn hiện tại của đoạn kết nối AI, hoặc None nếu đoạn này đã xong. `i` = số bước đã qua TRƯỚC đoạn này."""
    cc = ob.get("cong_cu")
    if not cc or cc not in CONG_CU or vai not in CONG_CU[cc]["vai"]:
        nut = "".join(
            f'<form method="post" action="{duong}" class="chon-cc"><input type="hidden" name="buoc" value="cong_cu">'
            f'<input type="hidden" name="cc" value="{k}"><button type="submit" class="nut-phu">'
            f'<span><b>{t._e(CONG_CU[k]["ten"])}</b><small>{t._e(CONG_CU[k]["mo"])}</small></span></button></form>'
            for k in ds_cong_cu(vai))
        ghi = ('<p class="ghi">Claude Code, Codex, OpenClaw dùng cho giáo viên soạn bài; học viên học trong ChatGPT hoặc Claude.</p>'
               if vai == "hv" else "")
        return _man(duong, i + 1, n, "Bạn dùng trợ lý AI nào?",
                    '<p class="phu">AiiRob dạy ngay trong trợ lý AI của bạn. Chọn cái bạn đang dùng.</p>' + nut + ghi, lui_dau)
    c = CONG_CU[cc]
    ck = min(int(ob.get("ck", 0)), len(c["buoc"]) - 1)
    ten, noi = c["buoc"][ck]
    i += ck + 2                      # màn chọn là i+1, các màn của công cụ tiếp theo
    lui = "ck_lui"
    if ck < len(c["buoc"]) - 1:
        return _man(duong, i, n, ten, f'<p class="phu">{t._e(c["ten"])}</p><p>{_dien(noi)}</p>'
                    + _nut(duong, "ck_tiep", "Xong, bước tiếp →"), lui)
    if not da_ket_noi(ob):
        return _man(duong, i, n, ten, f'<p class="phu">{t._e(c["ten"])}</p><p>{_dien(noi)}</p>'
                    + _cho(duong, "Đang chờ AiiRob nhận được tin đầu tiên từ " + t._e(c["ten"]) + "…")
                    + _nut(duong, "kiem", "Tôi đã làm xong — kiểm tra"), lui)
    return None


def _so_ai(ob: dict) -> int:
    """Số màn của đoạn AI: 1 màn chọn + số màn của công cụ (chưa chọn thì ước 3)."""
    c = CONG_CU.get(ob.get("cong_cu") or "")
    return 1 + (len(c["buoc"]) if c else 3)


def _xu_ly_ai(f, ob: dict, khoa: str, vai: str) -> str | None:
    """POST của đoạn AI. → lời lỗi (nếu có)."""
    buoc = str(f.get("buoc", ""))
    if buoc == "cong_cu":
        cc = str(f.get("cc", ""))
        if cc not in CONG_CU or vai not in CONG_CU[cc]["vai"]:
            return "Công cụ này chưa dùng được cho tài khoản của bạn."
        kho.sua_ob(khoa, cong_cu=cc, ck=0)
    elif buoc == "ck_tiep":
        kho.sua_ob(khoa, ck=int(ob.get("ck", 0)) + 1)
    elif buoc == "ck_lui":
        ck = int(ob.get("ck", 0))
        kho.sua_ob(khoa, ck=ck - 1) if ck > 0 else kho.sua_ob(khoa, cong_cu=None, ck=None)
    return None


def _kiem_json(ob: dict, xong_khac: bool = False) -> JSONResponse:
    kn = ob.get("ket_noi") or {}
    return JSONResponse({"ok": da_ket_noi(ob) or xong_khac, "client": kn.get("client", "")}, headers=H)


def _lai(req: Request, khoa: str) -> None:
    """`?lai=1`: kết nối lại / đổi công cụ — bỏ công cụ cũ, đặt mốc: chỉ lượt MCP SAU mốc này mới tính."""
    if req.query_params.get("lai"):
        kho.sua_ob(khoa, cong_cu=None, ck=None, lai=True, moc=int(time.time()))


def _xong_lai(duong: str, ve: str, ob: dict) -> str:
    kn = ob.get("ket_noi") or {}
    return _man(duong, 1, 1, "Đã kết nối lại ✓",
                f'<div class="ok" role="status">AiiRob vừa nhận tin từ <b>{t._e(kn.get("client") or "trợ lý AI")}</b>.</div>'
                + _nut(duong, "het_lai", "Về trang chính"))


# ---------------------------------------------------------------- HỌC VIÊN / CHA MẸ

D_HV = "/chon-khoa/bat-dau"


def _con(chu: str) -> dict | None:
    for h in kho.ds_ho_so(chu):
        if h["id"] != chu:
            return h
    return None


def _man_hv(ai: dict, loi: str = "") -> str | None:
    import mcp_hoc
    chu = ai["chu"]
    khoa = f"hv:{chu}"
    ob = kho.doc_ob(khoa)
    if ob.get("lai"):
        return _doan_ai(D_HV, "hv", ob, 0, _so_ai(ob)) or _xong_lai(D_HV, "/chon-khoa", ob)
    la_con = ob.get("ai_hoc") == "con"
    n = 1 + _so_ai(ob) + (2 if la_con else 1) + 1
    bao = t._bao(loi)
    # 1. Ai học
    if ob.get("ai_hoc") not in ("minh", "con"):
        return _man(D_HV, 1, n, f"Chào {t._e(ai['ten'])}! Ai sẽ học?",
                    bao + '<p class="phu">AiiRob là gia sư AI. Chọn một để bắt đầu.</p>'
                    + _nut(D_HV, "ai_hoc", "🎒 Tôi tự học", {"v": "minh"})
                    + _nut(D_HV, "ai_hoc", "👨‍👩‍👧 Tôi là cha mẹ — cho con học", {"v": "con"}, phu=True))
    # 2. Công cụ AI + kết nối (máy chủ xác nhận)
    man = _doan_ai(D_HV, "hv", ob, 1, n, lui_dau="ai_hoc_lui")
    if man:
        return man.replace("<h1>", bao + "<h1>", 1) if bao else man
    i = 1 + _so_ai(ob) + 1
    kn = ob.get("ket_noi") or {}
    da_noi = f'<div class="ok" role="status">✓ Đã kết nối qua <b>{t._e(kn.get("client") or "trợ lý AI")}</b>.</div>'
    # 3. (cha mẹ) thêm bé
    con = _con(chu) if la_con else None
    if la_con and not con:
        return _man(D_HV, i, n, "Thêm bé đầu tiên", da_noi + bao
                    + f'<form method="post" action="{D_HV}"><input type="hidden" name="buoc" value="them_con">'
                    '<label for="ten">Tên bé</label><input id="ten" class="o" name="ten" required maxlength="60" '
                    'placeholder="VD: Bé Na"><button type="submit" data-cho="Đang thêm…">Thêm bé</button></form>'
                    '<p class="ghi">Nhà có nhiều bé? Thêm bé khác sau, ở trang Chọn giáo trình.</p>')
    if la_con:
        i += 1
    # 4. chọn khoá (cho mình hoặc cho bé)
    hv = con["id"] if con else chu
    if not kho.doc_khoa_chon(hv):
        ds = mcp_hoc.ds_bai(hv)
        cho_ai = f"cho {t._e(con['ten'])}" if con else ""
        if not ds:
            return _man(D_HV, i, n, f"Chọn khoá học {cho_ai}".strip(), bao
                        + '<p class="phu">Tài khoản chưa được cấp khoá nào. Hỏi người phụ trách lớp; có khoá rồi quay lại đây.</p>'
                        + _nut(D_HV, "bo_khoa", "Để sau, vào trang chính"))
        nut = "".join(_nut(D_HV, "chon", t._e(d["ten"]), {"ma": d["ma"]}, phu=k > 0) for k, d in enumerate(ds[:8]))
        return _man(D_HV, i, n, f"Chọn khoá học {cho_ai}".strip(), (da_noi if not la_con else "") + bao
                    + '<p class="phu">Chọn một khoá. Đổi khoá lúc nào cũng được.</p>' + nut)
    # 5. xong
    sp = kho.doc_sp(kho.doc_khoa_chon(hv)) or {}
    ten_ai = CONG_CU.get(ob.get("cong_cu") or "", {}).get("ten", "trợ lý AI")
    loi_noi = f"«AiiRob ơi, hôm nay {con['ten']} học»" if con else "«AiiRob ơi, học tiếp»"
    return _man(D_HV, n, n, "Xong! Bắt đầu học thôi 🎉",
                f'<div class="ok" role="status">Khoá: <b>{t._e(sp.get("ten") or sp.get("ma") or "")}</b></div>'
                f'<p>Mở <b>{t._e(ten_ai)}</b>, chat mới, gõ <b>{t._e(loi_noi)}</b>.</p>'
                + _nut(D_HV, "xong", "Vào trang của tôi"))


async def hoc_vien(req: Request):
    import mcp_hoc
    import trang_chon_khoa as tck
    ai = tck._nguoi_hv(req)
    if not ai:
        return RedirectResponse("/chon-khoa", 303)
    khoa = f"hv:{ai['chu']}"
    if req.method == "GET":
        _lai(req, khoa)
        if not kho.doc_ob(khoa).get("lai") and not can_onboard(khoa):
            return RedirectResponse("/chon-khoa", 303)
        return HTMLResponse(_man_hv(ai), headers=H)
    f = await req.form()
    ob = kho.doc_ob(khoa)
    buoc = str(f.get("buoc", ""))
    loi = _xu_ly_ai(f, ob, khoa, "hv")
    if buoc == "ai_hoc" and str(f.get("v")) in ("minh", "con"):
        kho.sua_ob(khoa, ai_hoc=str(f.get("v")))
    elif buoc == "ai_hoc_lui":
        kho.sua_ob(khoa, ai_hoc=None)
    elif buoc == "them_con":
        try:
            kho.chon_ho_so(ai["chu"], kho.them_ho_so(ai["chu"], str(f.get("ten", "")))["id"])
        except ValueError as e:
            loi = str(e)
    elif buoc == "chon":
        con = _con(ai["chu"]) if ob.get("ai_hoc") == "con" else None
        d, _doi, bao = mcp_hoc.chon_khoa(con["id"] if con else ai["chu"], str(f.get("ma", "")))
        if not d:
            loi = bao
    elif buoc == "het_lai":
        kho.sua_ob(khoa, lai=None)
        return RedirectResponse("/chon-khoa", 303)
    elif buoc in ("xong", "bo_khoa"):
        # «xong» chỉ nhận khi mọi bước đo được đã qua — không tin form
        con = _con(ai["chu"]) if ob.get("ai_hoc") == "con" else None
        hv = con["id"] if con else ai["chu"]
        du = da_ket_noi(ob) and (ob.get("ai_hoc") != "con" or con) and (
            kho.doc_khoa_chon(hv) or (buoc == "bo_khoa" and not mcp_hoc.ds_bai(hv)))
        if du:
            kho.sua_ob(khoa, xong=kho.bay_gio())
            return RedirectResponse("/chon-khoa", 303)
        loi = "Còn bước chưa xong."
    if loi:
        return HTMLResponse(_man_hv(ai, loi), 400, headers=H)
    return RedirectResponse(D_HV, 303)


async def hoc_vien_kiem(req: Request):
    import trang_chon_khoa as tck
    ai = tck._nguoi_hv(req)
    if not ai:
        return JSONResponse({"ok": False}, 401, headers=H)
    return _kiem_json(kho.doc_ob(f"hv:{ai['chu']}"))


# ---------------------------------------------------------------- GIÁO VIÊN

D_GV = "/giao-vien/bat-dau"


def _khoa_cua_gv(gv: dict) -> dict | None:
    for sp in kho.ds_san_pham():
        if sp.get("tac_gia") == gv.get("id"):
            return sp
    return None


def _soan_duoc(gv: dict) -> bool:
    return any(kho.gv_co_quyen(gv, q) for q in ("soan", "sua_tat_ca"))


def _man_gv(gv: dict, loi: str = "") -> str:
    khoa = f"gv:{gv['id']}"
    ob = kho.doc_ob(khoa)
    if ob.get("lai"):
        return _doan_ai(D_GV, "gv", ob, 0, _so_ai(ob)) or _xong_lai(D_GV, "/giao-vien", ob)
    soan = _soan_duoc(gv)
    n = _so_ai(ob) + (1 if soan else 0) + 1
    bao = t._bao(loi)
    man = _doan_ai(D_GV, "gv", ob, 0, n)
    if man:
        return man.replace("<h1>", bao + "<h1>", 1) if bao else man
    i = _so_ai(ob) + 1
    kn = ob.get("ket_noi") or {}
    ten_ai = CONG_CU.get(ob.get("cong_cu") or "", {}).get("ten", "trợ lý AI")
    if soan and not _khoa_cua_gv(gv):
        return _man(D_GV, i, n, "Tạo khoá học nháp đầu tiên",
                    f'<div class="ok" role="status">✓ Đã kết nối qua <b>{t._e(kn.get("client") or ten_ai)}</b>.</div>' + bao
                    + f'<p>Trong <b>{t._e(ten_ai)}</b>, gõ:</p>'
                    + _dien("{chep:AiiRob ơi, tạo cho tôi một khoá học nháp tên «Khoá thử của tôi», 3 ngày, chủ đề chào hỏi tiếng Anh}")
                    + '<p class="phu">AiiRob soạn và lưu thành bản NHÁP (học viên chưa thấy). Có khoá nháp là màn này tự qua.</p>'
                    + _cho(D_GV, "Đang chờ khoá nháp đầu tiên của bạn…")
                    + _nut(D_GV, "kiem", "Tôi đã tạo — kiểm tra"))
    sp = _khoa_cua_gv(gv)
    return _man(D_GV, n, n, "Xong! Chào mừng thầy cô 🎉",
                (f'<div class="ok" role="status">Khoá nháp: <b>{t._e(sp.get("ten") or sp["ma"])}</b></div>' if sp else "")
                + f'<p>Tiếp theo: nhờ AiiRob trong <b>{t._e(ten_ai)}</b> soát từng ngày học, rồi bấm Xuất bản (hoặc gửi duyệt). '
                  'Trang giáo viên cho xem lớp và tiến độ học viên.</p>'
                + _nut(D_GV, "xong", "Vào trang giáo viên"))


async def giao_vien(req: Request):
    import server
    gv = server._gv_tu_cookie(req)
    if not gv:
        return RedirectResponse("/giao-vien", 303)
    khoa = f"gv:{gv['id']}"
    if req.method == "GET":
        _lai(req, khoa)
        if not kho.doc_ob(khoa).get("lai") and not can_onboard(khoa):
            return RedirectResponse("/giao-vien", 303)
        return HTMLResponse(_man_gv(gv), headers=H)
    f = await req.form()
    ob = kho.doc_ob(khoa)
    buoc = str(f.get("buoc", ""))
    loi = _xu_ly_ai(f, ob, khoa, "gv")
    if buoc == "het_lai":
        kho.sua_ob(khoa, lai=None)
        return RedirectResponse("/giao-vien", 303)
    if buoc == "xong":
        if da_ket_noi(ob) and (not _soan_duoc(gv) or _khoa_cua_gv(gv)):
            kho.sua_ob(khoa, xong=kho.bay_gio())
            return RedirectResponse("/giao-vien", 303)
        loi = "Còn bước chưa xong."
    if loi:
        return HTMLResponse(_man_gv(gv, loi), 400, headers=H)
    return RedirectResponse(D_GV, 303)


async def giao_vien_kiem(req: Request):
    import server
    gv = server._gv_tu_cookie(req)
    if not gv:
        return JSONResponse({"ok": False}, 401, headers=H)
    ob = kho.doc_ob(f"gv:{gv['id']}")
    # màn khoá nháp cũng chờ qua cùng đường hỏi: đã kết nối mà có khoá nháp thì báo ok
    return _kiem_json(ob, xong_khac=da_ket_noi(ob) and bool(_khoa_cua_gv(gv)) and not ob.get("lai"))


# ---------------------------------------------------------------- QUẢN TRỊ

D_AD = "/admin/bat-dau"


def _co_tk(vai: str) -> dict | None:
    return next((d for d in kho.ds_tk() if d.get("vai") == vai), None)


def _form_tk(vai: str, nhan: str) -> str:
    return (f'<form method="post" action="{D_AD}"><input type="hidden" name="buoc" value="tao_tk">'
            f'<input type="hidden" name="vai" value="{vai}">'
            '<label for="ten">Họ tên</label><input id="ten" class="o" name="ten" required maxlength="60">'
            '<label for="ten_dn">Tên đăng nhập</label><input id="ten_dn" class="o" name="ten_dn" required maxlength="32" '
            'autocapitalize="none" spellcheck="false" placeholder="chữ thường không dấu, VD: co.lan">'
            '<label for="mk">Mật khẩu (ít nhất 6 ký tự)</label><input id="mk" class="o" name="mat_khau" required minlength="6" '
            'autocomplete="new-password">'
            f'<button type="submit" data-cho="Đang tạo…">{nhan}</button></form>')


def _man_ad(loi: str = "", vua_tao: str = "") -> str:
    n, bao = 3, t._bao(loi)
    if vua_tao:
        bao += f'<div class="ok" role="status">✓ Đã tạo <b>{t._e(vua_tao)}</b>. Gửi tên đăng nhập + mật khẩu cho người đó.</div>'
    if not _co_tk("giao_vien"):
        return _man(D_AD, 1, n, "Tạo tài khoản giáo viên đầu tiên", bao
                    + '<p class="phu">Giáo viên đăng nhập bằng tài khoản này để soạn khoá qua AI và xem lớp.</p>'
                    + _form_tk("giao_vien", "Tạo tài khoản giáo viên"))
    if not _co_tk("hoc_vien"):
        return _man(D_AD, 2, n, "Tạo tài khoản học viên đầu tiên", bao
                    + '<p class="phu">Học viên hoặc cha mẹ (một tài khoản cho cả nhà, mỗi bé một hồ sơ).</p>'
                    + _form_tk("hoc_vien", "Tạo tài khoản học viên"))
    links = "".join(f'<p><b>{nhan}</b>{_dien("{chep:" + oauth.goc() + duong + "}")}</p>'
                    for nhan, duong in (("Học viên / cha mẹ đăng nhập:", "/chon-khoa"), ("Giáo viên đăng nhập:", "/giao-vien"),
                                        ("Hướng dẫn 4 vai:", "/huong-dan")))
    return _man(D_AD, 3, n, "Gửi đường vào cho mọi người", bao
                + '<p class="phu">Lần đầu đăng nhập, mỗi người tự được dẫn từng bước: chọn trợ lý AI, kết nối, chọn khoá.</p>'
                + links + _nut(D_AD, "xong", "Vào trang quản trị"))


async def quan_tri(req: Request):
    import server
    if not server.admin_mo(req.cookies.get(server.COOKIE_ADMIN)):
        return RedirectResponse("/admin", 303)
    if req.method == "GET":
        if not can_onboard("admin"):
            return RedirectResponse("/admin", 303)
        return HTMLResponse(_man_ad(), headers=H)
    f = await req.form()
    buoc = str(f.get("buoc", ""))
    if buoc == "tao_tk":
        vai = str(f.get("vai", ""))
        try:
            d = kho.tao_tk(str(f.get("ten_dn", "")), str(f.get("mat_khau", "")), vai, str(f.get("ten", "")).strip())
        except ValueError as e:
            return HTMLResponse(_man_ad(str(e)), 400, headers=H)
        return HTMLResponse(_man_ad(vua_tao=d["ten_dang_nhap"]), headers=H)
    if buoc == "xong":
        if _co_tk("giao_vien") and _co_tk("hoc_vien"):
            kho.sua_ob("admin", xong=kho.bay_gio())
            return RedirectResponse("/admin", 303)
        return HTMLResponse(_man_ad("Còn bước chưa xong."), 400, headers=H)
    return RedirectResponse(D_AD, 303)
