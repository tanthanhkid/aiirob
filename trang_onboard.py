"""Onboard BẮT BUỘC cho mọi vai (Thanh 17/10 22:2x): lần đầu vào web là đi qua một chuỗi màn, mỗi màn
đúng MỘT bước, xong bước mới mở bước sau; xong hết mới vào trang chính. Tự dùng được, không cần ai chỉ.

    học viên  /chon-khoa/bat-dau   công cụ AI → từng bước nối → máy chủ xác nhận → chọn khoá → xong
    phụ huynh /phu-huynh/bat-dau   công cụ AI (máy con dùng) → nối → xác nhận → thêm các con → chọn khoá TỪNG con → xong
    giáo viên /giao-vien/bat-dau   công cụ AI → từng bước nối → máy chủ xác nhận → khoá nháp đầu tiên → xong
    quản trị  /admin/bat-dau       tài khoản giáo viên đầu tiên → học viên hoặc phụ huynh đầu tiên → gửi 3 đường vào → xong

Bước «đã kết nối» KHÔNG cho người dùng tự tích: chỉ qua khi `kho.ghi_ket_noi` đã ghi — tức máy chủ đã nhận
một lượt MCP mang token hợp lệ của chính người đó (server.McpApp). Các bước khác cũng đo trên dữ liệu thật
(đã có khoá chọn, đã có các con, đã có khoá nháp do mình là tác giả…). Màn chờ tự hỏi `…/bat-dau/kiem`
mỗi 3 giây, thấy xong là tự sang màn sau.

Kết nối lại / đổi công cụ: `…/bat-dau?lai=1` — chạy lại riêng đoạn công cụ AI, đòi một lượt MCP MỚI (sau mốc
bấm), xong quay về trang chính. Tắt cổng (cho test cũ): `ONBOARD=0`.
"""
import os
import time

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse

import giao_dien as gd
import icon_hang as ih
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
        "ten": "ChatGPT", "mo": "chatgpt.com hoặc app ChatGPT", "vai": ("hv", "gv"),
        "buoc": [
            ("Mở cài đặt ứng dụng", "Trên máy tính, mở <b>chatgpt.com</b> → bấm tên bạn (góc dưới trái) → <b>Cài đặt</b> → "
             "<b>Ứng dụng</b> (Settings → Apps). Không thấy nút <b>Tạo</b> thì bật <b>Developer mode</b> ở mục <b>Nâng cao</b>."),
            ("Tạo ứng dụng AiiRob", "Bấm <b>Tạo</b> (Create). Tên: <b>AiiRob</b>. Ô địa chỉ máy chủ (MCP Server URL) dán:"
             "{chep:mcp}Xác thực chọn <b>OAuth</b>, tích ô «Tôi hiểu…» rồi bấm <b>Tạo</b>."),
            ("Đăng nhập AiiRob", "ChatGPT mở trang đăng nhập AiiRob: gõ <b>tên đăng nhập + mật khẩu</b> của bạn → <b>Tiếp tục</b>. "
             "Quay về ChatGPT, mở chat mới, bấm <b>+</b> → chọn <b>AiiRob</b>, rồi dán câu này:{chao}"),
        ],
    },
    "claude": {
        "ten": "Claude", "mo": "claude.ai hoặc app Claude", "vai": ("hv", "gv"),
        "buoc": [
            ("Mở Connectors", "Mở <b>claude.ai</b> → <b>Cài đặt</b> (Settings) → <b>Connectors</b> → "
             "bấm <b>Add custom connector</b>."),
            ("Thêm AiiRob", "Tên: <b>AiiRob</b>. Ô URL dán:{chep:mcp}Bấm <b>Add</b>."),
            ("Đăng nhập AiiRob", "Bấm <b>Connect</b> cạnh AiiRob → trang đăng nhập AiiRob hiện ra: gõ <b>tên đăng nhập + mật khẩu</b>. "
             "Rồi mở chat mới và dán câu này:{chao}"),
        ],
    },
    "claude_code": {
        "ten": "Claude Code", "mo": "trong Terminal — hợp soạn khoá dài", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào Claude Code", "Mở <b>Terminal</b>, dán lệnh này rồi Enter:"
             "{chep:claude mcp add --transport http aiirob {soan}}"),
            ("Đăng nhập AiiRob", "Gõ <b>claude</b> để mở Claude Code → gõ <b>/mcp</b> → chọn <b>aiirob</b> → <b>Authenticate</b>. "
             "Trình duyệt mở trang AiiRob: đăng nhập bằng tài khoản giáo viên. Xong dán câu này vào Claude Code:{chao}"),
        ],
    },
    "codex": {
        "ten": "Codex", "mo": "Codex của OpenAI, trong Terminal", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào Codex", "Mở <b>Terminal</b>, dán lệnh này rồi Enter:{chep:codex mcp add aiirob --url {soan}}"),
            ("Đăng nhập AiiRob", "Dán tiếp lệnh này:{chep:codex mcp login aiirob}Trình duyệt mở trang AiiRob: đăng nhập bằng "
             "tài khoản giáo viên. Rồi gõ <b>codex</b> và dán câu này:{chao}"),
        ],
    },
    "openclaw": {
        "ten": "OpenClaw", "mo": "trợ lý OpenClaw trên máy bạn", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào OpenClaw", "Mở <b>Terminal</b> trên máy chạy OpenClaw, dán lệnh này rồi Enter:"
             "{chep:openclaw mcp add aiirob --url {soan} --transport streamable-http}"),
            ("Đăng nhập AiiRob", "Dán tiếp:{chep:openclaw mcp login aiirob}Đăng nhập bằng tài khoản giáo viên trên trang AiiRob. "
             "Khởi động lại OpenClaw rồi nhắn câu này:{chao}"),
        ],
    },
    "khac": {
        "ten": "Công cụ khác", "mo": "trợ lý AI khác có mục thêm máy chủ", "vai": ("gv",),
        "buoc": [
            ("Thêm AiiRob vào công cụ", "Trong công cụ AI của bạn, thêm một máy chủ kết nối (thường gọi là MCP server) kiểu <b>HTTP (Streamable HTTP)</b>, "
             "xác thực <b>OAuth</b>, địa chỉ:{chep:soan}"),
            ("Đăng nhập AiiRob", "Công cụ mở trang đăng nhập AiiRob: đăng nhập bằng tài khoản của bạn. "
             "Rồi nhắn câu này:{chao}"),
        ],
    },
}


