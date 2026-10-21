"""Trang thanh toán `/thanh-toan` + webhook SePay `/api/sepay/webhook` (mô hình ở `thu_tien.py`).

Ai trả: CHỈ phụ huynh, MỘT gói Premium cho cả gia đình (Thanh 20/10; không chọn con). Từ con thứ 6 thêm phụ thu/con/tháng
(`thu_tien.phu_thu`). Nút «Gia hạn» trên thẻ con ở /phu-huynh dẫn tới đây. Chưa đủ cấu hình (env SePay, khoá webhook, giá) hoặc công tắc thu tiền đang tắt ⇒ trang ghi
«sắp mở», không lỗi, không tạo đơn.

Màn đơn `/thanh-toan/don/<MÃ>`: QR VietQR (ảnh từ qr.sepay.vn, trình duyệt tự tải — máy chủ không gọi ra ngoài), số tài
khoản, số tiền, nội dung = mã đơn; trang hỏi `…/kiem` mỗi 4 giây, tiền về (SePay gọi webhook) là tự báo «đã kích hoạt».
"""
import asyncio
import json

from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse

import giao_dien as gd
import kho
import oauth
import thu_tien as tt
import trang_oauth as t

DUONG = "/thanh-toan"
H = {"Cache-Control": "no-store"}

CSS = """<style>
.ky{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(150px,100%),1fr));gap:10px;margin-top:8px}
.ky label,.ai-hoc label{display:flex;gap:10px;align-items:flex-start;border:1px solid var(--vien-o);border-radius:14px;padding:12px 14px;
 cursor:pointer;background:var(--the)}
.ky label:has(input:checked),.ai-hoc label:has(input:checked){border-color:var(--ai);box-shadow:0 0 0 2px var(--ai-nen)}
.ky input,.ai-hoc input{margin-top:4px;accent-color:var(--ai)}
.ky b{display:block;font-size:17px}.ky small,.ai-hoc small{display:block;color:var(--mo);font-size:13px}
.ai-hoc{display:grid;gap:8px;margin-top:8px}
.giam{display:inline-block;background:var(--ok-nen);color:var(--ok);font:700 12px var(--mono);border-radius:8px;padding:1px 6px;margin-left:4px}
.qr{display:block;width:min(280px,100%);aspect-ratio:1;margin:12px auto;border-radius:14px;border:1px solid var(--vien);background:#fff}
.ck{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;margin:12px 0 0;font-size:15px}.ck dt{color:var(--mo)}.ck dd{margin:0;font-weight:700;word-break:break-all}
fieldset{border:0;padding:0;margin:18px 0 0}legend{font-weight:800;padding:0;margin-bottom:2px}
</style>"""

TEN_TT = {"tat": "", "mien": "Miễn phí", "hieu_luc": "Đang hiệu lực", "dung_thu": "Dùng thử", "het_han": "Hết hạn"}


def _dmy(s: str) -> str:
    return f"{s[8:10]}/{s[5:7]}/{s[:4]}" if s and len(s) >= 10 else ""


def _tien(n) -> str:
    return f"{int(n or 0):,}".replace(",", ".") + " đ"


def mo_ta_goi(x: dict) -> str:
    """Một dòng trạng thái gói cho người dùng (thẻ con, màn thanh toán)."""
    k = x["trang_thai"]
    if k == "tat":
        return ""
    if k == "mien":
        return "Miễn phí" + (" — trả qua lớp" if x.get("lop_tra") else "")
    if k == "hieu_luc":
        return f"Đang hiệu lực tới {_dmy(x['den'])}"
    if k == "dung_thu":
        return f"Dùng thử tới {_dmy(x['den'])}" + (f" · còn {x['con_ngay']} ngày" if x["con_ngay"] else " · hết hôm nay")
    return f"Hết hạn từ {_dmy(x['den'])}"


def pill_goi(x: dict) -> str:
    k = x["trang_thai"]
    if k == "tat":
        return ""
    return gd.pill({"het_han": "loi", "dung_thu": "cho"}.get(k, "ok"), mo_ta_goi(x))


