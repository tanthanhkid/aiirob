"""Trang web DUY NHẤT dành cho học viên (#153): chọn giáo trình. Web không có giao diện học — học qua AI
của chính học viên (ChatGPT + plugin AiiRob…), máy chủ không tốn token AI.

Chọn ở đây và `select_course` qua MCP là CÙNG một hàm (`mcp_hoc.chon_khoa`) và cùng một bản ghi
(`kho.ghi_khoa_chon`): chọn trên web xong, mở ChatGPT nói «học tiếp» là AiiRob mở đúng khoá đó.

Đăng nhập như trang `/authorize`: tài khoản + mật khẩu, hoặc mã học viên; xong thì đặt cookie nhớ người
`dulich_hv` (cùng cookie với `/authorize`, nên lần kết nối ChatGPT trên trình duyệt này chỉ còn bấm
"Tiếp tục"). Đếm sai dùng chung bộ đếm và trần với `/authorize` (#146): mã 20/IP, mật khẩu 5/IP + 5/tài khoản.
Chọn khoá là POST mang cookie SameSite=Lax — trang lạ không POST thay học viên được.
"""
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

import giao_dien as gd
import kho
import oauth
import trang_oauth as t

DUONG = "/chon-khoa"


def _trang(than: str, ai: str = "", rong: bool = False) -> str:
    return t._khung(than, tab="Chọn giáo trình", ai=ai, rong=rong)


def dang_nhap(loi: str = "", cho: str = "", ten_dn: str = "", ma: str = "") -> str:
    sai_tk = "loi-tk" if loi and cho == "tk" else ""
    sai_ma = "loi-ma" if loi and cho == "ma" else ""
    form_tk = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="tk">'
               + (t._bao(loi, "loi-tk") if cho == "tk" else "")
               + '<label for="ten_dn">Tên đăng nhập</label>'
               f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="32" autocomplete="username" '
               f'autocapitalize="none" spellcheck="false" placeholder="Nhập tên đăng nhập" value="{t._e(ten_dn)}"'
               f'{t._o("ten_dn", sai_tk, "mat_khau" if ten_dn else "ten_dn")}>'
               '<label for="mat_khau">Mật khẩu</label>'
               + t.o_mat_khau("mat_khau", "mat_khau", t._o("mat_khau", sai_tk, "mat_khau" if ten_dn else "ten_dn"))
               + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>')
    form_ma = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="ma">'
               + (t._bao(loi, "loi-ma") if cho == "ma" else "")
               + '<label for="ma">Mã học viên</label>'
               '<input id="ma" class="o ma" name="ma" type="text" required maxlength="12" autocomplete="off" '
               f'autocapitalize="characters" spellcheck="false" placeholder="VD: ABCD-1234" value="{t._e(ma)}"'
               f'{t._o("ma", sai_ma, "ma")}>'
               '<button type="submit" data-cho="Đang kiểm mã…">Tiếp tục</button></form>')
    return _trang(
        f'<div class="hinh-dau">{gd.robot("chao", 76)}<span class="tay">học ngay trong AI của bạn</span></div>'
        f'<h1>Đăng nhập học viên</h1><p class="phu">Học viên và cha mẹ. Bạn học cùng {t._ten()} trong ChatGPT hoặc Claude; '
        'trang này để chọn khoá và xem tiến độ.</p>'
        + (t._bao(loi) if loi and not cho else "")
        + form_tk + '<div class="chia">hoặc</div>' + t._mo("Dùng mã học viên", form_ma, cho == "ma"))


def _gio(luc) -> str:
    """«2026-10-18T07:12:..» → «18/10 07:12» (chữ mono cho bằng chứng)."""
    x = str(luc or "")
    return f"{x[8:10]}/{x[5:7]} {x[11:16]}" if len(x) >= 16 else x