# Câu đầu tiên dán vào từng công cụ (tiêu chí L15 — chép một chạm, đủ ngữ cảnh, viết riêng theo công cụ): vừa chào,
# vừa nhờ AI tự kiểm kết nối, nên máy chủ nhận được lượt gọi đầu tiên và màn chờ tự qua.
CAU_CHAO = {
    "chatgpt": "Dùng AiiRob giúp mình: chào AiiRob, kiểm tra xem mình đã kết nối được chưa và cho mình biết mình đang học khoá nào.",
    "claude": "Dùng công cụ AiiRob giúp mình: chào AiiRob, kiểm tra xem mình đã kết nối được chưa và cho mình biết mình đang học khoá nào.",
    "claude_code": "Dùng công cụ aiirob: cho mình biết mình là ai trên AiiRob, có những quyền soạn bài nào, và đang có khoá học nào.",
    "codex": "Dùng công cụ aiirob: cho mình biết mình là ai trên AiiRob, có những quyền soạn bài nào, và đang có khoá học nào.",
    "openclaw": "Dùng công cụ aiirob: cho mình biết mình là ai trên AiiRob, có những quyền soạn bài nào, và đang có khoá học nào.",
    "khac": "Dùng công cụ AiiRob: chào AiiRob, cho mình biết mình là ai và đã kết nối được chưa.",
}


def _dien(s: str, cc: str = "") -> str:
    """{chep:…} → ô chép một chạm; {mcp}/{soan} → địa chỉ thật; {chao} → câu chào riêng của công cụ `cc`."""
    s = s.replace("{mcp}", _url("/mcp")).replace("{soan}", _url("/mcp-soan"))
    for chu, ma in (("<b>Terminal</b>", "terminal"), ("<b>chatgpt.com</b>", "chatgpt"), ("<b>claude.ai</b>", "claude"),
                    ("<b>claude</b>", "claude_code"), ("<b>codex</b>", "codex")):
        s = s.replace(chu, f'<span class="ic-chu" data-ma="{ma}">{ih.icon(ma, 18, o=False)}{chu}</span>')
    if "{chao}" in s:
        s = s.replace("{chao}", gd.chep(CAU_CHAO.get(cc, CAU_CHAO["khac"]), "câu dán vào " + CONG_CU.get(cc, {}).get("ten", "AI"), True))
    while "{chep:" in s:
        a = s.index("{chep:")
        b = s.index("}", a)
        gt = s[a + 6:b]
        gt = _url("/mcp") if gt == "mcp" else _url("/mcp-soan") if gt == "soan" else gt
        nhan = "địa chỉ máy chủ" if gt.startswith("http") else "lệnh Terminal" if " mcp " in gt else "câu nói cho AI"
        s = s[:a] + gd.chep(gt, nhan, nhan == "câu nói cho AI") + s[b + 1:]
    return s