def khoi_goi(hv: str, ten: str) -> str:
    """Khối nhỏ trạng thái gói + nút Gia hạn — đặt trên thẻ con (/phu-huynh). Công tắc tắt ⇒ rỗng."""
    c = tt.cau_hinh()
    if not tt.dang_thu(c):
        return ""
    x = tt.trang_thai(hv, c)
    if x["trang_thai"] == "tat":
        return ""
    nut = ""
    if x["trang_thai"] != "mien":
        nut = (f'<a class="nut{"" if x["trang_thai"] == "het_han" else " nut-phu"}" style="margin-top:10px" '
               f'href="{DUONG}">{"Gia hạn gói gia đình" if x["trang_thai"] != "het_han" else "Gia hạn gói gia đình để học tiếp"}</a>')
    loi = ('<p class="phu" style="margin:8px 0 0;font-size:14px">Tiến độ vẫn giữ nguyên — gia hạn xong là học tiếp đúng chỗ cũ.</p>'
           if x["trang_thai"] == "het_han" else "")
    return f'<div class="goi-hoc" data-goi="{x["trang_thai"]}" style="margin-top:12px">{pill_goi(x)}{loi}{nut}</div>'


def _sap_mo(ai: dict | None, ly_do: str = "") -> str:
    ve = "/phu-huynh"
    return t._khung(
        '<section class="the">' + gd.trong("Thanh toán sắp mở", "AiiRob đang chuẩn bị nhận thanh toán theo tháng. "
                                         "Hiện bạn vẫn học bình thường, chưa cần trả gì.", hinh="nghi")
        + f'<a class="nut nut-phu" href="{ve}">Về trang của bạn</a></section>'
        + '<p class="ghi">Cần hỏi? Hotline 0707 678 469.</p>', tab="Thanh toán")


def _chua_dang_nhap() -> str:
    return t._khung('<h1>Gia hạn gói gia đình</h1><p class="phu">Phụ huynh đăng nhập trước để chọn kỳ thanh toán.</p>'
                    '<a class="nut" href="/phu-huynh">Đăng nhập phụ huynh</a>', tab="Thanh toán")


def _nguoi(req: Request) -> dict | None:
    ai = oauth.nguoi_nho(req)
    return ai if ai and ai.get("hv") else None


def _dang_mo() -> tuple[bool, str]:
    mo, ly_do = tt.mo_thanh_toan()
    if mo and not tt.cau_hinh()["bat"]:
        return False, "chưa bật thu tiền"
    return mo, ly_do


def dong_phu_thu(c: dict, so_con: int) -> str:
    """Dòng giải thích phụ thu (luôn hiện; thêm số tiền khi nhà có từ con thứ 6)."""
    pt = tt.phu_thu(so_con, c)
    dong = f'Từ con thứ {pt["tu_con"]}: thêm {_tien(pt["gia_con"])}/con/tháng.'
    if pt["so_con_them"]:
        dong += (f' Nhà bạn có {so_con} con nên phụ thu {pt["so_con_them"]} con × {_tien(pt["gia_con"])} = '
                 f'<b>{_tien(pt["tien_thang"])}/tháng</b> (đã tính vào giá bên dưới).')
    return dong