def ds_khoa(ten: str, ds: list[dict], chon: str | None, bao: str = "", loi: str = "", ho_so: list[dict] | None = None,
            dang: str = "", kn: dict | None = None, td: dict | None = None) -> str:
    """Trang chính học viên (thiết kế lại 18/10): MỘT việc chính = chép câu mở buổi học dán vào AI. Bên cạnh là chuỗi
    «AiiRob đã làm gì» — mỗi mục có bằng chứng đọc từ dữ liệu thật (giờ kết nối, mã khoá, lượt đã ghi), không bịa."""
    kn = kn or {}
    td = td or {}
    ten_ai = kn.get("client") or "trợ lý AI"
    hien = next((d for d in ds if d["ma"] == chon), None)
    # --- khoá đang học + việc chính
    if hien:
        ngay, so = hien.get("ngay") or 0, hien.get("so_ngay") or 0
        tt = "đã xong" if hien.get("xong") else (f"ngày {ngay}/{so}" if so else "đang học")
        cau = (f"Dùng AiiRob: mình học tiếp khoá «{hien['ten']}». Cho mình biết hôm nay là ngày mấy rồi bắt đầu bài của ngày đó."
               if ten == (next((h["ten"] for h in (ho_so or []) if h["id"] == dang), ten)) and len(ho_so or []) <= 1 else
               f"Dùng AiiRob: hôm nay {ten} học khoá «{hien['ten']}». Mở bài của ngày hôm nay, cuối buổi tóm tắt đã học được gì.")
        chinh = (f'<section class="the the-ai"><span class="tay">đang học</span><h2 style="margin:2px 0 4px">{t._e(hien["ten"])}</h2>'
                 f'<div class="so-may">{t._e(hien["ma"])} · {t._e(tt)}</div>'
                 + (gd.vach(ngay if not hien.get("xong") else so, so) if so else "")
                 + f'<p style="margin:14px 0 0">Mở <b>{t._e(ten_ai)}</b>, chat mới, dán câu này:</p>'
                 + gd.chep(cau, "câu mở buổi học", True, chinh="Chép câu học tiếp") + '</section>')
    elif ds:
        chinh = ('<section class="the">' + gd.trong("Chưa chọn khoá", "Chọn một khoá ở danh sách bên dưới, rồi AiiRob mở đúng "
                                                  "khoá đó khi bạn nói «học tiếp».", hinh="nghi") + '</section>')
    else:
        chinh = ('<section class="the">' + gd.trong("Chưa có khoá nào", "Tài khoản chưa được cấp khoá. Nhắn người phụ trách lớp — "
                                                  "có khoá là hiện ở đây.", hinh="nghi") + '</section>')
    # --- AiiRob đã làm gì (bằng chứng thật)
    luot = [l for l in (td.get("luot") or []) if isinstance(l, dict)]
    dung = sum(1 for l in luot if l.get("nhan") == "dung")
    muc = [{"nhan": "kết nối", "tieu": f"Đã kết nối với {t._e(ten_ai)}" if kn.get("ts") else "Chưa kết nối trợ lý AI",
            "mo": "" if kn.get("ts") else 'Bấm «Kết nối lại» bên dưới để nối ChatGPT hoặc Claude.',
            "bc": [_gio(kn.get("luc")), ten_ai] if kn.get("ts") else [], "tt": "ok" if kn.get("ts") else "sap"}]
    if hien:
        muc.append({"nhan": "mở khoá", "tieu": f'Giữ sẵn khoá «{t._e(hien["ten"])}»',
                    "mo": "Bạn nói «học tiếp» là AiiRob mở đúng khoá này.", "bc": [hien["ma"]]})
    if luot:
        muc.append({"nhan": "ghi tiến độ", "tieu": f"Đã ghi {len(luot)} lượt học",
                    "mo": f"{dung} lượt đạt, {len(luot) - dung} lượt cần ôn." if dung or len(luot) - dung else "",
                    "bc": [_gio(luot[-1].get("luc") or td.get("sua_luc")), str(luot[-1].get("nut") or "")]})
    if hien and not hien.get("xong"):
        ngay = hien.get("ngay") or 1
        muc.append({"nhan": "việc tiếp", "tieu": f"Buổi tới: ngày {ngay}" + (f"/{hien['so_ngay']}" if hien.get("so_ngay") else ""),
                    "mo": "Dán câu học tiếp vào AI — AiiRob nhớ bạn đang ở đâu.", "tt": "sap"})
    da_lam = '<section><h2 style="margin-top:0">AiiRob đã làm gì</h2>' + gd.chuoi(muc) + '</section>'
    # --- ai đang học
    hs = _phan_ho_so(ho_so or [], dang)
    # --- danh sách khoá
    the = ""
    for d in ds:
        dang_k = d["ma"] == chon
        tt = ("đã xong" if d.get("xong") else f'ngày {d["ngay"]}/{d["so_ngay"]}' if d.get("so_ngay") and d.get("da_hoc")
              else f'{d["so_ngay"]} ngày · chưa học' if d.get("so_ngay") else "chưa học")
        loai = {"kien_thuc": "kiến thức", "goi_prompt": "theo ngày"}.get(d.get("kieu"), "luyện nói")
        the += (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="chon">'
                f'<input type="hidden" name="ma" value="{t._e(d["ma"])}">'
                f'<button type="submit" class="chon{" dang" if dang_k else ""}" data-cho="Đang chọn…"'
                f'{" aria-current=true" if dang_k else ""}><span class="bieu">{"✓" if dang_k else t._e(d["ten"][:1].upper())}</span>'
                f'<span class="chu-c"><b>{t._e(d["ten"])}</b><small>{loai} · {t._e(tt)}{" · ĐANG CHỌN" if dang_k else ""}</small></span>'
                f'<span class="mui" aria-hidden="true">{"" if dang_k else "›"}</span></button></form>')
    ds_html = (f'<h2>Khoá của {t._e(ten)} <span class="so-may">({len(ds)})</span></h2>'
               '<p class="phu" style="margin-bottom:4px">Bấm một khoá để đổi. Tiến độ từng khoá giữ nguyên.</p>' + the) if ds else ""
    return _trang(
        f'<h1>Chào {t._e(ten)}</h1><p class="phu">Học cùng {t._ten()} ngay trong {t._e(ten_ai)} của bạn.</p>'
        + (f'<div class="ok" role="status"><span>{t._e(bao)}</span></div>' if bao else "") + t._bao(loi)
        + f'<div class="the-ngang" style="margin-top:16px">{chinh}{da_lam}</div>'
        + hs + ds_html
        + '<nav class="duoi"><a href="/chon-khoa/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a>'
          '<a href="/huong-dan#hoc-vien">Hướng dẫn</a><a href="/huong-dan#cha-me">Dành cho cha mẹ</a>'
          f'<form method="post" action="{DUONG}" style="display:inline"><input type="hidden" name="buoc" value="thoat">'
          '<button type="submit" class="nut-chu" style="min-height:auto;padding:0">Đăng xuất</button></form></nav>',
        ai=gd.pill_ket_noi(kn), rong=True)


