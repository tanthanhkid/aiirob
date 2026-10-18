"""Trang web DUY NHẤT dành cho học viên (#153): chọn giáo trình. Web không có giao diện học — học qua AI
của chính học viên (ChatGPT + plugin AiiRob…), máy chủ không tốn token AI.

Chọn ở đây và `select_course` qua MCP là CÙNG một hàm (`mcp_hoc.chon_khoa`) và cùng một bản ghi
(`kho.ghi_khoa_chon`): chọn trên web xong, mở ChatGPT nói «học tiếp» là AiiRob mở đúng khoá đó.

Đăng nhập như trang `/authorize`: tài khoản + mật khẩu (mã học viên bỏ hẳn 18/10), hoặc vào lớp lần đầu bằng mã lớp;
xong thì đặt cookie nhớ người
`dulich_hv` (cùng cookie với `/authorize`, nên lần kết nối ChatGPT trên trình duyệt này chỉ còn bấm
"Tiếp tục"). Đếm sai dùng chung bộ đếm và trần với `/authorize` (#146): mã 20/IP, mật khẩu 5/IP + 5/tài khoản.
Chọn khoá là POST mang cookie SameSite=Lax — trang lạ không POST thay học viên được.
"""
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response

import giao_dien as gd
import kho
import oauth
import trang_oauth as t

DUONG = "/chon-khoa"


def _trang(than: str, ai: str = "", rong: bool = False) -> str:
    return t._khung(than, tab="Chọn giáo trình", ai=ai, rong=rong)


