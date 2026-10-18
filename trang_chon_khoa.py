"""`/chon-khoa` — từng là trang web của HỌC VIÊN (#153). Thanh 18/10 tối bỏ hẳn vai Học viên: con là hồ sơ trong tài khoản
phụ huynh, chọn khoá cho từng con ở `/phu-huynh`. Đường này giờ chỉ CHUYỂN HƯỚNG sang `/phu-huynh` (link cũ, dấu trang,
câu trả lời cũ của AI vẫn dẫn đúng chỗ).

Còn giữ ở đây hai mảnh dùng chung của các cửa web: `form_tk` (ô email/SĐT + mật khẩu) và `dang_nhap_post` (kiểm mật khẩu,
đếm sai dùng chung bộ đếm và trần với `/authorize` (#146), đặt cookie nhớ người `dulich_hv`, chuyển đúng trang theo vai).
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
            + '<label for="ten_dn">Email hoặc số điện thoại</label>'
            f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="120" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" placeholder="Email, SĐT (giáo viên: tên đăng nhập)" value="{t._e(ten_dn)}"'
            f'{t._o("ten_dn", sai, "mat_khau" if ten_dn else "ten_dn")}>'
            '<label for="mat_khau">Mật khẩu</label>'
            + t.o_mat_khau("mat_khau", "mat_khau", t._o("mat_khau", sai, "mat_khau" if ten_dn else "ten_dn"))
            + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>')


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
        return HTMLResponse(ve("Sai email/số điện thoại hoặc mật khẩu.", ten_dn), 400, headers=h)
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
    """Trang web của một tài khoản không phải giáo viên: luôn là trang phụ huynh."""
    return "/phu-huynh"


async def trang(req: Request):
    """Link cũ /chon-khoa → /phu-huynh (cả GET lẫn POST: form cũ còn mở trong tab)."""
    return RedirectResponse("/phu-huynh", 303)