def _phan_ho_so(ho_so: list[dict], dang: str) -> str:
    """Một tài khoản nhiều hồ sơ (#156 mục 5): chọn ai đang học + thêm người học. Mỗi hồ sơ có khoá đã chọn và tiến độ riêng."""
    nut = ""
    for h in ho_so:
        dang_h = h["id"] == dang
        nut += (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="ho_so">'
                f'<input type="hidden" name="hv" value="{t._e(h["id"])}">'
                f'<button type="submit" class="chon{" dang" if dang_h else ""}" data-cho="Đang đổi…"'
                f'{" aria-current=true" if dang_h else ""}><span class="bieu">{"✓" if dang_h else t._e(h["ten"][:1].upper())}</span>'
                f'<span class="chu-c"><b>{t._e(h["ten"])}</b><small>{"ĐANG HỌC" if dang_h else "Đổi sang «" + t._e(h["ten"]) + "»"}'
                '</small></span></button></form>')
    them = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="them_ho_so">'
            '<label for="ten_hs">Tên người học mới</label>'
            '<input id="ten_hs" class="o" name="ten" type="text" required maxlength="60" placeholder="VD: Bé Na">'
            '<button type="submit" class="nut-phu" data-cho="Đang thêm…">Thêm người học</button></form>')
    return ('<h2>Ai đang học?</h2>'
            + (f'<div class="the-ngang" style="gap:0 16px">{nut}</div>' if len(ho_so) > 1 else
               '<p class="phu" style="margin-bottom:0">Một người học. Nhà có nhiều bé? Thêm hồ sơ — mỗi bé tiến độ riêng.</p>')
            + t._mo("Thêm người học", them, False))


def _nguoi_hv(req: Request) -> dict | None:
    """Cookie mang ID chủ tài khoản; trang làm việc trên hồ sơ ĐANG HỌC (giống `mcp_hoc._nguoi`)."""
    ai = oauth.nguoi_nho(req)
    if not ai or not ai.get("hv"):
        return None
    dang = kho.ho_so_dang(ai["hv"])
    return {**ai, "chu": ai["hv"], "hv": dang, "ten": kho.ten_hv(dang) or ai.get("ten", "")}


def _trang_ds(ai: dict, bao: str = "", loi: str = "") -> str:
    import mcp_hoc
    import ngay_hoc
    ds = mcp_hoc.ds_bai(ai["hv"])
    for d in ds:                      # tiến độ đếm theo NGÀY (góp ý Khang 17/10), không theo «nút»
        sp, td = kho.doc_sp(d["ma"]) or {}, kho.doc_td(ai["hv"], d["ma"])
        d["ngay"], d["so_ngay"] = ngay_hoc.ngay_cua(sp, td, mcp_hoc._gt_cua(sp, td))
    chon = kho.doc_khoa_chon(ai["hv"])
    ob = kho.doc_ob(f"hv:{ai['chu']}")
    return ds_khoa(ai["ten"], ds, chon, bao, loi, ho_so=kho.ds_ho_so(ai["chu"]), dang=ai["hv"],
                   kn=ob.get("ket_noi"), td=kho.doc_td(ai["hv"], chon) if chon else None)