def ds_cong_cu(vai: str) -> list[str]:
    return [k for k, c in CONG_CU.items() if vai in c["vai"]]


def da_ket_noi(ob: dict) -> bool:
    kn = ob.get("ket_noi") or {}
    return bool(kn.get("ts")) and kn["ts"] >= ob.get("moc", 0)


# ---------------------------------------------------------------- khung màn

CSS_OB = """
.so-buoc{margin:0 0 2px}
.cho{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:16px 0 0;padding:12px 14px;border-radius:14px;
background:var(--cho-nen);color:var(--chu);font-size:15px}
.giup{margin:18px 0 0;color:var(--mo);font-size:14px}
"""


def _man(duong: str, i: int, n: int, tieu_de: str, than: str, lui: str = "", chang: tuple | None = None,
         hinh: str = "", ai: str = "") -> str:
    """Một màn = một việc. `chang` = (tên các chặng, chặng đang làm) → checklist «Bắt đầu i/n» kiểu heyrico: chặng xong
    tick + gạch, chặng đang làm mở rộng chứa màn này, chặng sau vòng chấm. «Bước i/n» (chữ mono) đếm từng màn nhỏ.
    `hinh` = minh hoạ robot (chao/cho/xong/nghi), `ai` = pill trạng thái AI trên thanh đầu trang."""
    nut_lui = (f'<form method="post" action="{duong}"><input type="hidden" name="buoc" value="{lui}">'
               '<button type="submit" class="nut-chu">← Quay lại</button></form>') if lui else ""
    dau = (f'<div class="hinh-dau">{gd.robot(hinh, 76)}</div>' if hinh else "")
    trong = (dau + f'<p class="so-buoc so-may">Bước {i}/{n}</p><h1>{tieu_de}</h1>{than}{nut_lui}')
    khoi = gd.ds_buoc("Bắt đầu với AiiRob", chang[0], chang[1], trong) if chang else trong
    return t._khung(f'<style>{CSS_OB}</style>{khoi}'
                    '<p class="giup">Kẹt ở bước nào? <a href="/huong-dan" target="_blank" rel="noopener">Hướng dẫn &amp; hỏi đáp</a>'
                    ' · Hotline <a href="tel:0707678469">0707 678 469</a></p>', chan=False, tab="Bắt đầu", ai=ai)


def _nut(duong: str, buoc: str, nhan: str, an: dict | None = None, phu: bool = False) -> str:
    them = "".join(f'<input type="hidden" name="{k}" value="{t._e(v)}">' for k, v in (an or {}).items())
    return (f'<form method="post" action="{duong}"><input type="hidden" name="buoc" value="{buoc}">{them}'
            f'<button type="submit"{" class=nut-phu" if phu else ""} data-cho="Đang xử lý…">{nhan}</button></form>')


def _the(duong: str, buoc: str, an: dict, bieu: str, ten: str, mo: str = "", dang: bool = False) -> str:
    """Một lựa chọn dạng thẻ (không tô đặc — chọn không phải «nút chính»; đang chọn thì tô nhạt)."""
    them = "".join(f'<input type="hidden" name="{k}" value="{t._e(v)}">' for k, v in an.items())
    return (f'<form method="post" action="{duong}"><input type="hidden" name="buoc" value="{buoc}">{them}'
            f'<button type="submit" class="chon{" dang" if dang else ""}" data-cho="Đang chọn…"><span class="bieu">{bieu}</span>'
            f'<span class="chu-c"><b>{ten}</b>{f"<small>{mo}</small>" if mo else ""}</span><span class="mui" aria-hidden="true">›</span>'
            '</button></form>')


def _cho(duong: str, loi_cho: str, ten_ai: str = "", cc: str = "") -> str:
    return (f'<div class="cho" role="status" data-kiem="{duong}/kiem">{gd.pill("cho", "đang chờ " + (ten_ai or "AI"), cc)}'
            f'<span>{loi_cho}</span></div>')


