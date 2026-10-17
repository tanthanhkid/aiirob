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

import kho
import oauth
import trang_oauth as t

DUONG = "/chon-khoa"


def _trang(than: str) -> str:
    return t._khung(than, tab="Chọn giáo trình")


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
        f'<h1>Chọn giáo trình</h1><p class="phu">Đăng nhập để chọn khoá học. Bạn học cùng {t._ten()} ngay trong '
        'ChatGPT (hoặc trợ lý AI khác) của bạn — trang này chỉ để chọn khoá.</p>'
        + (t._bao(loi) if loi and not cho else "")
        + form_tk + '<div class="chia">hoặc</div>' + t._mo("Dùng mã học viên", form_ma, cho == "ma"))


def ds_khoa(ten: str, ds: list[dict], chon: str | None, bao: str = "", loi: str = "", ho_so: list[dict] | None = None,
            dang: str = "") -> str:
    if not ds:
        than = '<p class="ghi">Bạn chưa được cấp khoá nào. Hỏi người phụ trách lớp học.</p>'
    else:
        than = ""
        for d in ds:
            chon_d = d["ma"] == chon          # đừng đè `dang` (hồ sơ đang học) — _phan_ho_so cần nó ở dưới
            tt = ("đã xong" if d.get("xong") else "đang học" if d.get("da_hoc") else "chưa học")
            if d.get("so_ngay") and d.get("da_hoc") and not d.get("xong"):
                tt += f' · ngày {d["ngay"]}/{d["so_ngay"]}'
            elif d.get("so_ngay"):
                tt += f' · {d["so_ngay"]} ngày'

            loai = {"kien_thuc": "kiến thức", "goi_prompt": "gói giáo trình"}.get(d.get("kieu"), "luyện nói")
            than += (f'<form method="post" action="{DUONG}" style="margin-top:14px"><input type="hidden" name="buoc" value="chon">'
                     f'<input type="hidden" name="ma" value="{t._e(d["ma"])}">'
                     f'<div class="nguoi"><span class="vong-ten">{"✓" if chon_d else t._e(d["ten"][:1].upper())}</span>'
                     f'<span><b>{t._e(d["ten"])}</b><small>{t._e(d["ma"])} · {loai} · {tt}'
                     f'{" · ĐANG CHỌN" if chon_d else ""}</small></span></div>'
                     + ('' if chon_d else f'<button type="submit" data-cho="Đang chọn…">Chọn «{t._e(d["ten"])}»</button>')
                     + '</form>')
    return _trang(
        f'<h1>Chọn giáo trình</h1><p class="phu">Xin chào {t._e(ten)}. Chọn khoá muốn học; rồi mở ChatGPT, gọi '
        f'{t._ten()} và nói «học tiếp» — {t._ten()} sẽ mở đúng khoá này.</p>'
        + (f'<div class="nguoi" role="status"><span><b>{t._e(bao)}</b></span></div>' if bao else "")
        + t._bao(loi) + _phan_ho_so(ho_so or [], dang) + than
        + f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="thoat">'
          '<button type="submit" class="nut-phu">Đăng xuất</button></form>'
        + '<p class="phu" style="margin-top:18px"><a href="/chon-khoa/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a>'
          ' · <a href="/huong-dan#hoc-vien">Hướng dẫn từng bước</a>'
          ' · <a href="/huong-dan#cha-me">dành cho cha mẹ</a></p>')


def _phan_ho_so(ho_so: list[dict], dang: str) -> str:
    """Một tài khoản nhiều hồ sơ (#156 mục 5): chọn ai đang học + thêm người học. Mỗi hồ sơ có khoá đã chọn và tiến độ riêng."""
    nut = ""
    for h in ho_so:
        dang_h = h["id"] == dang
        nut += (f'<form method="post" action="{DUONG}" style="margin-top:10px"><input type="hidden" name="buoc" value="ho_so">'
                f'<input type="hidden" name="hv" value="{t._e(h["id"])}">'
                f'<div class="nguoi"><span class="vong-ten">{"✓" if dang_h else t._e(h["ten"][:1].upper())}</span>'
                f'<span><b>{t._e(h["ten"])}</b><small>{"ĐANG HỌC" if dang_h else "hồ sơ riêng, tiến độ riêng"}</small></span></div>'
                + ('' if dang_h else f'<button type="submit" class="nut-phu" data-cho="Đang đổi…">Đổi sang «{t._e(h["ten"])}»</button>')
                + '</form>')
    them = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="them_ho_so">'
            '<label for="ten_hs">Tên người học mới</label>'
            '<input id="ten_hs" class="o" name="ten" type="text" required maxlength="60" placeholder="VD: Bé Na">'
            '<button type="submit" data-cho="Đang thêm…">Thêm người học</button></form>')
    return ('<h2 style="margin-top:18px">Ai đang học?</h2>'
            + (nut if len(ho_so) > 1 else
               '<p class="phu">Tài khoản này đang có một người học. Nhà có nhiều bé? Thêm hồ sơ — mỗi bé tiến độ riêng.</p>')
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
    return ds_khoa(ai["ten"], ds, kho.doc_khoa_chon(ai["hv"]), bao, loi,
                   ho_so=kho.ds_ho_so(ai["chu"]), dang=ai["hv"])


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
        bao = "Đã chọn khoá. Mở ChatGPT và nói «học tiếp»." if req.query_params.get("ok") else ""
        if req.query_params.get("hs"):
            bao = f"Đang học: {ai['ten']}. Mở ChatGPT và nói «hôm nay {ai['ten']} học»."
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