def trang_chon(ai: dict, loi: str = "") -> str:
    c = tt.cau_hinh()
    ds = tt.nguoi_hoc_cua(ai["hv"])
    if not ds:
        return t._khung('<section class="the">' + gd.trong("Chưa có con nào", "Thêm tên các con ở trang phụ huynh trước, rồi "
                                                         "mua gói Premium cho cả gia đình.", hinh="nghi")
                        + '<a class="nut" href="/phu-huynh">Về trang phụ huynh</a></section>', tab="Thanh toán")
    n = len(ds)
    ky = "".join(
        f'<label><input type="radio" name="so_thang" value="{g["so_thang"]}"{" checked" if g["so_thang"] == 1 else ""}>'
        f'<span><b>{g["so_thang"]} tháng</b><small>{_tien(tt.tong_don(g["so_thang"], n, c))}'
        + (f'<span class="giam">−{t._e(g["giam"])}%</span>' if g["giam"] else "")
        + (f' · {_tien(tt.tong_don(g["so_thang"], n, c) // g["so_thang"])}/tháng' if g["so_thang"] > 1 else "") + '</small></span></label>'
        for g in tt.bang_gia(c))
    x = tt.trang_thai_gd(ai["hv"], c)
    con = ", ".join(t._e(h["ten"]) for h in ds)
    return t._khung(
        CSS + '<h1>Gia hạn gói Premium gia đình</h1>'
        f'<p class="phu">Một gói cho cả nhà, giá {_tien(c["gia_thang"])}/tháng'
        + (f' hoặc {_tien(c["gia_nam"])}/năm' if c.get("gia_nam") else "")
        + '. Đang còn hạn thì thời gian mới cộng nối vào sau hạn cũ — không mất ngày nào.</p>' + t._bao(loi)
        + f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="tao">'
        f'<section class="the" style="margin-top:12px"><b>Gói gia đình · {n} con</b><div class="so-may">{con}</div>'
        f'<div class="so-may">{t._e(mo_ta_goi(x))}</div></section>'
        f'<p class="phu" style="margin-top:10px">{dong_phu_thu(c, n)}</p>'
        + f'<fieldset><legend>Số tháng</legend><div class="ky">{ky}</div></fieldset>'
        '<button type="submit" data-cho="Đang tạo mã thanh toán…">Tiếp tục — hiện mã QR</button></form>'
        '<p class="ghi">Chuyển khoản qua ứng dụng ngân hàng bằng mã QR VietQR. Tiền về là gói tự kích hoạt sau vài giây.</p>',
        tab="Thanh toán")


def trang_don(don: dict) -> str:
    ck = tt.thong_tin_ck(don)
    k = don["trang_thai"]
    ten = t._e(don.get("ten") or kho.ten_hv(don["hv"]))
    ve = "/phu-huynh"
    if k == "da_tra":
        than = ('<section class="the">' + gd.trong("Đã kích hoạt", f"Gói Premium gia đình <b>{ten}</b> đã gia hạn"
                                                + (f" tới <b>{_dmy(don.get('han_moi', ''))}</b>" if don.get("han_moi") else "")
                                                + ". Cảm ơn bạn!", hinh="xong")
                + f'<a class="nut" href="{ve}">Về trang của bạn</a></section>')
        return t._khung(CSS + than, tab="Đã thanh toán")
    if k == "huy":
        return t._khung(CSS + '<section class="the">' + gd.trong("Đơn đã huỷ", "Tạo đơn mới để gia hạn.", hinh="nghi")
                        + f'<a class="nut" href="{DUONG}">Tạo đơn mới</a></section>', tab="Thanh toán")
    thieu = don["so_tien"] - int(don.get("da_nhan") or 0)
    bao = (f'<div class="loi" role="alert">Đã nhận {_tien(don.get("da_nhan"))} — còn thiếu {_tien(thieu)}. Chuyển thêm phần '
           'còn thiếu với CÙNG nội dung, hoặc gọi hotline để AiiLab xử lý.</div>' if k == "cho_xu_ly" else "")
    tien_ck = thieu if k == "cho_xu_ly" else don["so_tien"]
    qr = ck["qr"].replace(f"amount={don['so_tien']}", f"amount={tien_ck}") if ck.get("qr") else ""
    return t._khung(
        CSS + f'<h1>Quét mã để thanh toán</h1><p class="phu">Gói Premium gia đình {don["so_thang"]} tháng cho <b>{ten}</b>{(" (gồm phụ thu " + _tien(don["phu_thu"]) + " cho " + str(don["so_con"]) + " con)") if don.get("phu_thu") else ""}. Mở ứng dụng ngân hàng → '
        'Quét QR. Số tiền và nội dung đã điền sẵn — <b>đừng sửa nội dung</b>.</p>' + bao
        + (f'<img class="qr" src="{t._e(qr)}" alt="Mã QR VietQR: {_tien(tien_ck)}, nội dung {t._e(don["ma"])}" width="280" height="280">'
           if qr else "")
        + '<dl class="ck">'
        + f'<dt>Ngân hàng</dt><dd>{t._e(ck.get("ngan_hang"))}</dd><dt>Số tài khoản</dt><dd>{t._e(ck.get("so_tk"))}</dd>'
        + (f'<dt>Chủ tài khoản</dt><dd>{t._e(ck.get("ten_tk"))}</dd>' if ck.get("ten_tk") else "")
        + f'<dt>Số tiền</dt><dd>{_tien(tien_ck)}</dd></dl>'
        + gd.chep(don["ma"], "nội dung chuyển khoản (bắt buộc)")
        + f'<p class="ghi" id="cho-tt" role="status" aria-live="polite">{gd.pill("cho", "Đang chờ tiền về…")}</p>'
        f'<a class="nut nut-phu" href="{ve}">Để sau</a>'
        f'<script>(function(){{function hoi(){{fetch("{DUONG}/don/{t._e(don["ma"])}/kiem",{{cache:"no-store"}}).then(function(r){{return r.json();}})'
        '.then(function(d){if(d.trang_thai!==' + json.dumps(k) + '){location.reload();}else{setTimeout(hoi,4000);}})'
        '.catch(function(){setTimeout(hoi,8000);});}setTimeout(hoi,4000);})();</script>',
        tab="Thanh toán")