def _pill(ob: dict) -> str:
    return gd.pill_ket_noi(ob.get("ket_noi") if da_ket_noi(ob) else None)


BIEU = {k: ih.icon(k, 44) for k in ("chatgpt", "claude", "claude_code", "codex", "openclaw", "khac")}   # icon hãng thật


# ---------------------------------------------------------------- đoạn công cụ AI (chung cho học viên + giáo viên)

def _doan_ai(duong: str, vai: str, ob: dict, i: int, n: int, lui_dau: str = "", chang: tuple | None = None) -> str | None:
    """Màn hiện tại của đoạn kết nối AI, hoặc None nếu đoạn này đã xong. `i` = số bước đã qua TRƯỚC đoạn này."""
    cc = ob.get("cong_cu")
    if not cc or cc not in CONG_CU or vai not in CONG_CU[cc]["vai"]:
        nut = "".join(_the(duong, "cong_cu", {"cc": k}, BIEU[k], t._e(CONG_CU[k]["ten"]), t._e(CONG_CU[k]["mo"]))
                      for k in ds_cong_cu(vai))
        ghi = ('<p class="ghi">Dùng Claude Code hay Codex? Đó là công cụ soạn bài của giáo viên — học viên chọn ChatGPT hoặc Claude.</p>'
               if vai == "hv" else "")
        return _man(duong, i + 1, n, "Bạn dùng trợ lý AI nào?",
                    '<p class="phu">AiiRob dạy ngay trong trợ lý AI bạn đang dùng — không cài thêm app.</p>' + nut + ghi,
                    lui_dau, chang, "nghi", _pill(ob))
    c = CONG_CU[cc]
    ck = min(int(ob.get("ck", 0)), len(c["buoc"]) - 1)
    ten, noi = c["buoc"][ck]
    i += ck + 2                      # màn chọn là i+1, các màn của công cụ tiếp theo
    lui = "ck_lui"
    nhan_cc = f'<p class="phu" style="margin-bottom:12px">{gd.pill("ai", c["ten"], cc)}</p>'
    if ck < len(c["buoc"]) - 1:
        return _man(duong, i, n, ten, nhan_cc + f'<p>{_dien(noi, cc)}</p>'
                    + _nut(duong, "ck_tiep", "Xong, bước tiếp →"), lui, chang, "", _pill(ob))
    if not da_ket_noi(ob):
        return _man(duong, i, n, ten, nhan_cc + f'<p>{_dien(noi, cc)}</p>'
                    + _cho(duong, "Màn này tự qua khi AiiRob nhận được câu đầu tiên của bạn.", c["ten"], cc)
                    + _nut(duong, "kiem", "Tôi đã làm xong — kiểm tra"), lui, chang, "cho", _pill(ob))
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
    return _man(duong, 1, 1, "Đã kết nối lại",
                f'<div class="ok" role="status"><span>AiiRob vừa nhận câu của bạn từ <b>{t._e(kn.get("client") or "trợ lý AI")}</b>'
                f' lúc <span class="so-may">{t._e(str(kn.get("luc") or "")[11:16])}</span>.</span></div>'
                + _nut(duong, "het_lai", "Về trang chính"), hinh="xong", ai=_pill(ob))


# ---------------------------------------------------------------- HỌC VIÊN

D_HV = "/chon-khoa/bat-dau"


