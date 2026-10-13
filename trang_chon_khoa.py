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


def ds_khoa(ten: str, ds: list[dict], chon: str | None, bao: str = "", loi: str = "") -> str:
    if not ds:
        than = '<p class="ghi">Bạn chưa được cấp khoá nào. Hỏi người phụ trách lớp học.</p>'
    else:
        than = ""
        for d in ds:
            dang = d["ma"] == chon
            tt = ("đã xong" if d.get("xong") else "đang học" if d.get("da_hoc") else "chưa học")
            loai = {"kien_thuc": "kiến thức", "goi_prompt": "gói giáo trình"}.get(d.get("kieu"), "luyện nói")
            than += (f'<form method="post" action="{DUONG}" style="margin-top:14px"><input type="hidden" name="buoc" value="chon">'
                     f'<input type="hidden" name="ma" value="{t._e(d["ma"])}">'
                     f'<div class="nguoi"><span class="vong-ten">{"✓" if dang else t._e(d["ten"][:1].upper())}</span>'
                     f'<span><b>{t._e(d["ten"])}</b><small>{t._e(d["ma"])} · {loai} · {tt}'
                     f'{" · ĐANG CHỌN" if dang else ""}</small></span></div>'
                     + ('' if dang else f'<button type="submit" data-cho="Đang chọn…">Chọn «{t._e(d["ten"])}»</button>')
                     + '</form>')
    return _trang(
        f'<h1>Chọn giáo trình</h1><p class="phu">Xin chào {t._e(ten)}. Chọn khoá muốn học; rồi mở ChatGPT, gọi '
        f'{t._ten()} và nói «học tiếp» — {t._ten()} sẽ mở đúng khoá này.</p>'
        + (f'<div class="nguoi" role="status"><span><b>{t._e(bao)}</b></span></div>' if bao else "")
        + t._bao(loi) + than
        + f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="thoat">'
          '<button type="submit" class="nut-phu">Đăng xuất</button></form>')


def _nguoi_hv(req: Request) -> dict | None:
    ai = oauth.nguoi_nho(req)
    return ai if ai and ai.get("hv") else None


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
        bao = "Đã chọn khoá. Mở ChatGPT và nói «học tiếp»." if req.query_params.get("ok") else ""
        return HTMLResponse(ds_khoa(ai["ten"], mcp_hoc.ds_bai(ai["hv"]), kho.doc_khoa_chon(ai["hv"]), bao), headers=h)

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
            return HTMLResponse(ds_khoa(ai["ten"], mcp_hoc.ds_bai(ai["hv"]), kho.doc_khoa_chon(ai["hv"]), loi=bao),
                                400, headers=h)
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