async def trang(req: Request):
    import mcp_hoc
    h = {"Cache-Control": "no-store"}
    ai = _nguoi_hv(req)
    if req.method == "GET":
        if not ai:
            gv = oauth.nguoi_nho(req)
            if gv and gv.get("gv"):
                return HTMLResponse(dang_nhap("Bạn đang đăng nhập bằng tài khoản giáo viên. Trang này dành cho học "
                                              "viên; giáo viên dùng /giao-vien."), headers=h)
            return HTMLResponse(dang_nhap(), headers=h)
        import trang_onboard
        if trang_onboard.can_onboard(f"hv:{ai['chu']}"):     # lần đầu: onboard từng bước trước (Thanh 17/10)
            return RedirectResponse(trang_onboard.D_HV, 303)
        bao = "Đã đổi khoá. Chép câu học tiếp rồi dán vào trợ lý AI." if req.query_params.get("ok") else ""
        if req.query_params.get("hs"):
            bao = f"Đang học: {ai['ten']}. Chép câu học tiếp rồi dán vào trợ lý AI."
        return HTMLResponse(_trang_ds(ai, bao), headers=h)

    f = await req.form()
    buoc = str(f.get("buoc", ""))
    if buoc == "thoat":
        r = RedirectResponse(DUONG, 303)
        r.delete_cookie(oauth.COOKIE_NHO, path="/")
        return r
    if buoc in ("ho_so", "them_ho_so"):
        if not ai:
            return HTMLResponse(dang_nhap("Phiên đăng nhập đã hết. Đăng nhập lại nhé."), 401, headers=h)
        try:
            if buoc == "ho_so":
                kho.chon_ho_so(ai["chu"], str(f.get("hv", "")))
            else:
                kho.chon_ho_so(ai["chu"], kho.them_ho_so(ai["chu"], str(f.get("ten", "")))["id"])
        except ValueError as e:
            return HTMLResponse(_trang_ds(ai, loi=str(e)), 400, headers=h)
        return RedirectResponse(DUONG + "?hs=1", 303)
    if buoc == "chon":
        if not ai:
            return HTMLResponse(dang_nhap("Phiên đăng nhập đã hết. Đăng nhập lại nhé."), 401, headers=h)
        d, _doi, bao = mcp_hoc.chon_khoa(ai["hv"], str(f.get("ma", "")))
        if not d:
            return HTMLResponse(_trang_ds(ai, loi=bao), 400, headers=h)
        return RedirectResponse(DUONG + "?ok=1", 303)

    ip = oauth.ip_cua(req)
    if oauth.bi_khoa(ip, oauth.SAI_MA_IP):
        return HTMLResponse(dang_nhap("Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."), 429, headers=h)
    if buoc == "tk":
        ten_dn = kho.chuan_ten_dn(str(f.get("ten_dn", "")))
        if oauth.bi_khoa("tk-ip:" + ip) or oauth.bi_khoa("tk:" + ten_dn):
            return HTMLResponse(dang_nhap("Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", "tk", ten_dn), 429, headers=h)
        tk = kho.dang_nhap_tk(ten_dn, str(f.get("mat_khau", "")))
        if not tk:
            for k in (ip, "tk-ip:" + ip, "tk:" + ten_dn):
                oauth.ghi_sai(k)
            return HTMLResponse(dang_nhap("Sai tên đăng nhập hoặc mật khẩu.", "tk", ten_dn), 400, headers=h)
        if tk["vai"] == "giao_vien":
            return HTMLResponse(dang_nhap("Đây là tài khoản giáo viên. Trang này dành cho học viên; giáo viên dùng "
                                          "/giao-vien.", "tk", ten_dn), 403, headers=h)
        ai = {"hv": tk.get("hv"), "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
        if not oauth.con_hieu_luc(ai):
            return HTMLResponse(dang_nhap("Tài khoản đang bị khoá.", "tk", ten_dn), 403, headers=h)
        return oauth.dat_nho(RedirectResponse(DUONG, 303), ai)
    ma = str(f.get("ma", ""))
    hv, ly_do = kho.hv_tu_ma(ma)
    if not hv:
        oauth.ghi_sai(ip, kho.chuan_ma(ma))
        return HTMLResponse(dang_nhap(ly_do, "ma", ma=ma), 400, headers=h)
    return oauth.dat_nho(RedirectResponse(DUONG, 303), {"hv": hv, "mm": oauth.dau_ma(ma)})