def _man_hv(ai: dict, loi: str = "") -> str | None:
    """Học viên (Thanh 18/10): kết nối AI → máy chủ xác nhận → chọn khoá → xong. Bỏ màn «Ai sẽ học?» — loại tài khoản
    (học viên / phụ huynh) đã biết từ lúc quản trị tạo."""
    import mcp_hoc
    chu = ai["chu"]
    khoa = f"hv:{chu}"
    ob = kho.doc_ob(khoa)
    if ob.get("lai"):
        return _doan_ai(D_HV, "hv", ob, 0, _so_ai(ob)) or _xong_lai(D_HV, "/chon-khoa", ob)
    n = _so_ai(ob) + 1 + 1
    ten_chang = ["Kết nối trợ lý AI", "Chọn khoá học", "Bắt đầu học"]
    bao = t._bao(loi)
    pill = _pill(ob)
    man = _doan_ai(D_HV, "hv", ob, 0, n, chang=(ten_chang, 0))
    if man:
        return man.replace("<h1>", bao + "<h1>", 1) if bao else man
    i = _so_ai(ob) + 1
    kn = ob.get("ket_noi") or {}
    da_noi = (f'<div class="ok" role="status"><span>Đã kết nối qua <b>{t._e(kn.get("client") or "trợ lý AI")}</b>'
              ' — AiiRob đã nhận câu đầu tiên của bạn.</span></div>')
    if not kho.doc_khoa_chon(chu):
        ds = mcp_hoc.ds_bai(chu)
        if not ds:
            return _man(D_HV, i, n, "Chọn khoá học", bao
                        + gd.trong("Chưa có khoá nào", "Tài khoản chưa được cấp khoá. Nhắn người phụ trách lớp — có khoá rồi "
                                   "quay lại đây chọn.")
                        + _nut(D_HV, "bo_khoa", "Để sau, vào trang của tôi"), chang=(ten_chang, 1), ai=pill)
        nut = "".join(_the(D_HV, "chon", {"ma": d["ma"]}, t._e(d["ten"][:1].upper()), t._e(d["ten"]),
                           t._e(_mo_khoa(d))) for d in ds[:8])
        return _man(D_HV, i, n, "Chọn khoá học", da_noi + bao
                    + '<p class="phu" style="margin-top:14px">Chọn một khoá. Đổi khoá lúc nào cũng được.</p>' + nut,
                    chang=(ten_chang, 1), ai=pill)
    sp = kho.doc_sp(kho.doc_khoa_chon(chu)) or {}
    ten_ai = CONG_CU.get(ob.get("cong_cu") or "", {}).get("ten", "trợ lý AI")
    ten_khoa = sp.get("ten") or sp.get("ma") or ""
    cau = f"Dùng AiiRob: mình học tiếp khoá «{ten_khoa}». Cho mình biết hôm nay là ngày mấy rồi bắt đầu bài của ngày đó."
    return _man(D_HV, n, n, "Xong! Bắt đầu học thôi",
                f'<div class="ok" role="status"><span>Khoá: <b>{t._e(ten_khoa)}</b></span></div>'
                f'<p style="margin-top:14px">Mở <b>{t._e(ten_ai)}</b>, chat mới, dán câu này:</p>'
                + gd.chep(cau, "câu dán vào " + ten_ai, True)
                + _nut(D_HV, "xong", "Vào trang của tôi"), chang=(ten_chang, len(ten_chang) - 1), hinh="xong", ai=pill)


# ---------------------------------------------------------------- PHỤ HUYNH

D_PH = "/phu-huynh/bat-dau"


def _con_chua_khoa(chu: str) -> tuple[dict | None, list[dict]]:
    """(bé đầu tiên chưa chọn khoá mà có khoá để chọn, các con)."""
    import mcp_hoc
    con = kho.ds_ho_so(chu)
    for c in con:
        if not kho.doc_khoa_chon(c["id"]) and mcp_hoc.ds_bai(c["id"]):
            return c, con
    return None, con