def form_tk(action: str, loi: str = "", ten_dn: str = "") -> str:
    """Form tên đăng nhập + mật khẩu của các cửa web (học viên, phụ huynh). `loi` hiện ngay trong form."""
    sai = "loi-tk" if loi else ""
    return (f'<form method="post" action="{action}"><input type="hidden" name="buoc" value="tk">'
            + t._bao(loi, "loi-tk")
            + '<label for="ten_dn">Tên đăng nhập</label>'
            f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="32" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" placeholder="Nhập tên đăng nhập" value="{t._e(ten_dn)}"'
            f'{t._o("ten_dn", sai, "mat_khau" if ten_dn else "ten_dn")}>'
            '<label for="mat_khau">Mật khẩu</label>'
            + t.o_mat_khau("mat_khau", "mat_khau", t._o("mat_khau", sai, "mat_khau" if ten_dn else "ten_dn"))
            + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>')


def dang_nhap(loi: str = "", cho: str = "", ten_dn: str = "", ma: str = "", giu: dict | None = None) -> str:
    """Cửa HỌC VIÊN. `cho` = "tk" | "lop": lỗi thuộc form nào (form đó mở, giữ giá trị đã gõ)."""
    return _trang(
        f'<div class="hinh-dau">{gd.robot("chao", 76)}<span class="tay">học ngay trong AI của bạn</span></div>'
        f'<h1>Đăng nhập học viên</h1><p class="phu">Bạn học cùng {t._ten()} trong ChatGPT hoặc Claude; trang này để chọn '
        'khoá và xem tiến độ. Phụ huynh? Đăng nhập ở <a href="/phu-huynh">trang phụ huynh</a>.</p>'
        + (t._bao(loi) if loi and cho not in ("tk", "lop") else "")
        + form_tk(DUONG, loi if cho == "tk" else "", ten_dn)
        + '<p class="ghi" style="margin:18px 0 6px">Cách khác</p>'
        + t._mo("Thầy cô đưa bạn mã lớp? Vào lớp ở đây", t.form_lop(DUONG, "", loi if cho == "lop" else "", giu), cho == "lop"))


async def dang_nhap_post(req: Request, f, cua: str, ve) -> Response:
    """POST đăng nhập ở một cửa web (`cua` = đường của trang). Sai → `ve(loi, ten_dn)` dựng lại form của cửa đó.
    Đúng → đặt cookie nhớ người và chuyển tới trang ĐÚNG VAI (khác cửa thì kèm `?nham=1`)."""
    h = {"Cache-Control": "no-store"}
    ip = oauth.ip_cua(req)
    ten_dn = kho.chuan_ten_dn(str(f.get("ten_dn", "")))
    if oauth.bi_khoa(ip, oauth.SAI_MA_IP) or oauth.bi_khoa("tk-ip:" + ip) or oauth.bi_khoa("tk:" + ten_dn):
        return HTMLResponse(ve("Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", ten_dn), 429, headers=h)
    tk = kho.dang_nhap_tk(ten_dn, str(f.get("mat_khau", "")))
    if not tk:
        for k in (ip, "tk-ip:" + ip, "tk:" + ten_dn):
            oauth.ghi_sai(k)
        return HTMLResponse(ve("Sai tên đăng nhập hoặc mật khẩu.", ten_dn), 400, headers=h)
    if tk["vai"] == "giao_vien":
        import server
        gv = kho.doc_gv_id(tk.get("gv", ""))
        if not gv or gv.get("trang_thai") != "hoat_dong":
            return HTMLResponse(ve("Tài khoản đang bị khoá.", ten_dn), 403, headers=h)
        return server.dat_cookie_gv(RedirectResponse("/giao-vien?nham=1", 303), gv)
    ai = {"hv": tk.get("hv"), "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]}
    if not oauth.con_hieu_luc(ai):
        return HTMLResponse(ve("Tài khoản đang bị khoá.", ten_dn), 403, headers=h)
    dung = cua_cua(ai["hv"])
    return oauth.dat_nho(RedirectResponse(dung + ("?nham=1" if dung != cua else ""), 303), ai)


def cua_cua(hv: str) -> str:
    """Trang web đúng vai của một tài khoản học viên/phụ huynh (theo ID chủ)."""
    return "/phu-huynh" if kho.la_phu_huynh(hv) else DUONG


def _gio(luc) -> str:
    """«2026-10-18T07:12:..» → «18/10 07:12» (chữ mono cho bằng chứng)."""
    x = str(luc or "")
    return f"{x[8:10]}/{x[5:7]} {x[11:16]}" if len(x) >= 16 else x


def ds_khoa(ten: str, ds: list[dict], chon: str | None, bao: str = "", loi: str = "",
            kn: dict | None = None, td: dict | None = None) -> str:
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
        cau = f"Dùng AiiRob: mình học tiếp khoá «{hien['ten']}». Cho mình biết hôm nay là ngày mấy rồi bắt đầu bài của ngày đó."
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
        + ds_html
        + '<nav class="duoi"><a href="/chon-khoa/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a>'
          '<a href="/huong-dan#hoc-vien">Hướng dẫn</a>'
          f'<form method="post" action="{DUONG}" style="display:inline"><input type="hidden" name="buoc" value="thoat">'
          '<button type="submit" class="nut-chu" style="min-height:auto;padding:0">Đăng xuất</button></form></nav>',
        ai=gd.pill_ket_noi(kn), rong=True)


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
    return ds_khoa(ai["ten"], ds, chon, bao, loi, kn=ob.get("ket_noi"), td=kho.doc_td(ai["hv"], chon) if chon else None)


async def trang(req: Request):
    import mcp_hoc
    h = {"Cache-Control": "no-store"}
    ai = _nguoi_hv(req)
    if ai and kho.la_phu_huynh(ai["chu"]):          # phụ huynh vào cửa học viên → trang phụ huynh
        return RedirectResponse("/phu-huynh" + ("?nham=1" if req.method == "GET" else ""), 303)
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
        if req.query_params.get("nham"):
            bao = "Đây là tài khoản học viên — đã chuyển bạn sang trang học viên."
        return HTMLResponse(_trang_ds(ai, bao), headers=h)

    f = await req.form()
    buoc = str(f.get("buoc", ""))
    if buoc == "thoat":
        r = RedirectResponse(DUONG, 303)
        r.delete_cookie(oauth.COOKIE_NHO, path="/")
        return r
    if buoc == "chon":
        if not ai:
            return HTMLResponse(dang_nhap("Phiên đăng nhập đã hết. Đăng nhập lại nhé."), 401, headers=h)
        d, _doi, bao = mcp_hoc.chon_khoa(ai["hv"], str(f.get("ma", "")))
        if not d:
            return HTMLResponse(_trang_ds(ai, loi=bao), 400, headers=h)
        return RedirectResponse(DUONG + "?ok=1", 303)
    if buoc == "lop":
        ip = oauth.ip_cua(req)
        giu = {"ma_lop": f.get("ma_lop", ""), "ten": f.get("ten", ""), "ten_dn": f.get("ten_dn", "")}
        if oauth.bi_khoa(ip, oauth.SAI_MA_IP):
            return HTMLResponse(dang_nhap("Nhập sai nhiều lần. Chờ 15 phút rồi thử lại.", "lop", giu=giu), 429, headers=h)
        moi, ly_do, _ten = oauth.vao_lop_tk(f, ip)
        if not moi:
            return HTMLResponse(dang_nhap(ly_do, "lop", giu=giu), 400, headers=h)
        return oauth.dat_nho(RedirectResponse(DUONG, 303), moi)
    return await dang_nhap_post(req, f, DUONG, lambda loi, ten_dn: dang_nhap(loi, "tk", ten_dn))