async def trang(req: Request):
    ai = _nguoi(req)
    mo, ly_do = _dang_mo()
    if not mo:
        return HTMLResponse(_sap_mo(ai, ly_do), headers=H)
    if not ai:
        return HTMLResponse(_chua_dang_nhap(), headers=H)
    if req.method == "GET":
        return HTMLResponse(trang_chon(ai), headers=H)
    f = await req.form()
    try:
        so_thang = int(str(f.get("so_thang", "1")))
        don = tt.tao_don(ai["hv"], so_thang)
    except ValueError as e:
        return HTMLResponse(trang_chon(ai, str(e)), 400, headers=H)
    return RedirectResponse(f"{DUONG}/don/{don['ma']}", 303)


def _don_cua(req: Request) -> dict | None:
    """Đơn của tài khoản đang đăng nhập, hoặc None. Đơn nhà khác và mã bịa ra cùng 404 — `tt.doc_don` đi qua cửa chung
    `kho.kiem_tk` (cách ly gia đình), không so `chu` ở đây."""
    if not _nguoi(req):
        return None
    try:
        return tt.doc_don(req.path_params["ma"])
    except kho.KhongThay:
        return None


async def trang_don_get(req: Request):
    don = _don_cua(req)
    if not don:
        return HTMLResponse(t._khung('<section class="the">' + gd.trong("Không thấy đơn này", "Đơn không có, hoặc thuộc tài khoản "
                                                                      "khác. Đăng nhập đúng tài khoản rồi mở lại.", hinh="nghi")
                                     + f'<a class="nut" href="{DUONG}">Gia hạn gói gia đình</a></section>', tab="Thanh toán"), 404, headers=H)
    return HTMLResponse(trang_don(don), headers=H)


async def kiem_don(req: Request):
    don = _don_cua(req)
    if not don:
        return JSONResponse({"loi": "không có"}, 404, headers=H)
    return JSONResponse({"trang_thai": don["trang_thai"], "da_nhan": don.get("da_nhan", 0)}, headers=H)


async def webhook(req: Request):
    """SePay báo biến động số dư. 401 khi sai/thiếu khoá (SePay không gửi lại vô ích), 400 khi payload hỏng, còn lại
    200 {"success": true} — kể cả giao dịch trùng/không khớp (đã ghi để quản trị xử lý; trả lỗi chỉ làm SePay gửi lại)."""
    if not tt.kiem_khoa(req.headers.get("authorization")):
        return JSONResponse({"success": False, "message": "unauthorized"}, 401)
    kho.dat_ai(kho.he_thong())          # SePay (đã kiểm khoá) khớp đơn của bất kỳ phụ huynh nào
    try:
        body = json.loads(await req.body())
    except Exception:
        body = None
    gd_ = tt.doc_gd(body)
    if not gd_:
        return JSONResponse({"success": False, "message": "bad payload"}, 400)
    try:
        kq = await asyncio.to_thread(tt.nhan_gd, gd_)       # có khoá đơn/gói (chờ tới KHOA_CHO_S) — không chặn event loop
    except RuntimeError:                                   # khoá bận: 503 để SePay gửi lại (nhan_gd đã để bản ghi thử lại được ngay)
        return JSONResponse({"success": False, "message": "busy"}, 503)
    return JSONResponse({"success": True, **kq}, 201 if kq["ket_qua"] == "khop" else 200)