def _man_ph(ai: dict, loi: str = "") -> str:
    """Phụ huynh (Thanh 18/10): kết nối AI trên máy con dùng → máy chủ xác nhận → thêm các con (nhiều tên một lần)
    → chọn khoá cho TỪNG con (mỗi con một màn) → xong, mỗi con một câu mở buổi học."""
    import mcp_hoc
    import trang_phu_huynh as tph
    chu = ai["chu"]
    khoa = f"hv:{chu}"
    ob = kho.doc_ob(khoa)
    if ob.get("lai"):
        return _doan_ai(D_PH, "hv", ob, 0, _so_ai(ob)) or _xong_lai(D_PH, "/phu-huynh", ob)
    bao = t._bao(loi)
    pill = _pill(ob)
    ten_chang = ["Kết nối trợ lý AI", "Thêm các con", "Chọn khoá cho từng con", "Bắt đầu học"]
    c_chua, con = _con_chua_khoa(chu)
    so_con_khoa = max(len(con), 1)
    n = _so_ai(ob) + 1 + so_con_khoa + 1
    man = _doan_ai(D_PH, "hv", ob, 0, n, chang=(ten_chang, 0))
    if man:
        man = man.replace("Bạn dùng trợ lý AI nào?", "Con dùng trợ lý AI nào?", 1)
        return man.replace("<h1>", bao + "<h1>", 1) if bao else man
    i = _so_ai(ob) + 1
    kn = ob.get("ket_noi") or {}
    if not con:
        return _man(D_PH, i, n, "Thêm các con",
                    f'<div class="ok" role="status"><span>Đã kết nối qua <b>{t._e(kn.get("client") or "trợ lý AI")}</b>.'
                    '</span></div>' + bao
                    + f'<form method="post" action="{D_PH}"><input type="hidden" name="buoc" value="them_con">'
                    '<label for="ten">Tên các con — nhiều bé thì cách nhau dấu phẩy</label><input id="ten" class="o" name="ten" '
                    'required maxlength="200" placeholder="VD: Na, Bin"><button type="submit" data-cho="Đang thêm…">Thêm</button>'
                    '</form><p class="ghi">Mỗi con một hồ sơ, khoá và tiến độ riêng. Phụ huynh không cần hồ sơ học.</p>',
                    chang=(ten_chang, 1), hinh="chao", ai=pill)
    if c_chua:
        k = next(j for j, c in enumerate(con) if c["id"] == c_chua["id"])
        ds = mcp_hoc.ds_bai(c_chua["id"])
        nut = "".join(_the(D_PH, "chon", {"ma": d["ma"], "hv": c_chua["id"]}, t._e(d["ten"][:1].upper()), t._e(d["ten"]),
                           t._e(_mo_khoa(d))) for d in ds[:8])
        return _man(D_PH, i + 1 + k, n, f"Chọn khoá cho {t._e(c_chua['ten'])}", bao
                    + (f'<p class="phu">Con thứ {k + 1}/{len(con)}. ' if len(con) > 1 else '<p class="phu">')
                    + 'Đổi khoá lúc nào cũng được ở trang phụ huynh.</p>' + nut, chang=(ten_chang, 2), ai=pill)
    ten_ai = CONG_CU.get(ob.get("cong_cu") or "", {}).get("ten", "trợ lý AI")
    cau = ""
    for c in con:
        sp = kho.doc_sp(kho.doc_khoa_chon(c["id"]) or "") or {}
        if sp:
            cau += gd.chep(tph.cau_hoc(c["ten"], sp.get("ten") or sp["ma"]), f"câu học cho {c['ten']}", True)
    return _man(D_PH, n, n, "Xong! Các con bắt đầu học thôi",
                (f'<p style="margin-top:14px">Mở <b>{t._e(ten_ai)}</b> trên máy con dùng, chat mới, dán câu của bé học hôm nay:</p>'
                 + cau if cau else '<p class="phu">Chưa bé nào có khoá — nhắn AiiLab cấp khoá, rồi chọn ở trang phụ huynh.</p>')
                + _nut(D_PH, "xong", "Vào trang phụ huynh"), chang=(ten_chang, len(ten_chang) - 1), hinh="xong", ai=pill)


def _mo_khoa(d: dict) -> str:
    loai = {"kien_thuc": "kiến thức", "goi_prompt": "giáo trình theo ngày"}.get(d.get("kieu"), "luyện nói")
    so = f' · {d["so_ngay"]} ngày' if d.get("so_ngay") else ""
    return loai + so


async def hoc_vien(req: Request):
    import mcp_hoc
    import trang_chon_khoa as tck
    ai = tck._nguoi_hv(req)
    if not ai:
        return RedirectResponse("/chon-khoa", 303)
    if kho.la_phu_huynh(ai["chu"]):                       # nhầm cửa: phụ huynh có onboard riêng
        return RedirectResponse(D_PH + ("?lai=1" if req.query_params.get("lai") else ""), 303)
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
    if buoc == "chon":
        d, _doi, bao = mcp_hoc.chon_khoa(ai["chu"], str(f.get("ma", "")))
        if not d:
            loi = bao
    elif buoc == "het_lai":
        kho.sua_ob(khoa, lai=None)
        return RedirectResponse("/chon-khoa", 303)
    elif buoc in ("xong", "bo_khoa"):
        # «xong» chỉ nhận khi mọi bước đo được đã qua — không tin form
        hv = ai["chu"]
        if da_ket_noi(ob) and (kho.doc_khoa_chon(hv) or (buoc == "bo_khoa" and not mcp_hoc.ds_bai(hv))):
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


async def phu_huynh(req: Request):
    import mcp_hoc
    import trang_phu_huynh as tph
    ai = tph._nguoi_ph(req)
    if not ai:
        return RedirectResponse("/phu-huynh", 303)
    if not kho.la_phu_huynh(ai["chu"]):
        return RedirectResponse(D_HV + ("?lai=1" if req.query_params.get("lai") else ""), 303)
    khoa = f"hv:{ai['chu']}"
    if req.method == "GET":
        _lai(req, khoa)
        if not kho.doc_ob(khoa).get("lai") and not can_onboard(khoa):
            return RedirectResponse("/phu-huynh", 303)
        return HTMLResponse(_man_ph(ai), headers=H)
    f = await req.form()
    ob = kho.doc_ob(khoa)
    buoc = str(f.get("buoc", ""))
    loi = _xu_ly_ai(f, ob, khoa, "hv")
    if buoc == "them_con":
        _moi, l = tph.them_con(ai["chu"], str(f.get("ten", "")))
        loi = "; ".join(l) if l else loi
    elif buoc == "chon":
        hv = str(f.get("hv", ""))
        if hv not in {h["id"] for h in kho.ds_ho_so(ai["chu"])}:
            loi = "Hồ sơ không thuộc tài khoản này."
        else:
            d, _doi, bao = mcp_hoc.chon_khoa(hv, str(f.get("ma", "")))
            if not d:
                loi = bao
    elif buoc == "het_lai":
        kho.sua_ob(khoa, lai=None)
        return RedirectResponse("/phu-huynh", 303)
    elif buoc == "xong":
        c_chua, con = _con_chua_khoa(ai["chu"])
        if da_ket_noi(ob) and con and not c_chua:
            kho.sua_ob(khoa, xong=kho.bay_gio())
            return RedirectResponse("/phu-huynh", 303)
        loi = "Còn bước chưa xong."
    if loi:
        return HTMLResponse(_man_ph(ai, loi), 400, headers=H)
    return RedirectResponse(D_PH, 303)


async def phu_huynh_kiem(req: Request):
    import trang_phu_huynh as tph
    ai = tph._nguoi_ph(req)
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
    ten_chang = ["Kết nối trợ lý AI"] + (["Khoá nháp đầu tiên"] if soan else []) + ["Vào lớp"]
    bao = t._bao(loi)
    pill = _pill(ob)
    man = _doan_ai(D_GV, "gv", ob, 0, n, chang=(ten_chang, 0))
    if man:
        return man.replace("<h1>", bao + "<h1>", 1) if bao else man
    i = _so_ai(ob) + 1
    kn = ob.get("ket_noi") or {}
    cc = ob.get("cong_cu") or ""
    ten_ai = CONG_CU.get(cc, {}).get("ten", "trợ lý AI")
    if soan and not _khoa_cua_gv(gv):
        cau = ("Dùng công cụ AiiRob: tạo cho tôi một khoá học NHÁP tên «Khoá thử của tôi», 3 ngày, chủ đề chào hỏi tiếng Anh "
               "cho trẻ 8–12 tuổi. Mỗi ngày 10–15 phút, có trò chơi nhỏ và câu hỏi đúc kết cuối buổi. Lưu bản nháp, chưa xuất bản.")
        return _man(D_GV, i, n, "Tạo khoá học nháp đầu tiên",
                    f'<div class="ok" role="status"><span>Đã kết nối qua <b>{t._e(kn.get("client") or ten_ai)}</b>.</span></div>' + bao
                    + f'<p style="margin-top:14px">Dán câu này vào <b>{t._e(ten_ai)}</b>:</p>'
                    + gd.chep(cau, "câu dán vào " + ten_ai, True)
                    + '<p class="phu">AiiRob lưu thành bản NHÁP — học viên chưa thấy. Có khoá nháp là màn này tự qua.</p>'
                    + _cho(D_GV, "Đang chờ khoá nháp đầu tiên của bạn…", ten_ai)
                    + _nut(D_GV, "kiem", "Tôi đã tạo — kiểm tra"), chang=(ten_chang, 1), hinh="nghi", ai=pill)
    sp = _khoa_cua_gv(gv)
    return _man(D_GV, n, n, "Xong! Chào mừng thầy cô",
                (f'<div class="ok" role="status"><span>Khoá nháp: <b>{t._e(sp.get("ten") or sp["ma"])}</b></span></div>' if sp else "")
                + f'<p style="margin-top:14px">Việc tiếp theo, dán vào <b>{t._e(ten_ai)}</b>:</p>'
                + gd.chep(f"Dùng công cụ AiiRob: thẩm định khoá «{(sp or {}).get('ten') or 'của tôi'}», sửa chỗ chưa đạt, "
                          "rồi xuất bản (hoặc gửi duyệt nếu tôi chưa có quyền xuất bản).", "câu dán vào " + ten_ai, True)
                + _nut(D_GV, "xong", "Vào trang giáo viên"), chang=(ten_chang, len(ten_chang) - 1), hinh="xong", ai=pill)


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


def _form_tk(vai: str, nhan: str, chon_loai: bool = False) -> str:
    loai = ('<fieldset style="border:0;padding:0;margin:14px 0 0"><legend style="font-weight:700">Loại tài khoản</legend>'
            '<label style="display:flex;gap:8px;align-items:center;min-height:44px"><input type="radio" name="vai" '
            'value="hoc_vien" checked> Học viên — người tự học</label>'
            '<label style="display:flex;gap:8px;align-items:center;min-height:44px"><input type="radio" name="vai" '
            'value="phu_huynh"> Phụ huynh — cho con học</label></fieldset>'
            if chon_loai else f'<input type="hidden" name="vai" value="{vai}">')
    return (f'<form method="post" action="{D_AD}"><input type="hidden" name="buoc" value="tao_tk">' + loai
            + '<label for="ten">Họ tên</label><input id="ten" class="o" name="ten" required maxlength="60">'
            '<label for="ten_dn">Tên đăng nhập</label><input id="ten_dn" class="o" name="ten_dn" required maxlength="32" '
            'autocapitalize="none" spellcheck="false" placeholder="chữ thường không dấu, VD: co.lan">'
            '<label for="mk">Mật khẩu (ít nhất 6 ký tự)</label><input id="mk" class="o" name="mat_khau" required minlength="6" '
            'autocomplete="new-password">'
            f'<button type="submit" data-cho="Đang tạo…">{nhan}</button></form>')


def _man_ad(loi: str = "", vua_tao: str = "") -> str:
    n, bao = 3, t._bao(loi)
    ten_chang = ["Giáo viên đầu tiên", "Người học đầu tiên", "Gửi đường vào"]
    if vua_tao:
        bao += (f'<div class="ok" role="status"><span>Đã tạo <b>{t._e(vua_tao)}</b>. Gửi tên đăng nhập + mật khẩu cho người đó.'
                '</span></div>')
    if not _co_tk("giao_vien"):
        return _man(D_AD, 1, n, "Tạo tài khoản giáo viên đầu tiên", bao
                    + '<p class="phu">Giáo viên dùng tài khoản này để soạn khoá bằng trợ lý AI và xem lớp.</p>'
                    + _form_tk("giao_vien", "Tạo tài khoản giáo viên"), chang=(ten_chang, 0), hinh="chao")
    if not (_co_tk("hoc_vien") or _co_tk("phu_huynh")):
        return _man(D_AD, 2, n, "Tạo tài khoản đầu tiên cho người học", bao
                    + '<p class="phu">Chọn <b>Học viên</b> (người tự học) hoặc <b>Phụ huynh</b> (cha/mẹ cho con học — '
                    'một tài khoản cho cả nhà, phụ huynh tự thêm từng con).</p>'
                    + _form_tk("hoc_vien", "Tạo tài khoản", chon_loai=True), chang=(ten_chang, 1))
    links = "".join(gd.chep(oauth.goc() + duong, nhan)
                    for nhan, duong in (("học viên đăng nhập", "/chon-khoa"), ("phụ huynh đăng nhập", "/phu-huynh"),
                                        ("giáo viên đăng nhập", "/giao-vien")))
    return _man(D_AD, 3, n, "Gửi đường vào cho mọi người", bao
                + '<p class="phu">Lần đầu đăng nhập, mỗi người tự được dẫn từng bước: chọn trợ lý AI, kết nối, chọn khoá.</p>'
                + links + _nut(D_AD, "xong", "Vào trang quản trị"), chang=(ten_chang, 2), hinh="xong")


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
        if _co_tk("giao_vien") and (_co_tk("hoc_vien") or _co_tk("phu_huynh")):
            kho.sua_ob("admin", xong=kho.bay_gio())
            return RedirectResponse("/admin", 303)
        return HTMLResponse(_man_ad("Còn bước chưa xong."), 400, headers=H)
    return RedirectResponse(D_AD, 303)
